# Questão A ou B — o que a base prova

**A pergunta da Kátia.** No fechamento de dezembro/2026, é melhor (A) manter o cadastro em
220 e tratar só a 2ª quinzena como 210, ou (B) já colocar o cadastro em 210 e tratar só a
1ª quinzena como 220?

**Resumo.** B. E não por preferência: por uma razão medida — em A o divisor da 1ª quinzena
fica guardado num campo que pode mudar; em B ele fica escrito numa fórmula, e fórmula não
muda sozinha.

---

## 1. O cadastro só sabe dizer UM valor

| Campo | O que é | Tem data? |
|---|---|---|
| `PFUNC.JORNADAMENSAL` | smallint, **em minutos** | **não** |
| `PFUNC.JORNADA` | RMDVALOR2, legado | não |
| `PFHSTSAL.JORNADA` + `DTMUDANCA` | histórico salarial com data | **sim** |

Distribuição real na base (coligada 1, 56 funcionários):

| `JORNADAMENSAL` | Horas | Funcionários |
|---|---|---|
| 13200 | 220 | 46 |
| 12600 | 210 | 7 |
| 10800 | 180 | 3 |

`PFUNC.JORNADAMENSAL` não tem data. Ele não consegue expressar "220 até dia 15, 210 depois".
Quem escolhe A ou B está escolhendo **onde fica a exceção**, não se existe exceção.

`PFUNC.JORNADA` tem valor sujo na base (220, 8, 119, 13200, e 39 nulos) e não serve de
referência.

---

## 2. O divisor não fica gravado com o lançamento

Isto foi medido, não deduzido. O evento `0082` não tem fórmula nem código de cálculo. Então
reconstruí o divisor a partir do próprio valor pago:

```
VALOR   = (HORA/60) x (SALARIO / JORNADA) x 1.5
JORNADA = (HORA/60) x SALARIO x 1.5 / VALOR
```

Resultado em 129 lançamentos históricos (2009–2011):

| Resultado | Linhas |
|---|---|
| Bate com a jornada histórica (220) | **129** |
| Bate com o cadastro de hoje (210) | 0 |
| Os dois são iguais (não decide) | 10 |

O divisor implícito deu **219,99 a 220,01** em todos. Confirmado: `PFFINANC` guarda `HORA` e
`VALOR`, **não guarda o divisor**. O divisor é recalculado toda vez, a partir de uma fonte
mutável.

> Este teste não separa "lê o histórico por data" de "lê o cadastro", porque em 2009 os dois
> diziam 220. Ele prova a parte mais importante: **o lançamento não tem memória de como foi
> calculado.**

---

## 3. Onde as duas abordagens guardam a exceção

| | A exceção (o divisor antigo) fica em | Ela pode mudar? |
|---|---|---|
| **A** | o cadastro do funcionário, como valor único | **Sim.** É um campo sem data |
| **B** | a fórmula do evento da 1ª quinzena, como número | **Não.** `RC / 220` é constante |

Em B, o número 220 está escrito dentro da fórmula. Nada que se faça no cadastro depois altera
o que já foi calculado — a fórmula não lê nada de fora.

Em A, a 1ª quinzena usa o evento tradicional, sem fórmula. O valor dele depende do que o
cálculo encontrar quando rodar. Um recálculo em março, com o cadastro já em 210, refaz a 1ª
quinzena de dezembro com 210.

**O número concreto** (chapa 00001, salário R$ 3.192,80, 24 h de HE 50%):

| Cálculo | Valor |
|---|---|
| Tudo ÷ 220 | R$ 522,46 |
| Tudo ÷ 210 | R$ 547,34 |
| Correto (12 h ÷ 220 + 12 h ÷ 210) | R$ 534,90 |
| Erro de refazer tudo em 210 | **R$ 12,44** por funcionário |

R$ 12,44 não parece nada. Em 200 funcionários é R$ 2.488 num evento — e essa base alimenta
INSS patronal, FGTS e provisão de férias.

---

## 4. A armadilha que vale para as duas: usar `J` em vez do número

A função de fórmula `J` significa *"retorna a jornada mensal"* — e não tem parâmetro de data.
Ela devolve `PFUNC.JORNADAMENSAL`, o valor de agora.

Se alguém escrever a fórmula da 1ª quinzena como `RC / J`, o cenário B fica **igual ao A**:
o divisor volta a ser móvel.

**Regra:** o divisor do passado tem que ser número escrito na fórmula (`RC / 220`), nunca
`J`.

