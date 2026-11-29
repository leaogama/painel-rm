# Especificação verificada contra a base real

**O que é este documento.** Cada regra aqui foi medida na base `RM_EXEMPLO2306` — não
foi copiada de manual nem inferida. O app da jornada deve ser ajustado para cumprir
estas regras; quando houver divergência entre o app e esta página, **a página vence**,
porque foi medida no banco que o RM usa de verdade.

Base: `RM_EXEMPLO2306` · coligada 1 · competência de teste 12/2026
Backup de origem: `D:\backup_rm\RM_EXEMPLO2306_20261128_1837.bak`

---

## 1. Evento novo tem que ser CLONE do tradicional, não uma lista de colunas

**Fato medido.** A tabela `PEVENTO` tem ~70 colunas. Criar o evento de 210h escolhendo
colunas a dedo deixou **12 incidências zeradas** — `INCIRRF`, `INCPIS`, `INCRAIS`,
`INCPENSAO`, `INCINFREND`, `INCTERCOFERIAS`, `INCVALETRANSP`, `INCSALFAMILIA`,
`INCSUBSTITUICAO`, `TEMINTCONTCC`, `TEMINTCONTCD`. O evento calculava o valor certo e
**não entrava em nenhuma base de cálculo**. HE que não incide IRRF é erro de folha.

**Regra.** O evento de 210h é o tradicional com **cinco** coisas trocadas:

| Campo | Tradicional | 210h |
|---|---|---|
| `CODIGO` | `0082` | `2082` |
| `DESCRICAO` | `HORA EXTRA 50%` | `HORA EXTRA 50% 210h` |
| `FORMULAVALOR` | *(vazio)* | `2082` |
| `PRIORIDADE` | `0` | `1` (ordem de cálculo) |
| `ID` | identidade | nova |

**Todo o resto é herança.** Implementado em `clonar_evento_210h.sql`, que copia por
`sys.columns` — se a TOTVS acrescentar coluna nova em versão futura, o clone já pega.

**Verificação.** `comparar_evento_campo_a_campo.sql` lista as divergências. Depois do
clone, sobram exatamente 4 por evento (as três acima + `ID`). Qualquer quinta linha é
defeito.

---

## 2. Incidência é configuração por evento — o app não pode inferir pelo tipo

**Fato medido.** Mapa real das incidências na base (1 = incide):

| Código | Descrição | INSS | IRRF | FGTS | **DSR** | PIS | RAIS | Pensão | Sal.fam | Férias | Terço | **VT** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `0082` | Hora extra 50% | 1 | 1 | 1 | **1** | 1 | 1 | 1 | 1 | 1 | 1 | **1** |
| `0083` | Hora extra 100% | 1 | 1 | 1 | **1** | 1 | 1 | 1 | 1 | 1 | **0** | **1** |
| `0102` | DSR | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 0 | 0 |
| `0155` | Adicional noturno | 1 | 1 | 1 | **0** | 1 | 1 | 1 | 0 | 1 | 0 | 0 |
| `0157` | Hora extra 75% | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 0 | 0 |
| `0158` | Hora extra 150% | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 0 | 0 |
| `0164` | HE feriado 1ª faixa | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 0 | 0 |
| `0172` | HE feriado 2ª faixa | 1 | 1 | 1 | **1** | 1 | 1 | 1 | 1 | 1 | 0 | **1** |

**As duas surpresas:**

1. **ADN (`0155`) não incide em DSR.** Está `INCDSR=0`. Todo adicional noturno ou hora
   extra noturna que o app somar à base de DSR estará divergindo da configuração TOTVS.
2. **HE feriado 2ª faixa (`0172`) incide em DSR, mas a 1ª faixa (`0164`) não.** Mesma
   família de evento, configuração diferente. E o `0083` não tem terço de férias
   enquanto o `0082` tem.

**Consequência.** É impossível deduzir incidência pelo nome ou pelo tipo do evento. O app
carregava a flag `dsr:true` na mão, dentro de `EVENTOS_PADRAO`, e marcava **ADN com
`dsr:true`** — divergindo da base.

**Implementado em 28/11/2026.** A consulta que o app gera passou a trazer a coluna
`INC_CFG`, lida de `PEVENTO`, com as 11 incidências do evento:

```
DSR=0;IRRF=1;FGTS=1;INSS=1;PIS=1;INFREND=1;TERCOFERIAS=0;VALETRANSP=0;
SALFAMILIA=0;PENSAO=1;SUBSTITUICAO=1;DIV=0;N=2
```

