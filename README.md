# painel-rm

Painel de consulta sobre **TOTVS Linha RM — folha de pagamento, eSocial e SST**, com as
tabelas legais vigentes, as armadilhas de cadastro e um bloco de revisão.

Acesse: **https://leaogama.github.io/painel-rm/**

## O que tem dentro

- **EC 141/2026** — fim da escala 6×1: cronograma de transição, divisores 210/200, efeito por
  perfil de trabalhador, regras da Portaria MTE 2.041/2026 e os 7 novos `tpJornada`.
- **Calculadora 2026** de INSS e IRRF, com o redutor novo.
- **Tabelas oficiais** de INSS (Portaria MPS/MF 13/2026) e IRRF.
- **S-1010 / Natureza de Rubrica** — regra NT 04/2025, erro 1984, roteiro de correção no RM e a
  lista das 24 (de 212) naturezas que aceitam `codIncCP` 15/16.
- **Armadilhas de prioridade** de evento e a ordem obrigatória do eSocial (S-1298/S-1299).
- **NR-1** e riscos psicossociais.

## Como o conteúdo é produzido

Tudo é conferido em **fonte oficial**: gov.br/esocial (leiautes S-1.3, Tabela 03, Notas Técnicas),
gov.br/inss, gov.br/fazenda, DOU/Casa Civil, Agência Câmara, gov.br/trabalho-e-emprego e a
documentação de produto da TOTVS (TDN / Central de Atendimento).

O que **não** foi confirmado aparece marcado como não confirmado. Quando há divergência entre a
norma e o comportamento do sistema, ela é registrada como divergência — não escondida.

## Estrutura

```
index.html                          painel publicado (gerado, não editar à mão)
src/gerar_painel.py                 gerador — fonte de verdade do HTML
src/perguntas.json                  perguntas (método + revisão)
src/naturezas-rubrica-codincCP.json Tabela 03 medida a partir do leiaute oficial
```

Para regerar:

```bash
python src/gerar_painel.py     # escreve index.html
```

O gerador falha de propósito se sobrar algum placeholder no HTML final.

## Privacidade

A página é **estática**: as respostas ficam no `localStorage` do próprio navegador de quem
responde e **nunca são enviadas a servidor algum**. Para devolver as respostas, o painel gera um
arquivo `.md` local.

Está publicado em repositório público porque o conteúdo é norma e tabela de domínio público —
não há dado de cliente aqui. A página tem `noindex, nofollow` e não é linkada de lugar nenhum.

## Validade

Os dados têm data de referência no topo da página. Tabela de contribuição muda todo janeiro;
Nota Técnica do eSocial muda a cada um ou dois meses. Confira a data antes de usar em cliente.
