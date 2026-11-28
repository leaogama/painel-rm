# Conferência Jornada 5×2 — programa da Catia

Ferramenta para conferir a folha de dezembro/2026, quando o divisor do salário-hora
cai de **220 para 210** (EC 141/2026) no meio do mês.

**No ar:** https://leaogama.github.io/painel-rm/jornada-5x2/

| Página | Para quem | O que é |
|---|---|---|
| `entenda.html` | **o cliente** | Explicação em linguagem simples: 6×1 vs 5×2, o que muda e quando, por que a hora fica mais cara, quanto o erro soma. Tem calculadora de salário e botão de imprimir/PDF. **Sem SQL, sem jargão.** |
| `index.html` | **quem opera** | O programa de conferência em 5 passos, do SQL ao diagnóstico da divergência. |

O programa tem um botão **"📖 Entenda a mudança"** no topo que abre a página do cliente.

## Como funciona

5 passos: explicação → códigos de evento → SQL para rodar no RM → colar o resultado → conferência.

O programa calcula o valor esperado (horas do período A × salário÷220 + horas do período B ×
salário÷210), compara com o valor que o RM gravou e, quando diverge, **diagnostica a causa**
testando os padrões de erro conhecidos:

- RM usou 210 no mês inteiro (cadastro atualizado antes da hora)
- RM usou 220 no mês inteiro (não atualizou o período B)
- Divisores invertidos entre os períodos
- Divisor 252 (a tese das horas diárias × 30)
- Base sem os adicionais

## Correções aplicadas em 28/11/2026 (achadas testando no RM_EXEMPLO real)

As duas foram descobertas rodando o SQL gerado contra a base de teste — não por leitura de código.

### 1. `SUM(NULL)` quebrava o SQL no caso mais comum — GRAVE

Quando o usuário **não** informa códigos diferentes para os períodos A e B (o cenário normal:
a mesma rubrica de hora extra nos dois períodos), o gerador emitia `NULL AS FIN_A`.

No SQL Server, `SUM(NULL)` de literal não tipado falha:

```
Msg 8117: Operand data type NULL is invalid for sum operator.
```

Resultado: **o botão "Copiar SQL" produzia SQL que nunca rodava.** O programa parecia funcionar
(ĝerava o texto), mas a consulta morria na execução.

Correção: `CAST(NULL AS int) AS FIN_A`.

### 2. `PFHSTSAL.JORNADA` tem unidades misturadas no banco real

Medido no RM_EXEMPLO:

| Unidade | Registros | Faixa |
|---|---|---|
| Minutos (correto) | 313 | 3.000 – 13.200 |
| **Horas** (legado) | 28 | 210 – 220 |
| Zero | 28 | 0 |

O programa dividia **sempre** por 60. Um registro legado com `JORNADA = 220` virava **3,67 h**
em vez de 220 h — jornada absurda, valor-hora absurdo, conferência toda errada.

Correção: normalização por magnitude (`< 1000` = horas, senão minutos), aplicada em
`JORNADA_A` (histórico) e `JORNADA_CADASTRO`.

> Mesma armadilha vale para `PFUNC.JORNADAMENSAL`, corrigida igual.

## Validação com dados reais

Base: `RM_EXEMPLO`, coligada 1, competência 2026/12, período 1. Quatro chapas com
`PFFINANC` + `AMOVFUNDIA` de dezembro (ponto com lançamentos antes e depois de 16/12).

O SQL do programa, rodado de verdade, devolveu:

| Chapa | Evento | Jornada A | Horas A / B | Total | Valor RM |
|---|---|---|---|---|---|
| 00002 | HE50 | 220,00 | 10 / 10 | 20 | 189,21 |
| 00005 | HE100 | 220,00 | 8 / 4 | 12 | 198,25 |
| 00006 | ADN | 220,00 | 40 / 40 | 80 | 58,21 |
| 00007 | ATRASO | 220,00 | 1,5 / 0 | 1,5 | 3,39 |

O motor de cálculo do programa, alimentado com essas linhas, devolveu:

| Chapa | Esperado | RM | Diferença | Diagnóstico |
|---|---|---|---|---|
| 00002 | 189,21 | 189,21 | 0,00 | **OK** |
| 00005 | 192,24 | 198,25 | +6,01 | jornada 210 no mês inteiro |
| 00006 | 59,60 | 58,21 | −1,39 | jornada 220 no mês inteiro |
| 00007 | 3,39 | 3,39 | 0,00 | **OK** |

Conferência manual da chapa 00002:
`1.355,29 ÷ 220 × 1,5 × 10 = 92,41` + `1.355,29 ÷ 210 × 1,5 × 10 = 96,81` = **189,21** ✔

O diagnóstico da 00005 está certo: `1.734,66 ÷ 210 × 2 × 12 = 198,25` — o RM aplicou 210
nas 12 horas, inclusive nas 8 do período A.

## Como repetir o teste

```bash
# 1) gerar o SQL pelo próprio programa (stubs de DOM em Node)
node testes/gerar_sql.js index.html > /tmp/sql.txt

# 2) rodar no RM
sqlcmd -S localhost -d RM_EXEMPLO -E -W -s "|" -i /tmp/sql.txt

# 3) alimentar o motor com o resultado real
node testes/testar_motor.js index.html
```

## Limitações conhecidas

- **DSR não vem do SQL.** O programa calcula o DSR a partir dos eventos que o compõem, mas o
  valor do RM tem de ser digitado à mão.
- **Sem códigos A/B separados**, o SQL só entrega o total de horas — a separação por período
  fica para o usuário. É limitação de dados, não bug: `PFFINANC` não guarda a data dentro do mês.
- **Diagnóstico é heurística** sobre padrões conhecidos. Quando não reconhece, diz honestamente
  que não reconhece.
- `PFFINANC.HORA`, `AMOVFUNDIA.NUMHORAS` e `PFHSTSAL.JORNADA` estão em **minutos** no RM —
  confirmado por medição, não por suposição.