- `DIV=1` quando os dois códigos do evento (quinzena A e B) divergem entre si — erro de
  cadastro no RM.
- `N` é quantos códigos foram encontrados; `N=0` avisa que o código não existe nesta
  coligada.
- **Vale sempre o RM.** Quando a caixinha "Reflete DSR" da tela discorda do `INCDSR`
  importado, a linha aparece com ⚠ e o aviso diz qual é o valor da base.
- O padrão do ADN foi corrigido para `dsr:false`, seguindo a base de exemplo.

O teste de ponta a ponta prova as duas coisas: não inventa DSR para quem só tem ADN, e
sinaliza a divergência quando a tela está marcada errado.

---

## 3. DSR não é verba que se lança no RM

**Fato medido.** O evento `0102` tem **zero** lançamentos na base histórica (2009–2011).
Os 8 que aparecem hoje são do cenário de teste criado em 28/11/2026.

**Fato documentado (Central TOTVS).** *"o cálculo do Descanso Semanal Remunerado (DSR)
pode ser realizado por meio do módulo RM Automação de Ponto. Dessa forma, o sistema
permite configurar e efetuar o cálculo do DSR de maneira nativa, sem a necessidade de
customizações por fórmula no módulo RM Folha de Pagamento."*

**Regra.** Não se cria evento de DSR de 210h. O DSR é cálculo do sistema. A conferência
de DSR continua válida, lendo o `0102` — que, quando usado, recebe a soma dos dois
períodos.

---

## 4. Divisor: 220 na 1ª quinzena, 210 na 2ª

**Fato medido.** As fórmulas na base usam `RC/210` para o valor-hora. O cadastro do
funcionário (`PFUNC`/jornada) muda em 16/12/2026: 220h → 210h (12.600 minutos).

**Regra.** A 1ª quinzena é apurada com o cadastro ainda em 220h e a 2ª com 210h. Os
eventos tradicionais (`0082`, `0083`, `0155`) fazem a 1ª quinzena; os de 210h
(`2082`, `2083`, `2155`) fazem a 2ª. **Nos tradicionais não se mexe** — eles continuam
sem fórmula, recebendo o valor já apurado.

---

## 5. Numeração

```
0 → 2   no primeiro dígito    0082 → 2082
9 → 3   no primeiro dígito    9xxx → 3xxx
```

O miolo não muda; a descrição recebe ` 210h` no fim. A fórmula leva o **mesmo código do
evento** — `PEVENTO` e `GFORMULA` são tabelas separadas, então `evento 2082` →
`fórmula 2082`. Sem tabela de-para para decorar.

---

## 6. Fórmulas usadas

```sql
2082  (HR('2082') / 60) * (RC / 210) * 1.5      -- HE 50%
2083  (HR('2083') / 60) * (RC / 210) * 2        -- HE 100%
2155  (HR('2155') / 60) * (RC / 210) * 0.20     -- ADN
```

`HR('código')` lê as horas do ponto; `/60` converte minutos em horas; `RC` é a
remuneração do cargo; `/210` é o divisor da 2ª quinzena.

---

## O que ainda não sei

| Questão | Por que está em aberto |
|---|---|
| Quais eventos o cliente real usa | A base de exemplo tem 8 eventos de HE. O cliente usa um subconjunto. Depende da convenção coletiva. |
| Se o cliente configura `INCDSR=1` no ADN | A base de exemplo diz 0, mas a Súmula 60 do TST trata o adicional noturno habitual como integrador. **Agora não é problema do app:** ele lê o que estiver configurado. A decisão é de quem cadastra o evento no RM. |
| Método de DSR em mês partido | O app tem `periodo` (÷13×2 + ÷11×5) e `mes` (÷24×7). O padrão do app é `mes`, que gera 7 falsos alarmes em 8 no cenário de dezembro. |
| Arredondamento | A base não traz o `ARREDONDAMENTO` do evento; o app tem `cfg.arred` vazio (sem arredondar). |
| `PORCINCID` das fórmulas | Coluna de `PEVENTO` que pesa a incidência; ainda não verifiquei se algum evento do cliente usa valor diferente de 100. |

---

## Documentos irmãos

- `README.md` — índice dos scripts, vigente × histórico
- `comparar_evento_campo_a_campo.sql` — prova a fidelidade do clone
- `clonar_evento_210h.sql` — aplica a herança
- `../../RELATORIO-RM-2026-11-28.md` — relatório do cenário de teste
