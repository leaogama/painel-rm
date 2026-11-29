# Simulação e testes — Conferência Jornada 5×2

Scripts que plantam cenário na base `RM_EXEMPLO2306` e testam o app da Cátia contra ele.
**Leia esta página antes de rodar qualquer arquivo** — existem versões antigas guardadas
como histórico, e rodar a errada desfaz o cenário atual.

Base alvo: `RM_EXEMPLO2306` (única). Backup: `D:\backup_rm\RM_EXEMPLO2306_20261128_1837.bak`.

---

## ✅ VIGENTE — é isto que produz o estado atual

| Arquivo | O que faz |
|---|---|
| **`eventos_210h_criterio.sql`** | **Cria os 4 eventos de 210h** com o critério `0→2`: 0082→**2082**, 0083→**2083**, 0155→**2155**, 0102→**2102**. Cria as 4 fórmulas de mesmo código e aponta a 2ª quinzena do movimento para eles. A 1ª quinzena volta para os tradicionais. Remove os `91xx` antigos. |
| **`eventos_210h_somente_certos.sql`** | **Refina para 3 eventos** — remove o `2102` (DSR) e funde o valor de volta no `0102` tradicional. Rode **este depois** do anterior. Ver "O DSR não entra" abaixo. |
| **`clonar_evento_210h.sql`** | **Obrigatório depois dos dois acima.** Copia do tradicional para o evento de 210h todas as ~70 colunas de `PEVENTO`, menos as 5 que mudam de propósito. Sem ele o evento calcula certo mas **não incide em IRRF/PIS/pensão/férias** — ver `../ESPECIFICACAO-verificada.md` §1. |
| **`comparar_evento_campo_a_campo.sql`** | Só leitura. Lista toda divergência entre o evento novo e o tradicional. Depois do clone devem sobrar **4 linhas por evento** (código, descrição, fórmula, prioridade + ID). Qualquer quinta é defeito. |
| `testar_ponta_a_ponta_catia.py` | **O teste que importa.** Gera o SQL com o app, roda na base, alimenta o motor, compara com o esperado. 16 verificações. |
| `extrair_sql.js` | Sem banco: abre o `index.html`, executa o JS do app num DOM falso e imprime o SQL que ele geraria. Serve para inspecionar o SQL sem tocar em base nenhuma. `node extrair_sql.js ../../index.html`. |
| `limpar_cenario_12_2026.sql` | Remove a folha de teste de 12/2026 e devolve a jornada do cadastro. Não remove eventos. |
| `remover_dsr_sem_base.sql` | Remove DSR lançado para quem não tem nenhum evento com `INCDSR=1`. Rodou em 28/11/2026 e tirou 2 linhas (00006 e 00017, que só têm ADN). |
| `preparar_base_teste.py` | Recria uma base descartável a partir do backup, se algum dia precisar testar sem tocar na `RM_EXEMPLO2306`. |

### O DSR não entra

Ficaram **3 eventos 210h**, não 4. O DSR saiu por dois fatos medidos:

- Na base histórica (2009–2011) o evento `0102` tem **zero** lançamentos. Os 8 que existiam eram do cenário de teste.
- A Central TOTVS diz: *"o cálculo do DSR pode ser realizado por meio do módulo RM Automação de Ponto… de maneira nativa, sem a necessidade de customizações por fórmula no módulo RM Folha."*

Ou seja: DSR é **cálculo do sistema**, não verba que se lança. Quem confere DSR continua funcionando — o app lê o `0102` e a soma das duas quinzenas já está nele.


### Como rodar

```bash
cd "C:/_git/painel-rm/jornada-5x2/testes/simulacao"

# 1) eventos 210h (ensaio primeiro, sempre)
sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_criterio.sql -v COMMIT=0
sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_criterio.sql -v COMMIT=1

# 2) tira o DSR (ele é cálculo do sistema)
sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_somente_certos.sql -v COMMIT=1

# 3) clona as ~70 colunas do tradicional  <- NÃO PULE
sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i clonar_evento_210h.sql -v COMMIT=1

# 4) confere: só 4 divergências por evento
sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i comparar_evento_campo_a_campo.sql

# 5) teste de ponta a ponta
python testar_ponta_a_ponta_catia.py
```

