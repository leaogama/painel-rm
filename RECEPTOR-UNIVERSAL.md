# Receptor universal de painéis — Apps Script + Google Sheets

Um único script serve **qualquer** painel: cada painel grava na sua própria aba,
com as colunas que ele quiser. Sem backend, sem servidor, sem custo.

---

## O que já está no ar (painel da Catia)

| Item | Estado |
|---|---|
| Endpoint | `https://script.google.com/macros/s/AKfycbwSd6CX.../exec` — implantação **versionada 3**, `ANYONE_ANONYMOUS` |
| Script ID | `1clmRJDAUWZwM4vAEFVGOwDhEjNA0Y64rW87hvnIIqHdoGLtsom56sxZk` |
| Gerenciado por | **API/clasp** (`leaogama@gmail.com`) — não precisa mais clicar no navegador |
| Planilha | **Painel RM - respostas** |
| Aba de destino | **`painel-rm`** (nome vem do campo `origem` do painel) |
| Colunas | Quando · De · Tema · Prioridade · Pergunta · Resposta · Origem |
| Envio pelo painel | ✅ testado: *"Enviado. 1 resposta(s) confirmada(s) na planilha (aba "painel-rm")"* |

**Histórico de incidente (28/11/2026).** A URL antiga (`AKfycbzHuUI9...`) **morreu com 404** quando
a implantação foi substituída — o painel publicado ficou apontando para uma URL morta sem avisar.
Corrigido apontando para a implantação versionada 3. Lição: **implantação @HEAD não serve público**
(redireciona para login), e toda troca de implantação exige conferir a URL publicada depois.

**Atenção — mudança de aba.** A versão antiga gravava em `Respostas`. A universal grava numa aba com
o nome do `origem` enviado, então o painel RM agora escreve em **`painel-rm`**. As 9 linhas que
estavam em `Respostas` são testes antigos e podem ser apagadas.

---

## Instalar / atualizar o universal (5 minutos)

1. Abra a planilha → **Extensões → Apps Script**
2. **Ctrl+A** → **Delete** (apaga o script atual)
3. Cole todo o conteúdo de `apps-script-universal.gs`
4. **Ctrl+S**
5. **Implantar → Gerenciar implantações → ✏️ (editar) → Versão: "Nova versão" → Implantar**

> Editar a implantação **existente** mantém a mesma URL `/exec` — o painel da Catia
> continua funcionando sem eu mexer em nada.

Se preferir criar nova: **Implantar → Nova implantação → App da Web**, e me mande a URL nova.

### Versão 3 (opcional, melhoria de robustez)

A versão 2 funciona. A **3** corrige um detalhe: payload inválido **não cria mais aba vazia**.
Antes, `origem: "lixo"` com corpo inválido deixava uma aba em branco na planilha — quem tivesse
a URL podia poluir a planilha assim. Se quiser aplicar, repita o passo 5.

---

## Como qualquer painel chama

```javascript
fetch(URL, {
  method: 'POST',
  headers: {'Content-Type': 'text/plain;charset=utf-8'},  // text/plain evita preflight
  body: JSON.stringify({
    de:     'Quem está enviando',        // opcional
    origem: 'nome-do-painel',            // vira o nome da ABA
    colunas: ['campo2','campo1'],        // opcional: ordem das colunas
    respostas: [
      {campo1: 'valor', campo2: 'valor'},
      {campo1: 'outro', campo2: 'outro'}
    ]
  })
})
```

**Regras:**

- Cada **chave** do objeto vira uma **coluna** — qualquer nome, qualquer quantidade
- Cada **origem** vira uma **aba** separada na mesma planilha
- Coluna nova que apareça depois é **acrescida**, sem perder o histórico
- `respostas` tem que ser **lista de objetos** — lista vazia ou formato errado dá erro explícito

### Resposta de sucesso

```json
{"ok":true,"aba":"Painel Rm","gravadas":2,"total":15,
 "colunas":["Quando","De","Tema","Resposta","Origem"],
 "colunas_novas":["Tema","Resposta"],"texto_forcado":[]}
```

### Resposta de erro (e nada é gravado)

```json
{"ok":false,"erro":"campo \"respostas\" ausente ou nao e uma lista","aba":"Respostas"}
```

---

## Inspecionar o que existe

```
GET /exec                → lista todas as abas, colunas e contagem
GET /exec?origem=painel-rm → detalhe de uma aba
```

---

## Segurança — leia antes de usar

| Risco | Situação |
|---|---|
| **URL é pública** | Quem tiver a URL pode gravar. Não há senha nem token. |
| **Sem rate limit** | Nada impede milhares de POSTs. O Google limita por conta, mas é bom saber. |
| **Sem autenticação** | Não use para dado sensível de cliente. Nome de pessoa, sim; CPF, salário, senha, não. |
| **Limite de célula** | 50.000 caracteres. Acima disso o Sheets recusa e o receptor devolve `ok:false`. |
| **Anexo** | Não recebe arquivo. Só texto. Para arquivo, mande o link. |
| **Fórmula** | Valor começando com `=`, `+`, `-` ou `@` recebe formato texto antes de gravar, para não virar fórmula executável. |

**Mitigação simples:** se precisar de privacidade, use um campo `token` combinado entre painel e
script. Não está implementado — se quiser, é uma linha.

---

## Manutenção

- **Redeploy após editar o código:** Implantar → Gerenciar implantações → editar → Nova versão.
  Salvar o arquivo **não** atualiza o endpoint.
- **Renomear aba:** renomeie na planilha; o script cria de novo no próximo envio (a antiga fica).
- **Limpar testes:** selecione as linhas e apague. O script só acrescenta, nunca apaga.

---

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `apps-script-universal.gs` | **use este** — genérico, valida, não perde dado |
| `apps-script-recebe.gs` | antigo, específico do painel RM — mantido só para referência |
| `_teste_receptor.js` | 29 testes da lógica pura, roda em Node sem rede |

Rodar os testes:

```bash
node _teste_receptor.js "caminho/para/apps-script-universal.gs"
```
