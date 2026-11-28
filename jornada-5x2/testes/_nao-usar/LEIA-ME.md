# NÃO USAR — scripts de DML direto, retirados

Estes scripts inseriam em `PFFINANC` por `INSERT` direto. Foram retirados depois da
pesquisa documentada em `workspace/emgaia/estudo-dml-direto-no-rm.md`.

Motivo (fonte oficial TOTVS):
- DML direto em tabela do RM não é recomendado; tabelas `G*` têm CRC que dessincroniza
  e o conserto é **faturado**.
- `AMOVFUNDIA` (batidas de ponto) tem CRC próprio — INSERT direto invalida o ponto.
- Trigger é o que calcula os campos derivados; desabilitar e inserir grava dado
  inconsistente sem erro.
- `RM_EXEMPLO` não tem trigger em tabela de folha, então o DML **funciona aqui e quebra
  no cliente com TOTVS Audit ativo**.

Caminho correto: **Configurações → Importações → Importação de Dados do RM Labore**
(Funcionário I → Período de Ficha; Funcionário II → Ficha Financeira).