> **A proteção do `-v`:** sem `-v COMMIT`, o script **para com erro** de propósito.
> Nunca grave por engano.

---

## 📚 HISTÓRICO — não rodar, guardado para entender o caminho

Estes foram etapas reais do trabalho. Ficam como registro do que foi tentado e por quê;
rodar qualquer um deles hoje desfaz o cenário vigente.

| Arquivo | Por que ficou para trás |
|---|---|
| `criar_eventos_virada.sql` | Criou os 8 eventos `91xx`. Substituído pelo critério `0→2`. |
| `criar_cenario_12_2026_91xx.sql` | Gravava o cenário usando `91xx` nos dois períodos. |
| `ajustar_cenario_desenho_catia.sql` | Convertia `91xx` → tradicionais na 1ª quinzena. Já feito no script vigente. |
| `criar_cenario_12_2026.sql` | Primeiro rascunho: um evento só por verba, valor pronto na ficha. |
| `recriar_eventos_2xxx.sql` | Tentativa com `2101..2104` (semântica de sequência). Superado pelo `0→2`. |
| `renumerar_eventos_2xxx.sql` | Tentativa de renumerar `91xx` → `21xx`. Nunca aplicada. |
| `criar_cenario_2027_01.sql` | Cenário de janeiro/2027, montado antes da Cátia definir dezembro. Não aplicado. |
| `limpar_cenario_2027_01.sql` | Limpeza daquele cenário. |
| `prever_cenario.py` | Previsão do cenário de janeiro. |
| `prever_cenario_12_2026.py` | Previsão do primeiro desenho de dezembro (com `91xx`). |
| `testar_ponta_a_ponta_91xx.py` | Teste do desenho `91xx`. Aborta se a base não estiver nele. |
| `testar_ponta_a_ponta_12_2026.py` | Teste da primeira versão (eventos únicos). |
| `runner.py` | Suíte original em 4 camadas, apontada para a base `RM_TESTE_RESTORE`, que não existe mais. |
| `massa_teste_5x2.sql` | Massa do cenário original em `RM_SIMULACAO`, base apagada. Tem a proteção `-v COMMIT` e aponta para uma base descartável, mas a base não existe mais. |

---

## O critério de numeração (decisão do operador)

```
0 → 2   no primeiro dígito    0082 → 2082
9 → 3   no primeiro dígito    9xxx → 3xxx
```

O miolo não muda e a descrição recebe ` 210h` no fim. Assim `2082` é reconhecível de imediato
como "a versão 210h do 0082", e nada que já existia muda de código.

**A 1ª quinzena não tem evento novo.** Ela usa os tradicionais (0082/0083/0155/0102), que
recebem o valor já apurado com o cadastro ainda em 220h. Neles não se mexe.

**A fórmula leva o mesmo código do evento** — são tabelas diferentes, então `evento 2082`
aponta para `GFORMULA 2082`. Não há tabela de-para para decorar.

---

## O que o teste prova hoje

| | Resultado |
|---|---|
| Verificações | 16 de 16 |
| Erros plantados acusados | 4 de 4 (`00001` HE, `00008` HE, `00014` DSR, `00017` ADN) |
| Falsos alarmes | 0 |

Os 4 defeitos e o que representam estão em `../../RELATORIO-RM-2026-11-28.md`.

---

## ⚠️ Método de DSR — o defeito ainda em aberto

O app tem dois métodos e o **padrão é o errado** para mês partido:

| Método | Como calcula | Resultado |
|---|---|---|
| `periodo` | 1ª quinzena ÷13×2 + 2ª ÷11×5 | **acerta** |
| `mes` (padrão) | tudo ÷ 24 úteis × 7 repousos | **7 falsos alarmes em 8** |

O teste atual roda com `metodo: "periodo"`, que é o correto. Trocar para `"mes"` mostra o
defeito. É decisão de negócio da Cátia, registrada na seção 14 do painel.