---

## 5. O custo real de B: jornada parcial

A base tem 3 funcionários de 180 h. Fórmula com 220 fixo **paga a menos** para eles
(`RC/220 < RC/180`).

| Funcionário | Divisor certo | `RC / 220` fixo |
|---|---|---|
| Integral 220 h | 220 | ✅ certo |
| Integral 210 h (2ª quinzena) | 210 | ✅ certo (evento próprio) |
| **Parcial 180 h** | **180** | ❌ paga a menos |

Soluções, em ordem de simplicidade:

1. **Evento próprio para jornada parcial de 180 h** — só se o cliente tiver esses casos.
2. Fórmula com `J` **capado**: `RC / MIN(J, 220)` — para 180 h devolve 180, para 220 h
   devolve 220, e se o cadastro virar 210 um dia, o de 220 h passa a usar 210 (volta a
   divergir).
3. Fórmula com duas faixas, usando o código do evento para saber o período.

O certo depende de quantos funcionários em jornada parcial o cliente tem. É dado que se
levanta em cinco minutos na base real.

---

## 6. O que não consegui medir

**Se o motor do RM lê a jornada por data (de `PFHSTSAL`) ou só o valor corrente.**

Sete caminhos tentados, todos bloqueados:

| Caminho | Resultado |
|---|---|
| `RM.Host.JobRunner.exe` | exige job cadastrado; `GENGAUTOJOB` está vazio |
| `RM.Script.Executor.exe` | sobe o host, não expõe execução |
| `RM.exe /?` | só inicia o host |
| WebService do RM | é o `TstExec` (automação de teste), não calcula folha |
| Stored procedures | a base tem 63 procedures, nenhuma toca jornada; o cálculo é em .NET |
| DLLs `RM.Fop.Calc.*` | ofuscadas — texto não legível |
| Ajuda instalada (`rmfactor.chm`) | versão de 2012, sem as funções de folha |

O que existe de evidência documental e estrutural:

- A TDN diz que "o evento de hora extra continuará considerando a jornada **cadastrada no
  cadastro do funcionário**" — cadastro, não histórico.
- A TDN manda **criar evento específico para a 1ª quinzena**. Se o motor soubesse a data, não
  precisaria de evento nenhum.
- `J` não recebe data; `PFUNC.JORNADAMENSAL` não tem data.
- `PFHSTSAL.ALTERACAOJORNADA` existe mas está 0 em **378 de 378** registros da base — nunca
  houve mudança de jornada registrada para observar.

Três fontes apontam para "valor corrente", nenhuma aponta para "por data". Mas nenhuma é
medição do motor.

### O teste que fecha isso

Estado já preparado na base, distinguindo as hipóteses:

| | Chapa 00001 |
|---|---|
| `PFUNC.JORNADAMENSAL` | **12600 (210 h)** |
| `PFHSTSAL` mais recente | **2006-06-01, 13200 (220 h)** |

Cadastro e histórico discordam. Basta o RM calcular e olhar o resultado:

| Se a 1ª quinzena sair | O motor lê | Consequência |
|---|---|---|
| R$ 261,23 (12 h ÷ 220) | histórico por data | A é seguro; evento novo é só garantia |
| R$ 273,67 (12 h ÷ 210) | cadastro corrente | **A corrompe no recálculo; B é obrigatório** |

Bloqueio para executar sozinho: o evento `0082` está com `CODIGOCALCULO=0` e sem fórmula, e o
catálogo de códigos de cálculo do RM **não tem** código para hora extra 50%/100% (só 118 e 119,
"hora extra calculada mês atual/próximo"). Sem fórmula, o RM não recalcula o valor — mantém o
lançado. Então o teste precisa de um evento com fórmula, ou de alguém rodando o cálculo pela
tela.

---

## Recomendação

**Cenário B, com o divisor escrito como número na fórmula.**

1. Cadastro vai para 210 em 16/12 — reflete o fato, e serve ponto, eSocial e admissões.
2. Evento da 1ª quinzena com `RC / 220` literal.
3. Eventos da 2ª quinzena com `RC / 210` literal.
4. Levantar quantos funcionários em jornada parcial e tratar em evento separado.

Se o teste do item 6 mostrar que o motor lê o histórico por data, B continua correto — só
deixa de ser a única opção. Se mostrar valor corrente, A fica proibido.

Em nenhum cenário A é melhor que B. A única vantagem dele seria não mexer no cadastro, e essa
vantagem desaparece no primeiro recálculo.
