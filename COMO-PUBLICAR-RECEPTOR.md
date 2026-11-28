# Publicar o receptor das respostas (5 minutos, uma vez só)

Objetivo: cada resposta que a Catia escrever no painel cai sozinha numa planilha Google.
Sem depender deste PC ligado, sem ela precisar baixar nada.

---

## Passo 1 — Criar a planilha

1. Abra no navegador: **https://sheets.new**
2. Renomeie (canto superior esquerdo) para: **Painel RM - respostas**

## Passo 2 — Abrir o editor de script

3. No menu da planilha: **Extensões → Apps Script**
4. Abre uma aba nova com um editor de código.

## Passo 3 — Colar o código

5. No editor, **selecione tudo** (Ctrl+A) e **apague** (Delete).
6. Abra o arquivo `apps-script-recebe.gs` (está nesta mesma pasta) e copie **tudo**.
7. Cole no editor.
8. Salve com **Ctrl+S**. Se pedir nome do projeto, digite `painel-rm`.

## Passo 4 — Publicar como aplicativo web

9. No canto superior direito, clique em **Implantar → Nova implantação**.
10. Clique na engrenagem ⚙ ao lado de "Selecionar tipo" e escolha **App da Web**.
11. Preencha:

| Campo | Valor |
|---|---|
| Descrição | `recebe respostas painel RM` |
| Executar como | **Eu (seu e-mail)** |
| Quem tem acesso | **Qualquer pessoa** |

> "Qualquer pessoa" é necessário porque o painel roda no GitHub Pages, que é outro domínio.
> Não é público no sentido de aparecer em busca — a URL é aleatória e longa. E o que se
> grava ali são as respostas dela para mim, não dado de cliente.

12. Clique em **Implantar**.

## Passo 5 — Autorizar

13. O Google vai pedir autorização. Clique em **Autorizar acesso**.
14. Escolha sua conta (leaogama@gmail.com).
15. Vai aparecer **"O Google não verificou este app"** — é esperado, é seu próprio script.
    Clique em **Avançado** → **Acessar painel-rm (não seguro)**.
16. Clique em **Permitir**.

## Passo 6 — Copiar a URL

17. Aparece uma URL terminando em **`/exec`**. Copie ela inteira.

Formato: `https://script.google.com/macros/s/AKfycb..../exec`

18. **Me mande essa URL.**

---

## O que eu faço depois

Com a URL em mão, eu:

1. gravo em `endpoint.json`
2. rodo `python gerar_painel.py`
3. publico no GitHub Pages
4. testo o envio de verdade (POST real, conferindo a linha na planilha)

A partir daí ela só preenche e clica em **"Enviar para o DATA"**.

---

## Teste rápido (opcional, antes de me mandar)

Cole a URL no navegador. Se aparecer algo assim, está funcionando:

```json
{"ok":true,"mensagem":"Painel RM ativo","planilha":"Painel RM - respostas","linhas_gravadas":0}
```

---

## Se der errado

| Sintoma | Causa provável |
|---|---|
| Página em branco ou "Script function not found" | Publicou como tipo errado — refaça o passo 10 (App da Web) |
| `{"ok":false,"erro":"..."}` | Copie a mensagem e me mande |
| Pede login ao abrir a URL | "Quem tem acesso" ficou como "Somente eu" — refaça o passo 11 |
| Planilha sem a aba "Respostas" | Normal antes do primeiro envio; o script cria sozinho |

---

## Como eu vou ler as respostas

Duas formas, e a segunda depende de você autorizar:

**A) Você me manda o link da planilha.** Eu peço para você publicar como CSV
(Arquivo → Compartilhar → Publicar na web → CSV) e leio direto. Simples e revogável.

**B) Você abre e me mostra.** Copia as linhas e cola aqui.

A opção A é melhor porque eu consigo reconferir sozinho depois. Mas é você que decide —
e pode revogar quando quiser em Compartilhar → Publicar na web → Parar publicação.
