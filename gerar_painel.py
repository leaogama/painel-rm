#!/usr/bin/env python3
"""Gera o painel HTML da Catia a partir de perguntas.json + naturezas-rubrica-codincCP.json.

Fonte de verdade = os JSON. O HTML e artefato: rode de novo quando aprender mais.
Uso:  python gerar_painel.py
"""
from __future__ import annotations

import json
import os
import re
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PERGUNTAS = os.path.join(AQUI, "perguntas.json")
NATUREZAS = os.path.join(AQUI, "naturezas-rubrica-codincCP.json")
ENDPOINT_CFG = os.path.join(AQUI, "endpoint.json")
RUBRICAS_CFG = os.path.expandvars(
    r"%LOCALAPPDATA%\hermes\profiles\data\skills\software-development"
    r"\totvs-rm-esocial\references\rubricas-dados.json")
SAIDA = os.path.join(AQUI, "index.html")
EVENTOS_JORNADA = os.path.join(AQUI, "eventos-jornada.json")


def carrega_eventos_jornada() -> dict:
    """Eventos impactados pela mudança de jornada 220 -> 210. Vazio = seção oculta."""
    if not os.path.exists(EVENTOS_JORNADA):
        return {}
    try:
        with open(EVENTOS_JORNADA, encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return {}


def monta_tabela_eventos(dados: dict) -> str:
    """Uma linha de <tr> por evento. Vazia = seção oculta."""
    eventos = dados.get("eventos") or []
    if not eventos:
        return ""

    def tag(tipo: str) -> str:
        cls = {"Provento": "p", "Desconto": "d", "Base": "b"}.get(tipo, "x")
        return f'<span class="tg {cls}">{tipo}</span>'

    linhas = []
    for e in eventos:
        fator = f'{e["fator"]:.4f}'.replace(".", ",") if e.get("fator") is not None else "—"
        if e.get("fator") is not None:
            fator = f'{e["fator"]:.4f}'.replace(".", ",")
        dsr = '<b>sim</b>' if e.get("dsr") else "não"
        mov = str(e.get("lanc") or 0)
        if e.get("sem_mov"):
            mov = '<span class="nova">0</span>'
        novo = e.get("novo_cod")
        if novo:
            etiqueta = ' <span class="tg ok">criado</span>' if e.get("criado") else ""
            novo_txt = f'<code>{novo}</code>{etiqueta}'
        else:
            novo_txt = "—"
        # atributo para o filtro do JS
        grupos = []
        if e["usa_jornada"]:
            grupos.append("jornada")
        if e.get("dsr"):
            grupos.append("dsr")
        if e.get("sem_mov"):
            grupos.append("semmov")
        linhas.append(
            f'<tr data-g="{" ".join(grupos)}">'
            f'<td class="num"><code>{e["cod"]}</code></td>'
            f'<td>{e["desc"]}</td>'
            f'<td>{tag(e["tipo"])}</td>'
            f'<td class="num">{fator}</td>'
            f'<td class="num">{dsr}</td>'
            f'<td class="num">{mov}</td>'
            f'<td class="num">{novo_txt}</td></tr>'
        )
    return "\n".join(linhas)


GRUPOS_NAV = [
    ("Virada 6×1 → 5×2", ["1", "14", "8", "10", "11"]),
    ("Folha e encargos", ["2", "3", "5"]),
    ("eSocial", ["4", "6"]),
    ("Saúde e segurança", ["7"]),
    ("Consultas", ["9"]),
    ("Método e acompanhamento", ["12", "13"]),
]

# menu lateral: links diretos para o que roda na nuvem
LINKS_NAV = [
    ("📋 Programa 5×2 (o app)", "jornada-5x2/", "abre o conferidor de jornada"),
    ("🧭 Como a conferência funciona", "jornada-5x2/entenda.html", "explicação para o cliente"),
]


def monta_navegacao(html: str, extra: list[tuple[str, str]] | None = None
                    ) -> tuple[str, str]:
    """Envolve cada <h2>N. Título</h2> num <section class="topico"> e monta o menu.

    Devolve (html_com_secoes, menu_html). Se não achar nenhum <h2> numerado,
    devolve o html intacto e menu vazio (o painel continua funcionando como página única).
    """
    padrao = re.compile(r'<h2>(\d+)\.\s*(.*?)</h2>')
    achados = list(padrao.finditer(html))
    if not achados:
        return html, ""

    titulos: dict[str, str] = {m.group(1): m.group(2) for m in achados}

    # insere os </section> e <section ...> de tras para frente, para os índices não mudarem
    for i in range(len(achados) - 1, -1, -1):
        m = achados[i]
        num = m.group(1)
        recorte_fim = achados[i + 1].start() if i + 1 < len(achados) else None
        if recorte_fim is not None:
            html = html[:recorte_fim] + "</section>\n\n" + html[recorte_fim:]
        html = html[:m.start()] + f'<section class="topico" id="t{num}" data-t="{num}">\n' + html[m.start():]

    # fecha a última seção antes do rodapé
    if "</section>" not in html[:html.find('<div class="rodape"')]:
        pass  # já foi fechada no laço acima (a última não teve próximo h2)
    # a última seção precisa de fechamento explícito: vai antes do </div> do conteudo
    html = html.replace('</div><!-- /conteudo -->',
                        '</section>\n\n</div><!-- /conteudo -->', 1)

    # ---- menu ----
    ordem_extra = {n for n, _ in (extra or [])}
    blocos = []
    for grupo, numeros in GRUPOS_NAV:
        botoes = []
        for n in numeros:
            if n not in titulos or n in ordem_extra:
                continue
            t = titulos[n]
            botoes.append(
                f'<button class="nav-btn" data-t="{n}" onclick="abrirTopico(\'{n}\')">'
                f'<span class="n">{n}.</span>{t}</button>'
            )
        if botoes:
            blocos.append(f'<div class="nav-g"><div class="nav-t">{grupo}</div>\n'
                          + "\n".join(botoes) + "</div>")

    # tópicos que não estão em nenhum grupo vão para "Outros"
    conhecidos = {n for _, ns in GRUPOS_NAV for n in ns}
    soltos = [n for n in titulos if n not in conhecidos and n not in ordem_extra]
    if soltos:
        botoes = [f'<button class="nav-btn" data-t="{n}" onclick="abrirTopico(\'{n}\')">'
                  f'<span class="n">{n}.</span>{titulos[n]}</button>' for n in sorted(soltos, key=int)]
        blocos.append('<div class="nav-g"><div class="nav-t">Outros</div>\n'
                      + "\n".join(botoes) + "</div>")

    if LINKS_NAV:
        links = ['<div class="nav-g"><div class="nav-t">Programa da Cátia</div>']
        for rotulo, url, desc in LINKS_NAV:
            links.append(f'<a class="nav-ext" href="{url}" title="{desc}">{rotulo}</a>')
        links.append("</div>")
        blocos.append("\n".join(links))

    return html, "\n".join(blocos)


def carrega_rubricas() -> list[dict]:
    """295 rubricas do material de treinamento. Lista vazia = secao oculta."""
    for caminho in (RUBRICAS_CFG, os.path.join(AQUI, "rubricas-dados.json")):
        if os.path.exists(caminho):
            try:
                with open(caminho, encoding="utf-8") as fh:
                    return json.load(fh).get("rubricas", [])
            except (json.JSONDecodeError, OSError):
                continue
    return []


def carrega_endpoint() -> str:
    """URL do Apps Script que recebe as respostas. Vazia = envio desativado."""
    if not os.path.exists(ENDPOINT_CFG):
        return ""
    try:
        with open(ENDPOINT_CFG, encoding="utf-8") as fh:
            return (json.load(fh).get("url") or "").strip()
    except (json.JSONDecodeError, OSError):
        return ""


def carrega_naturezas() -> tuple[list[dict], list[dict]]:
    """Devolve (aceitam_15_16, nao_aceitam) a partir da Tabela 03 medida."""
    with open(NATUREZAS, encoding="utf-8") as fh:
        bruto = json.load(fh)

    # dedup por (cod, inicio) — a tabela oficial repete codigo com vigencia dividida
    vistos: set[tuple[int, str]] = set()
    limpo: list[dict] = []
    for r in bruto:
        chave = (r["cod"], r["inicio"])
        if chave in vistos:
            continue
        vistos.add(chave)
        limpo.append(
            {
                "cod": r["cod"],
                "nome": r["nome"],
                "inicio": r["inicio"],
                "termino": r["termino"],
                "ok": str(r["aceita_15_16"]).strip().lower().startswith("sim"),
            }
        )

    aceita = [r for r in limpo if r["ok"]]
    # so as que realmente enganam: as mais usadas do dia a dia
    armadilhas = [
        r for r in limpo
        if not r["ok"] and r["cod"] in {
            1000, 1001, 1002, 1003, 1004, 1006, 1010, 1011, 1012, 1015, 1016
        }
    ]
    return aceita, armadilhas


def carrega_naturezas_todas() -> list[dict]:
    """Todas as naturezas da Tabela 03 (para o validador saber quem NAO aceita)."""
    with open(NATUREZAS, encoding="utf-8") as fh:
        bruto = json.load(fh)
    vistas: dict[int, dict] = {}
    for r in bruto:
        cod = r["cod"]
        ok = str(r["aceita_15_16"]).strip().lower().startswith("sim")
        # se houver conflito entre vigencias, prevalece o True (mais permissivo)
        if cod in vistas and vistas[cod]["ok"]:
            continue
        vistas[cod] = {"cod": cod, "nome": r["nome"], "ok": ok}
    return sorted(vistas.values(), key=lambda x: x["cod"])


TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive, nosnippet">
<meta name="referrer" content="no-referrer">
<title>__TITULO__</title>
<style>
  :root{
    --fg: var(--foreground, #1e293b);
    --muted: var(--muted-foreground, #64748b);
    --acc: var(--accent, #2563eb);
    --bd: var(--border, #e2e8f0);
    --card: var(--card, #f8fafc);
    --ok:#15803d; --warn:#b45309; --danger:#b91c1c;
  }
  *{box-sizing:border-box}
  body{
    color:var(--fg);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
    font-size:15px; line-height:1.55; margin:0 auto; padding:20px 22px 70px; max-width:1320px;
  }
  h1{font-size:24px;margin:0 0 4px;letter-spacing:-.02em}
  h2{font-size:17px;margin:34px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--bd);letter-spacing:-.01em}
  h3{font-size:14px;margin:18px 0 6px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
  p{margin:8px 0}
  a{color:var(--acc)}
  small{color:var(--muted)}
  code{background:var(--card);border:1px solid var(--bd);border-radius:4px;padding:1px 5px;font-size:.88em;
       font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
  .sub{color:var(--muted);font-size:13px;margin:0 0 18px}
  .topo{border:1px solid var(--bd);background:var(--card);border-radius:10px;padding:14px 16px;margin-bottom:16px}
  .alerta{border-left:4px solid var(--danger);background:rgba(185,28,28,.06);
          border-radius:0 8px 8px 0;padding:12px 16px;margin:14px 0}
  .alerta b{color:var(--danger)}
  .info{border-left:4px solid var(--acc);background:rgba(37,99,235,.06);
        border-radius:0 8px 8px 0;padding:12px 16px;margin:14px 0}
  .aviso{border-left:4px solid var(--warn);background:rgba(180,83,9,.07);
         border-radius:0 8px 8px 0;padding:12px 16px;margin:14px 0}
  table{border-collapse:collapse;width:100%;font-size:13.5px;margin:10px 0}
  th,td{border:1px solid var(--bd);padding:6px 9px;text-align:left;vertical-align:top}
  th{background:var(--card);font-weight:600;font-size:12.5px;text-transform:uppercase;letter-spacing:.03em;color:var(--muted)}
  tbody tr:nth-child(even){background:rgba(0,0,0,.015)}
  .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:12px 0}
  .box{border:1px solid var(--bd);border-radius:8px;padding:12px 14px;background:var(--card)}
  .box .k{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
  .box .v{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums;margin-top:2px}
  input,textarea,select{font:inherit;color:var(--fg);background:transparent;
        border:1px solid var(--bd);border-radius:6px;padding:7px 9px;width:100%}
  textarea{min-height:74px;resize:vertical}
  input:focus,textarea:focus{outline:2px solid var(--acc);outline-offset:1px}
  label{font-size:12.5px;color:var(--muted);display:block;margin:10px 0 4px;font-weight:600}
  button{font:inherit;font-weight:600;cursor:pointer;border-radius:7px;padding:9px 16px;
         border:1px solid var(--bd);background:var(--card);color:var(--fg)}
  button.prim{background:var(--acc);border-color:var(--acc);color:#fff}
  button:hover{filter:brightness(.96)}
  .btns{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
  .q{border:1px solid var(--bd);border-radius:9px;padding:13px 15px;margin:11px 0}
  .q.respondida{border-left:4px solid var(--ok)}
  .q .cab{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;margin-bottom:5px}
  .opcoes{display:flex;flex-direction:column;gap:3px;margin:6px 0 8px}
  .op{display:flex;align-items:flex-start;gap:8px;font-size:13.5px;color:var(--fg);
      font-weight:400;margin:0;padding:5px 8px;border:1px solid var(--bd);border-radius:6px;
      cursor:pointer;background:transparent}
  .op:hover{background:var(--card)}
  .op input{margin:2px 0 0;flex:0 0 auto;width:auto;accent-color:var(--acc);cursor:pointer}
  .op.marcada{border-color:var(--acc);background:rgba(37,99,235,.07)}
  .bloco-intro{font-size:13.5px;color:var(--muted);margin:4px 0 14px}
  .bloco-tit{font-size:18px;margin:30px 0 2px;letter-spacing:-.01em}
  .tag{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;
       padding:2px 7px;border-radius:20px;border:1px solid currentColor}
  .tag.alta{color:var(--danger)} .tag.media{color:var(--warn)} .tag.baixa{color:var(--muted)}
  .qtxt{font-weight:600;margin:2px 0 4px}
  .pq{font-size:13px;color:var(--muted);margin:0 0 8px}
  .st{font-size:12px;font-weight:600}
  .st.sim{color:var(--ok)} .st.nao{color:var(--muted)}
  .busca{margin:8px 0 4px;max-width:340px}
  .rodape{margin-top:44px;padding-top:14px;border-top:1px solid var(--bd);font-size:12.5px;color:var(--muted)}
  .oculto{display:none}
  /* tabelas largas rolam dentro do proprio bloco, sem esticar a pagina */
  .tbl-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:10px 0;max-width:100%}
  .tbl-wrap table{margin:0}
  body{overflow-wrap:break-word}
  h1,h2,h3,p,li,td,th{overflow-wrap:break-word}
  @media (max-width: 700px){
    body{padding:14px 12px 60px;font-size:14.5px;max-width:100%}
    h1{font-size:19px;line-height:1.25}
    h2{font-size:16px}
    h3{font-size:13px}
    table{font-size:12.5px}
    th,td{padding:5px 7px}
    .num{white-space:normal}
    .grid{grid-template-columns:1fr 1fr;gap:8px}
    .box .v{font-size:17px}
    .topo,.alerta,.info,.aviso{padding:10px 12px}
    code{overflow-wrap:anywhere}
  }
  @media print{ body{padding:0} .btns,button,.busca{display:none} .q{break-inside:avoid} }

  /* ══════════ navegação por tópicos ══════════ */
  .layout{display:flex;gap:26px;align-items:flex-start}
  .nav{position:sticky;top:14px;flex:0 0 238px;max-height:calc(100vh - 28px);overflow-y:auto;
       border:1px solid var(--bd);border-radius:10px;padding:10px;background:var(--card)}
  .nav-g{margin-bottom:12px}
  .nav-g:last-child{margin-bottom:0}
  .nav-t{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;
         color:var(--muted);padding:5px 7px 3px}
  .nav-btn{display:block;width:100%;text-align:left;font-size:13px;font-weight:500;line-height:1.35;
           padding:6px 8px;margin:1px 0;border:none;background:transparent;color:var(--fg);
           border-radius:6px;cursor:pointer}
  .nav-btn:hover{background:rgba(37,99,235,.09)}
  .nav-btn.on{background:var(--acc);color:#fff;font-weight:600}
  .nav-btn .n{opacity:.65;font-variant-numeric:tabular-nums;margin-right:5px;font-size:12px}
  .nav-btn.on .n{opacity:.85}
  .nav-ext{display:block;font-size:12.5px;padding:6px 8px;border-radius:6px;text-decoration:none;
           color:var(--acc);font-weight:600;border:1px dashed var(--bd);margin-top:3px}
  .nav-ext:hover{background:rgba(37,99,235,.09)}
  .conteudo{flex:1 1 auto;min-width:0}
  .topico{display:none}
  .topico.on{display:block}
  .topico h2{margin-top:0}
  .nav-toggle{display:none}
  @media (max-width: 900px){
    .layout{display:block}
    .nav{position:static;max-height:none;flex:none;margin-bottom:14px}
    .nav-toggle{display:block;width:100%;text-align:left;margin-bottom:8px}
    .nav.collapsed .nav-b{display:none}
  }
  @media print{ .nav,.nav-toggle{display:none} .topico{display:block!important} }

  /* ══════════ tabela de eventos × jornada ══════════ */
  .tg{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;
      padding:1px 6px;border-radius:20px;white-space:nowrap;display:inline-block}
  .tg.p{color:var(--ok);background:rgba(21,128,61,.12)}
  .tg.d{color:var(--danger);background:rgba(185,28,28,.11)}
  .tg.b{color:var(--acc);background:rgba(37,99,235,.13)}
  .tg.x{color:var(--muted);background:rgba(100,116,139,.13)}
  .tg.ok{color:#fff;background:var(--ok);font-size:9.5px;margin-left:3px}
  .nova{color:var(--muted)}
  .filtros{display:flex;gap:7px;flex-wrap:wrap;margin:10px 0}
  .fbtn{font-size:12.5px;font-weight:600;padding:6px 12px;border-radius:20px;
        border:1px solid var(--bd);background:transparent;color:var(--muted);cursor:pointer}
  .fbtn:hover{color:var(--fg);border-color:var(--acc)}
  .fbtn.ativo{background:var(--acc);border-color:var(--acc);color:#fff}
  .ok{border-left:4px solid var(--ok);background:rgba(21,128,61,.07);
      border-radius:0 8px 8px 0;padding:12px 16px;margin:14px 0}
  .ok b{color:var(--ok)}
  tr[hidden]{display:none}
</style>
</head>
<body>

<h1>__TITULO__</h1>
<p class="sub">Para <b>__PARA__</b> · montado por __DE__ · dados verificados até <b>__DATA_REF__</b></p>

<div class="topo">
  <b>O que é isto.</b> Um resumo do estado atual de folha, eSocial e SST no TOTVS RM, com fontes
  oficiais e datas de vigência. A parte de conhecimento é o que <b>eu apurei e respondo</b> —
  não é opinião, é o que está em fonte oficial, e onde eu não confirmei está dito.
  No fim há dois blocos: <b>decisões de método</b>, que só você pode tomar, e
  <b>revisão</b>, onde você me aponta erro — cada apontamento eu confiro na fonte antes de mudar
  qualquer coisa.
</div>

<div class="alerta" id="banner-urgencia">
  <b>Data que corre: 16/12/2026.</b> Entram em vigor os <b>2 dias de DSR</b>, a jornada de
  <b>42 horas</b> e o <b>divisor 210</b> (EC 141/2026 + Decreto 13.173/2026).
  <span id="dias-restantes"></span>
</div>

<div class="layout">

<aside class="nav" id="nav">
  <button class="nav-toggle" id="nav-toggle" onclick="toggleNav()">☰ Tópicos do painel</button>
  <div class="nav-b" id="nav-b">
__NAV__
  </div>
</aside>

<div class="conteudo" id="conteudo">

<h2>1. EC 141/2026 — fim da escala 6×1</h2>
<p>Promulgada em <b>16/10/2026</b>. Direito a <b>2 dias de repouso semanal remunerado</b>, um
preferencialmente aos domingos, <b>sem redução salarial</b>. Jornada máxima semanal cai de
<b>44 → 40 horas</b>, até 8h diárias.</p>

<table>
  <thead><tr><th>Data</th><th>O que passa a valer</th><th>Divisor</th></tr></thead>
  <tbody>
    <tr><td>16/10/2026</td><td>Promulgação</td><td>—</td></tr>
    <tr><td><b>16/12/2026</b></td><td>2 dias de DSR + jornada de <b>42h</b> semanais</td><td class="num"><b>210</b></td></tr>
    <tr><td><b>16/12/2027</b></td><td>Jornada de <b>40h</b> semanais</td><td class="num"><b>200</b></td></tr>
  </tbody>
</table>

<h3>Efeito no cálculo — o que muda por perfil</h3>
<table>
  <thead><tr><th>Perfil</th><th>Efeito</th></tr></thead>
  <tbody>
    <tr><td>Mensalista / quinzenalista</td>
        <td>O salário contratado <b>já remunera</b> os dias de descanso. A ampliação para 2 dias
            <b>não altera a base nem gera acréscimo</b>. Mantida a irredutibilidade do salário nominal.</td></tr>
    <tr><td>Horista</td>
        <td>DSR = horas trabalhadas na semana ÷ 6. Alternativa autorizada pela Portaria:
            incorporar os 2 dias no salário-hora com acréscimo fixo de <b>16,667% (1/6)</b>.</td></tr>
  </tbody>
</table>

<div class="aviso">
  <b>Efeito colateral que pega todo mundo.</b> Os divisores 210/200 elevam o valor da hora normal
  <i>sem</i> reduzir o salário nominal. Isso repercute em horas extras, adicional noturno e DSR —
  e, em cadeia, nas bases de <b>INSS patronal, RAT/FAP, Terceiros e FGTS</b>.
</div>

<h3>Portaria MTE nº 2.041/2026 — regras operacionais</h3>
<ul>
  <li>2 repousos de <b>24h consecutivas</b> cada, que podem ser consecutivos; não substituem o
      intervalo mínimo entre jornadas da CLT.</li>
  <li><b>Nunca mais de 6 dias consecutivos</b> sem ao menos uma folga.</li>
  <li>Compensação por ACT/CCT: média de 2 repousos no mês = <b>⌈(dias do mês ÷ 7) × 2⌉</b>.</li>
  <li>Trabalho no repouso sem folga compensatória na mesma semana → pagamento <b>em dobro</b>.</li>
  <li>Vedado iniciar férias nos <b>2 dias</b> que antecedem feriado ou DSR.</li>
  <li>12×36: permitido se a média respeitar o limite semanal. Turnos ininterruptos de
      revezamento mantêm 6h diárias, salvo negociação coletiva.</li>
</ul>

<h3>Reflexo no eSocial</h3>
<p><b>NT S-1.3 nº 08/2026</b> (24/11/2026): o campo <code>tpJornada</code> passa a <b>2 dígitos</b>,
com os códigos <b>13 a 19</b> para os arranjos de dois DSR. Afeta <b>S-2200</b> e <b>S-2206</b>.
Prazo divulgado para informar as mudanças de jornada: <b>15 de janeiro</b>.</p>
<table>
  <thead><tr><th>Cód.</th><th>Regra de jornada</th></tr></thead>
  <tbody>
    <tr><td class="num">13</td><td>Um DSR sempre no domingo, o outro em dia fixo da semana</td></tr>
    <tr><td class="num">14</td><td>Um DSR sempre no domingo, o outro em dia variável</td></tr>
    <tr><td class="num">15</td><td>Dois DSR variáveis, com coincidência periódica com o domingo</td></tr>
    <tr><td class="num">16</td><td>Dois DSR fixos distintos do domingo + folga extra periódica no domingo</td></tr>
    <tr><td class="num">17</td><td>Dois DSR variáveis, nunca coincidentes com o domingo</td></tr>
    <tr><td class="num">18</td><td>Dois DSR fixos, nunca coincidentes com o domingo</td></tr>
    <tr><td class="num">19</td><td>Regime compensatório ≠ 5×2, em CCT/ACT/portaria, média mínima de duas folgas</td></tr>
  </tbody>
</table>

<h2>2. Calculadora 2026 — INSS e IRRF</h2>
<p>Conferência rápida de desconto. Usa as faixas oficiais e o redutor novo do IRRF.
Determine o valor de <i>outras deduções</i> você mesma (dependentes, pensão, previdência privada)
— não fixei esse número porque não confirmei o valor vigente por dependente.</p>

<div class="grid">
  <div><label for="bruto">Salário bruto (R$)</label>
       <input id="bruto" type="number" step="0.01" min="0" value="3000" inputmode="decimal"></div>
  <div><label for="outras">Outras deduções (R$)</label>
       <input id="outras" type="number" step="0.01" min="0" value="0" inputmode="decimal"></div>
</div>

<div class="grid">
  <div class="box"><div class="k">INSS</div><div class="v" id="r-inss">—</div></div>
  <div class="box"><div class="k">Base do IRRF</div><div class="v" id="r-base">—</div></div>
  <div class="box"><div class="k">IRRF (após redutor)</div><div class="v" id="r-irrf">—</div></div>
  <div class="box"><div class="k">Líquido</div><div class="v" id="r-liq">—</div></div>
</div>
<p><small id="r-det"></small></p>

<div class="info">
  <b>Como o redutor realmente funciona (Lei 15.270/2025).</b> A fonte pagadora compara
  <b>desconto simplificado</b> (R$ 607,20 = 25% de R$ 2.428,80) com a <b>soma das deduções legais</b>
  (INSS, dependentes, pensão) e aplica a que gerar a <b>menor base</b>. Depois aplica o redutor,
  limitado ao imposto apurado. É por isso que <b>até R$ 5.000 o imposto zera</b> — confirmado nos
  exemplos oficiais da Receita (Exemplo 3: R$ 312,89 − R$ 312,89 = R$ 0,00).
  <br><br>
  A calculadora mostra qual das duas vias foi usada em cada caso. Acima de R$ 5.000 a via muda:
  em R$ 6.000 as deduções legais passam a ser mais vantajosas.
</div>

<h2>3. Tabelas oficiais 2026</h2>

<h3>INSS — empregado, doméstico e avulso</h3>
<p><small>Portaria Interministerial MPS/MF nº 13, de 09/01/2026 · competência jan/2026</small></p>
<table>
  <thead><tr><th>Salário de contribuição (R$)</th><th class="num">Alíquota</th></tr></thead>
  <tbody>
    <tr><td>Até 1.621,00</td><td class="num">7,5%</td></tr>
    <tr><td>1.621,01 a 2.902,84</td><td class="num">9%</td></tr>
    <tr><td>2.902,85 a 4.354,27</td><td class="num">12%</td></tr>
    <tr><td>4.354,28 até 8.475,55 (teto)</td><td class="num">14%</td></tr>
  </tbody>
</table>
<div class="info">
  <b>Duas regras que sempre pegam.</b> (1) Vínculos concomitantes: as remunerações são
  <b>somadas</b> para aplicar a alíquota, respeitado o teto. (2) <b>13º não soma</b> à remuneração
  mensal para enquadramento — a alíquota é aplicada <b>sobre os valores em separado</b>.
</div>

<h3>IRRF — tabela mensal</h3>
<p><small>A tabela tradicional <b>não mudou</b> em 2026. O que entrou foi o redutor.</small></p>
<table>
  <thead><tr><th>Base de cálculo (R$)</th><th class="num">Alíquota</th><th class="num">Dedução (R$)</th></tr></thead>
  <tbody>
    <tr><td>Até 2.428,80</td><td class="num">isento</td><td class="num">—</td></tr>
    <tr><td>2.428,81 a 2.826,65</td><td class="num">7,5%</td><td class="num">182,16</td></tr>
    <tr><td>2.826,66 a 3.751,05</td><td class="num">15%</td><td class="num">394,16</td></tr>
    <tr><td>3.751,06 a 4.664,68</td><td class="num">22,5%</td><td class="num">675,49</td></tr>
    <tr><td>Acima de 4.664,68</td><td class="num">27,5%</td><td class="num">908,73</td></tr>
  </tbody>
</table>

<h3>IRRF — redutor (aplicado depois da tabela)</h3>
<table>
  <thead><tr><th>Rendimento tributável mensal (R$)</th><th>Redução</th></tr></thead>
  <tbody>
    <tr><td>Até 5.000</td><td>Até <b>R$ 312,89</b>, limitado ao imposto apurado (na prática, zera)</td></tr>
    <tr><td>5.000,01 a 7.350</td><td><b>978,62 − (0,133145 × renda)</b>, até zerar em 7.350</td></tr>
    <tr><td>A partir de 7.350,01</td><td>Sem redução</td></tr>
  </tbody>
</table>

<h3>Desconto simplificado × deduções legais</h3>
<p><small>Lei nº 15.270, de 26/11/2025 · exemplos oficiais em gov.br/receitafederal</small></p>
<table>
  <thead><tr><th>Via</th><th>Base de cálculo</th><th>Quando vence</th></tr></thead>
  <tbody>
    <tr><td><b>Desconto simplificado</b></td>
        <td>Bruto − <b>R$ 607,20</b> (25% de R$ 2.428,80)</td>
        <td>Quando a dedução legal (INSS etc.) é <b>menor</b> que R$ 607,20 — típico até R$ 5.000</td></tr>
    <tr><td><b>Deduções legais</b></td>
        <td>Bruto − INSS − dependentes (R$ 189,59 cada) − pensão</td>
        <td>Quando a soma das deduções <b>supera</b> R$ 607,20 — típico acima de R$ 5.000</td></tr>
  </tbody>
</table>
<div class="aviso">
  <b>A fonte pagadora é obrigada a aplicar a mais vantajosa</b>, e o redutor é
  <b>limitado ao imposto apurado</b>. Quatro exemplos oficiais conferidos:
  R$ 3.036 → zerado · R$ 4.000 → zerado · R$ 5.000 → zerado · R$ 6.000 → <b>R$ 382,88</b> de IRRF.
  A calculadora acima reproduz os quatro.
</div>
<p><small>Aplica-se também ao 13º. Múltiplas fontes de renda exigem complementação na declaração
anual, mesmo que cada rendimento isolado seja inferior a R$ 5.000.</small></p>

<h2>4. S-1010 — Natureza de Rubrica × INSS 15/16</h2>
<p>Desde <b>29/08/2025</b> (NT S-1.3 nº 04/2025), verba com incidência de INSS <b>15</b> (exclusiva
do segurado — mensal) ou <b>16</b> (exclusiva do segurado — 13º) é validada <b>contra a Natureza
de Rubrica</b>. Se a natureza não permitir, o <b>S-1200</b>, o <b>S-2299</b> e o <b>S-2399</b> são
rejeitados pelo ambiente nacional.</p>

<div class="alerta">
  <b>Medição na Tabela 03 oficial: das 212 naturezas, só __N_ACEITA__ aceitam</b> <code>codIncCP</code> 15/16.
  E <b>Salário (1000) não está entre elas</b> — marcar “INSS exclusivo do segurado” em salário normal
  gera <b>erro 1984</b>.
</div>

<h3>As que aceitam</h3>
<input class="busca" id="busca-nat" type="search" placeholder="filtrar por código ou nome…">
<table>
  <thead><tr><th class="num" style="width:70px">Código</th><th>Natureza da rubrica</th><th style="width:180px">Vigência</th></tr></thead>
  <tbody id="tb-nat"></tbody>
</table>

<h3>As que não aceitam (e costumam ser marcadas por engano)</h3>
<table>
  <thead><tr><th class="num" style="width:70px">Código</th><th>Natureza da rubrica</th></tr></thead>
  <tbody>
    __LINHAS_ARMADILHA__
  </tbody>
</table>

<h3>Roteiro de correção no RM</h3>
<ol>
  <li><b>RH | Folha de Pagamento | Administração de Pessoal | Eventos | Eventos</b></li>
  <li>Filtrar por <code>INCINSSEXCLUSIVASEGURADO</code> ou <code>INCINSSEXCLUSIVASEGURADO13</code></li>
  <li>Conferir a coluna <b>Natureza da Rubrica (eSocial)</b></li>
  <li>Na Tabela 03, ver se <code>codIncCP</code> = <b>Sim</b> para essa natureza</li>
  <li><b>Sim</b> → nada a fazer. <b>Não</b> → trocar a natureza ou revisar a incidência</li>
  <li><b>Reenviar o S-1010 antes</b> dos remuneratórios, para o eSocial reconhecer</li>
</ol>
<div class="aviso">
  <b>Armadilha do <code>iniValid</code>.</b> Se o S-1010 for gerado com competência posterior ao
  período de apuração (ou à data de desligamento), o <code>iniValid</code> fica à frente e a
  correção <b>não vale</b> para o evento que falhou. Ajuste a <b>Competência do gatilho</b> do S-1010.
</div>

<h2>5. Armadilhas de evento — prioridade</h2>
<p>Regra do produto, não bug. Custam horas de depuração:</p>
<table>
  <thead><tr><th style="width:34%">Armadilha</th><th>Consequência</th></tr></thead>
  <tbody>
    <tr><td>Prioridade <b>≥ 83</b></td>
        <td>Não entra no cálculo de IRRF nem de INSS, <b>mesmo com a flag de incidência ligada</b></td></tr>
    <tr><td>Evento de <b>empréstimo</b></td>
        <td>Calcula <b>sempre por último</b>, ignorando a prioridade. Só prioridade 99 calcula depois</td></tr>
    <tr><td><b>Fórmula</b> e código de cálculo no mesmo evento</td>
        <td>A <b>fórmula vence</b> o código de cálculo</td></tr>
    <tr><td>Dependência entre eventos</td>
        <td>Ordem é <b>crescente</b>: se B depende de A, A precisa ter prioridade menor.
            Inverter zera o valor <b>sem mensagem de erro</b></td></tr>
  </tbody>
</table>

<h2>6. Ordem do eSocial — e o que trava</h2>
<table>
  <thead><tr><th style="width:26%">Grupo</th><th>Eventos</th></tr></thead>
  <tbody>
    <tr><td><b>1. Tabelas</b></td><td>S-1000, S-1005, S-1010, S-1020, S-1070</td></tr>
    <tr><td><b>2. Não periódicos</b></td><td>S-2190, S-2200, S-2205, S-2206, S-2210, S-2220, S-2230, S-2240, S-2298, S-2299, S-2300, S-2306, S-2399</td></tr>
    <tr><td><b>3. Periódicos</b></td><td>S-1200, S-1202, S-1207, S-1210, S-1260, S-1270, S-1280, S-1298, S-1299</td></tr>
  </tbody>
</table>
<div class="alerta">
  <b>Causa raiz de “não consigo corrigir”.</b> O <b>S-1299</b> é o <b>fechamento</b> dos eventos
  periódicos. Depois de enviado, a competência está fechada e a retificação falha. É preciso enviar
  o <b>S-1298 (reabertura)</b> antes de qualquer correção.
</div>

<h2>7. NR-1 e riscos psicossociais</h2>

<table>
  <thead><tr><th>Norma</th><th>Data</th><th>O que fez</th></tr></thead>
  <tbody>
    <tr><td>Portaria MTE nº 1.419</td><td>27/08/2024</td><td>Nova redação do capítulo <b>1.5 — GRO</b> e do Anexo I</td></tr>
    <tr><td>Portaria MTE nº 765</td><td>15/05/2025</td><td>Prorrogou a vigência para <b>25/05/2026</b></td></tr>
  </tbody>
</table>
<p>Exige identificar, avaliar e gerenciar <b>fatores de risco psicossociais</b> dentro do PGR/GRO,
com inventário de riscos e plano de ação documentados.</p>

<div class="alerta">
  <b>A dúvida mais comum, resolvida: psicossocial NÃO vai para o S-2240.</b>
  A TOTVS é explícita: os riscos psicossociais <b>não são enviados no evento S-2240</b> porque
  <b>não conferem direito à aposentadoria especial</b>. O eSocial usa a <b>Tabela 24</b>
  (Anexo IV do Decreto 3.048/1999), que traz apenas <b>agentes físicos, químicos e biológicos</b>.
</div>

<h3>Como o RM registra psicossocial</h3>
<table>
  <thead><tr><th>Item</th><th>Detalhe</th></tr></thead>
  <tbody>
    <tr><td>Onde marcar</td><td>Flag <b>“Psicossocial”</b> no cadastro de <b>Risco</b></td></tr>
    <tr><td>Onde grava</td><td>Coluna <code>Psicossocial</code> da tabela <b><code>VPPRARISCOS</code></b></td></tr>
    <tr><td>Quando aparece</td><td>Só para riscos com <b>Agente Agrupador = Ergonômico</b></td></tr>
    <tr><td>Versões com o recurso</td><td>12.1.2406.279 · 12.1.2410.235 · 12.1.2502.148 e superiores</td></tr>
  </tbody>
</table>
<div class="aviso">
  <b>Achado:</b> o artigo da linha <b>RM</b> da TOTVS cita vigência “26 de maio de <b>2025</b>”,
  enquanto o da linha <b>Datasul</b> cita “26 de maio de <b>2026</b>”. A Portaria 765/2025
  prorrogou para <b>25/05/2026</b>. O artigo RM está com a data errada — vale usar a portaria,
  não o artigo. Material do próprio fornecedor também precisa ser conferido.
</div>

<h2>8. Versão TOTVS que entrega cada exigência</h2>
<p>O que a Catia pediu: saber <b>qual versão/pacote do RM</b> traz cada recurso, para não prometer
o que a versão do cliente não tem.</p>

<table>
  <thead><tr><th>Exigência</th><th>Recurso no RM</th><th>Versão / origem</th></tr></thead>
  <tbody>
    <tr><td><b>NR-1 psicossocial</b></td>
        <td>Flag “Psicossocial” no cadastro de Risco, coluna em <code>VPPRARISCOS</code></td>
        <td><b>12.1.2406.279 · 12.1.2410.235 · 12.1.2502.148</b> e superiores</td></tr>
    <tr><td><b>Leiaute eSocial S-1.3</b></td>
        <td>Eventos conforme leiaute S-1.3</td>
        <td>Conferir a Biblioteca RM instalada contra a data de produção (02/12/2024)</td></tr>
    <tr><td><b><code>tpJornada</code> 2 dígitos (13–19)</b></td>
        <td>Campos do S-2200 / S-2206</td>
        <td>Disponível a partir de <b>01/12/2026</b>. Confirmar no leiaute da versão instalada</td></tr>
    <tr><td><b>eSocial — regra Natureza × INSS 15/16</b></td>
        <td>Filtro <code>INCINSSEXCLUSIVASEGURADO</code> + coluna Natureza da Rubrica</td>
        <td>Passou a valer em <b>29/08/2025</b> (NT 04/2025)</td></tr>
    <tr><td><b>FGTS Digital (processo trabalhista)</b></td>
        <td>Geração pelo FGTS Digital</td>
        <td>Obrigatório desde <b>01/05/2026</b></td></tr>
  </tbody>
</table>
<div class="info">
  <b>Como conferir a versão instalada no cliente:</b> no RM, menu <b>Ajuda → Sobre</b>, ou pela
  base com o comando oficial TOTVS de versão. A Biblioteca RM (ex.: <code>BIBLIOTECARM-12.1.xxxx</code>)
  indica a versão dos binários — não confundir com a versão da <b>base</b>, que pode estar em
  pacote anterior.
</div>

<h2>9. Consulta de rubricas — nome → natureza e incidências</h2>
<p>Base: <b>295 rubricas</b> do material de treinamento, cruzadas com a Tabela 03 do eSocial.
Serve para responder "qual natureza uso para essa verba" e conferir as incidências antes de
enviar. Nomes repetidos <b>não</b> são duplicata: são naturezas <b>alternativas válidas</b> —
a escolha entre elas é sua.</p>

<div class="grid">
  <div><label for="bRub">Buscar por nome da rubrica</label>
       <input id="bRub" type="search" placeholder="ex.: adicional noturno, férias, PLR…"></div>
  <div><label for="bNat">Filtrar por natureza (código)</label>
       <input id="bNat" type="number" placeholder="ex.: 1000"></div>
</div>
<p><small id="rubResumo"></small></p>
<div class="tbl-wrap" style="max-height:62vh;overflow:auto">
  <table>
    <thead><tr>
      <th>Rubrica</th><th>Natureza</th>
      <th class="num" style="width:64px">INSS</th><th class="num" style="width:64px">IRRF</th>
      <th class="num" style="width:64px">FGTS</th><th class="num" style="width:64px">PIS</th>
    </tr></thead>
    <tbody id="tbRub"></tbody>
  </table>
</div>

<h3>Validar combinação — natureza × INSS 15/16</h3>
<p>É a checagem que evita o <b>erro 1984</b>. Só as naturezas <b>Sim</b> aceitam incidência
exclusiva do segurado (15 mensal, 16 no 13º).</p>
<div class="grid">
  <div><label for="vNat">Natureza</label><input id="vNat" type="number" placeholder="ex.: 1000"></div>
  <div><label for="vInc">codIncCP</label><input id="vInc" type="number" placeholder="15 ou 16"></div>
</div>
<div id="vRes"></div>

<h2>10. Como preparar o RM — o plano do governo e da TOTVS</h2>
<p class="sub">Levantado em 28/11/2026. Os dois publicaram orientação, e são documentos
<b>diferentes</b>: um diz o que declarar, o outro diz como o produto reage. Um não substitui o outro.</p>

<h3>Quatro documentos, três assuntos</h3>
<div class="tbl-wrap">
<table>
<thead><tr><th>Quem</th><th>Documento</th><th>Serve para</th></tr></thead>
<tbody>
<tr><td><b>Governo (eSocial)</b></td><td>Notícia oficial "empregadores devem informar as mudanças até 15 de janeiro"</td><td>O que transmitir e até quando</td></tr>
<tr><td><b>TOTVS (TDN 1146462301)</b></td><td>"Fim da Escala 6X1 — Orientações no Produto"</td><td>Como o <b>cálculo</b> da folha reage</td></tr>
<tr><td><b>TOTVS (Central)</b></td><td>"Adequações no módulo Automação de Ponto à EC 141"</td><td>Como mexer em <b>horário e escala</b></td></tr>
<tr><td><b>TOTVS (Blog Fiscal)</b></td><td>"Redução da Jornada: Novas Regras para Cálculo e Escalas"</td><td>Recomendações a RH, DP, Jurídico e Contábil</td></tr>
</tbody>
</table>
</div>

<h3>Governo — o passo a passo oficial no eSocial</h3>
<div class="box">
<b>1.</b> Revisar a jornada contratual de <b>todos</b> os empregados com vínculo ativo.<br>
<b>2.</b> Enviar <b>S-2206</b> (Alteração de Contrato) com o <code>tpJornada</code> novo.<br>
<b>3.</b> Informar a carga horária semanal <code>qtdHrsSem</code> no novo limite.<br>
<b>4.</b> Admissões a partir de 16/12/2026 usam o código novo <b>já no S-2200</b>.
</div>
<p class="sub" style="margin-top:-6px">Os códigos novos ficam disponíveis no leiaute a partir de
<b>1º de dezembro</b> (NT S-1.3 nº 08/2026).</p>

<div class="aviso">
<b>A armadilha que o próprio eSocial destacou.</b> A atualização é necessária
<b>mesmo para quem já estava nos novos limites</b>. Funcionário que já tinha duas folgas e
trabalhava menos de 42 h <b>também precisa</b> ter o contrato atualizado — porque o que muda não
é só o número de horas, é o <b>código do leiaute</b>. A maioria dos códigos antigos deixa de ser
aceita para alteração ou admissão a partir de 16/12.
<br><br>
<b>Não dizer ao cliente:</b> "esse aqui já é 5×2, não precisa fazer nada". Precisa.
</div>

<div class="grid">
  <div class="box"><b>16/12/2026</b><br><span class="sub">A regra <b>passa a valer</b>. Descumprir
  a partir daqui já é infração.</span></div>
  <div class="box"><b>15/01/2027</b><br><span class="sub">Prazo para <b>declarar</b> ao eSocial.
  Trinta dias de defasagem entre cumprir e informar.</span></div>
</div>

<h3>TOTVS — o que a folha faz e o que não faz</h3>
<div class="tbl-wrap">
<table>
<thead><tr><th>Perfil</th><th>O que acontece</th></tr></thead>
<tbody>
<tr><td><b>Adiantamento</b></td><td>40% do salário, <b>valor não muda</b>. Só a jornada muda.</td></tr>
<tr><td><b>Mensalista</b></td><td>Cálculo <b>não muda</b> — a jornada e o salário cadastrados continuam valendo. <b>Se o valor mudou, o erro está no cadastro</b>, não na regra.</td></tr>
<tr><td><b>Horista</b></td><td>Impacta. A TDN mostra valor de evento igual ao cálculo anterior (jornada 220 h).</td></tr>
<tr><td><b>Hora extra</b></td><td>O evento atual <b>continua lendo a jornada do cadastro</b>. Mantendo o padrão, não precisa fórmula nem evento novo.</td></tr>
<tr><td><b>Atrasos e faltas</b></td><td>Mesma lógica. Faltas e perda de DSR seguem calculadas em dias, pelo salário do cadastro.</td></tr>
</tbody>
</table>
</div>

<div class="info">
<b>Evento novo só é necessário em um caso.</b> Se o cliente optar por usar as horas diárias
(252) ou por <b>proporcionalizar</b> a primeira quinzena, aí precisa de um evento específico
para as horas extras de 01 a 15/12/2026. Mantendo o cadastro padrão, <b>não precisa de nada</b>.
</div>

<h3>TOTVS — Automação de Ponto (o mais operacional)</h3>
<div class="alerta">
<b>A recomendação mais importante de todas.</b> A TOTVS orienta <b>criar horário novo ou
duplicar</b> — e <b>não</b> editar horário que já está vinculado a funcionário.
<br><br>
Editar horário vinculado "pode <b>sobrescrever registros anteriores</b>, comprometendo o
<b>histórico de ponto</b> em recálculos retroativos ou <b>fiscalizações do MTE</b>".
<br><br>
Ou seja: alterar o horário vinculado estraga o <b>passado</b> do funcionário — e o passado é
justamente o que se fiscaliza. A cópia nasce sem vínculo, então pode ser editada à vontade.
Vale também <b>entre coligadas</b>.
</div>

<div class="tbl-wrap">
<table>
<thead><tr><th>Frente</th><th>Ação recomendada</th></tr></thead>
<tbody>
<tr><td><b>Horário</b></td><td>Duplicar ou criar do zero com as 2 folgas. <b>Nunca</b> editar o que já está vinculado.</td></tr>
<tr><td><b>DSR</b></td><td>Sábado que estava marcado como <b>compensado</b> passa a <b>descanso</b>. Se as folgas forem <b>variáveis</b>, usar <b>grupo de descanso</b> em vez de horário fixo.</td></tr>
<tr><td><b>Escala</b></td><td>Associar o horário novo em 16/12 — de forma <b>global</b> (por intervalo) ou individual.</td></tr>
</tbody>
</table>
</div>

<h3>O que ninguém publicou — as três lacunas</h3>
<div class="tbl-wrap">
<table>
<thead><tr><th>Lacuna</th><th>Evidência</th></tr></thead>
<tbody>
<tr><td><b>DSR sobre variáveis no mês partido</b></td><td>A própria TOTVS manda "monitorar atos do MTE quanto ao DSR" — <b>ela não fechou</b>.</td></tr>
<tr><td><b>Divisor: 210 ou 252</b></td><td>A TDN trata como <b>"ponto ainda em discussão"</b>; o Decreto 13.173/2026 fixou <b>210</b>. Divergência entre a norma e a documentação de produto.</td></tr>
<tr><td><b>Ordem de execução</b></td><td>Nem governo nem TOTVS dizem <b>a sequência</b>. Cada consultor monta a sua.</td></tr>
</tbody>
</table>
</div>

<h3>A sequência que eu proponho, cruzando as quatro fontes</h3>
<p class="sub">Não é documento oficial — é a ordem que evita retrabalho, derivada do que eles orientam.</p>
<div class="tbl-wrap">
<table>
<thead><tr><th>#</th><th>Passo</th><th>Base</th></tr></thead>
<tbody>
<tr><td>1</td><td><b>Backup</b> da base e ambiente de homologação</td><td>prática TOTVS</td></tr>
<tr><td>2</td><td><b>Duplicar</b> horários e ajustar a cópia (2 folgas)</td><td>Central PTO §1</td></tr>
<tr><td>3</td><td>Sábado: <b>compensado → descanso</b></td><td>Central PTO §2</td></tr>
<tr><td>4</td><td><b>Grupo de descanso</b> se a folga for variável</td><td>Central PTO §2</td></tr>
<tr><td>5</td><td><b>Jornada no cadastro</b>: 220 h → 210 h (13200 → 12600 minutos)</td><td>TDN</td></tr>
<tr><td>6</td><td><b>Associar horário novo</b> em 16/12 (global por intervalo)</td><td>Central PTO §3</td></tr>
<tr><td>7</td><td><b>Testar a folha em homologação</b> — mensalista não pode mudar de valor</td><td>TDN</td></tr>
<tr><td>8</td><td><b>Conferir o cálculo</b> com o programa da jornada 5×2</td><td>—</td></tr>
<tr><td>9</td><td>Enviar <b>S-2206</b>; admissões novas via S-2200</td><td>eSocial</td></tr>
<tr><td>10</td><td>Revisar bases: <b>INSS patronal, RAT/FAP, Terceiros, FGTS</b></td><td>Blog TOTVS</td></tr>
</tbody>
</table>
</div>

<div class="info">
<b>O passo 8 é o único que verifica. Os outros nove alteram.</b> Sem ele, ninguém sabe se o
cálculo saiu certo até o funcionário reclamar — e aí a folha já está fechada e a guia recolhida.
</div>

<div class="aviso">
<b>Efeito cascata que se esquece.</b> Divisor menor eleva a hora, o que repercute em
<b>INSS patronal, RAT/FAP, Terceiros e FGTS</b>, além das provisões de férias e 13º. No fiscal,
o custo é dedutível em IRPJ/CSLL (Lucro Real) e mexe nas faixas de IRRF retido.
</div>

<p class="sub" style="margin-top:18px">
<b>Fontes:</b> gov.br/esocial (notícia oficial e FAQ 5.9/5.10) · tdn.totvs.com pageId=1146462301 ·
centraldeatendimento.totvs.com articles/44898478880791 (PTO) · totvs.com/blog/fiscal-clientes
(redução da jornada) · NT S-1.3 nº 08/2026 · Decreto nº 13.173/2026.
</p>

<h2>11. Qual versão do RM atende — e o risco em reais</h2>
<p class="sub">Levantado em 28/11/2026. Resposta curta: <b>o release corrente com patch de
nov/dez 2026</b> — e a nossa base local está oito releases atrás.</p>

<h3>Ciclo de vida oficial (situação hoje)</h3>
<div class="tbl-wrap">
<table>
<thead><tr><th>Versão</th><th>Situação</th><th>Recebe a NT 08/2026?</th></tr></thead>
<tbody>
<tr><td>12.1.2506</td><td><span class="tag">expirada</span></td><td><b>Não</b></td></tr>
<tr><td>12.1.2510</td><td><span class="tag">expirada</span></td><td><b>Não</b></td></tr>
<tr><td>12.1.2602</td><td>vigente</td><td><b>Não</b> — fora da janela corrente+anterior</td></tr>
<tr><td>12.1.2606</td><td>vigente (release anterior)</td><td><b>Provavelmente não</b> — só segurança/impeditivo é replicado nele</td></tr>
<tr><td><b>12.1.2610 + patch</b></td><td><b>release corrente</b> (14/10/2026)</td><td><b>Sim</b></td></tr>
<tr><td>12.1.2702</td><td>prevista 05/02/2027</td><td>—</td></tr>
</tbody>
</table>
</div>

<div class="alerta">
<b>A frase da TOTVS que define o mínimo.</b>
<br><br>
"Serão mantidos apenas os serviços de suporte, enquanto os serviços de atualização,
responsáveis por tratar itens de manutenção, melhorias e <b>mudanças de legislação</b> serão
tratados apenas na versão atual do produto, desde que seja no <b>release corrente ou anterior</b>."
<br><br>
E o aperto: "As manutenções serão realizadas <b>apenas na release atual (12.1.2610) e no próximo
release (12.1.2702)</b>. <b>Somente questões de segurança ou impeditivos</b> serão replicadas na
12.1.2606."
<br><br>
<b>Portanto:</b> a NT 08/2026 saiu em <b>24/11/2026</b>, depois do 12.1.2610 (14/10/2026). O
mínimo real é <b>12.1.2610 com o patch da NT 08/2026</b>. Confirmar o número do patch no TOTVS
Informa antes de prometer data ao cliente.
</div>

<h3>Contexto: o mínimo do leiaute S-1.3 (obrigatório desde 2024)</h3>
<div class="box">
Leiaute S-1.3 em produção desde <b>02/12/2024</b>. Mínimo do RM: <b>12.1.2402 e superiores</b>
(patches 12.1.2402.245, 12.1.2406.185, 12.1.2410.121 e superiores).
<br><br>
<b>Atenção:</b> a mudança para S-1.3 é <b>irreversível</b> — não volta para S-1.2. Fica em
Configurações | Parametrizador | eSocial | Configurações Gerais 1/7, campo "Versão do Leiaute".
Exige patch atualizado <b>e</b> <code>RM.Atualizador.exe</code> executado.
<br><br>
Quem está abaixo de 12.1.2402 <b>já está fora de conformidade desde dezembro de 2024</b> — risco
retroativo.
</div>

<h3>Onde a nossa base de teste está</h3>
<p>Medido na <code>RM_EXEMPLO</code>, tabela <code>GUPGATUALIZACAO</code>:</p>
<div class="grid">
  <div class="box"><b>12.1.2302</b><br><span class="sub">última versão aplicada (fev/2023)</span></div>
  <div class="box"><b>8 releases</b><br><span class="sub">atrás do mínimo do S-1.3</span></div>
  <div class="box"><b>~20 releases</b><br><span class="sub">atrás do mínimo da EC 141</span></div>
</div>
<p class="sub">A base não serve para testar envio de eSocial. <b>Mas o programa de conferência
continua funcionando nela</b> — ele lê tabelas de folha, que não mudaram de estrutura.</p>

<h3>A regra de validação do eSocial (o que é rejeitado)</h3>
<div class="tbl-wrap">
<table>
<thead><tr><th>Situação</th><th>Resultado</th></tr></thead>
<tbody>
<tr><td>Alteração com data <b>antes</b> de 01/12/2026 com código novo</td><td><b>Rejeitada</b> — os códigos novos não podem ser informados antes dessa data</td></tr>
<tr><td>Alteração com data <b>a partir de 16/12/2026</b> usando códigos <b>3, 4, 5, 6</b> (1 folga)</td><td><b>Rejeitada</b></td></tr>
<tr><td>Códigos aceitos a partir de 16/12/2026</td><td><b>2, 7, 9, 13, 14, 15, 16, 17, 18, 19</b></td></tr>
</tbody>
</table>
</div>

<h3>O risco em reais</h3>
<p class="sub">Multa por não informar alteração contratual (CLT art. 41, § único):
<b>R$ 201,27 a R$ 402,54 por empregado</b>. Em reincidência, dobra.</p>
<div class="tbl-wrap">
<table>
<thead><tr><th>Funcionários</th><th class="num">Mínimo</th><th class="num">Máximo</th><th class="num">Se reincidir</th></tr></thead>
<tbody>
<tr><td>10</td><td class="num">R$ 2.012,70</td><td class="num">R$ 4.025,40</td><td class="num">R$ 8.050,80</td></tr>
<tr><td>30</td><td class="num">R$ 6.038,10</td><td class="num">R$ 12.076,20</td><td class="num">R$ 24.152,40</td></tr>
<tr><td>50</td><td class="num">R$ 10.063,50</td><td class="num">R$ 20.127,00</td><td class="num">R$ 40.254,00</td></tr>
<tr><td>100</td><td class="num">R$ 20.127,00</td><td class="num">R$ 40.254,00</td><td class="num">R$ 80.508,00</td></tr>
<tr class="destaque"><td><b>200</b></td><td class="num"><b>R$ 40.254,00</b></td><td class="num"><b>R$ 80.508,00</b></td><td class="num"><b>R$ 161.016,00</b></td></tr>
<tr><td>500</td><td class="num">R$ 100.635,00</td><td class="num">R$ 201.270,00</td><td class="num">R$ 402.540,00</td></tr>
</tbody>
</table>
</div>
<div class="aviso">
<b>O ponto comercial.</b> A multa de <b>um único cliente de 200 pessoas</b> (R$ 40 mil a
R$ 80 mil) é maior que qualquer honorário razoável de atualização. Não é argumento de venda —
é a matemática do cliente.
</div>

<h3>Calendário de liberação da NT 08/2026</h3>
<p class="sub">Três pacotes de XSD com datas distintas — o leiaute evolui em etapas.</p>
<div class="tbl-wrap">
<table>
<thead><tr><th>Data</th><th>O que entra</th></tr></thead>
<tbody>
<tr><td><b>01/12/2026</b></td><td>Códigos de jornada novos liberados (antes disso, proibidos)</td></tr>
<tr><td><b>14/12/2026</b></td><td>Segundo pacote de XSD</td></tr>
<tr><td><b>16/12/2026</b></td><td>Regra vigente; códigos antigos de 1 folga passam a ser rejeitados</td></tr>
<tr><td><b>15/01/2027</b></td><td>Prazo final do S-2206</td></tr>
<tr><td><b>18/01/2027</b></td><td>Terceiro pacote de XSD</td></tr>
</tbody>
</table>
</div>

<h3>Checklist antes de prometer atualização</h3>
<div class="box">
<b>1.</b> Consultar <code>GUPGATUALIZACAO</code> → versão e patch atuais<br>
<b>2.</b> Está entre 12.1.2610 e 12.1.2606? Se não, <b>não é patch — é upgrade de release</b>
(mais tempo, mais risco)<br>
<b>3.</b> Confirmar no TOTVS Informa qual patch entrega a NT 08/2026 naquela release<br>
<b>4.</b> Verificar se há <b>Garantia Estendida</b> — muda o que a TOTVS atende em versão antiga<br>
<b>5.</b> Backup + homologação antes de tudo<br>
<b>6.</b> Rodar <code>RM.Atualizador.exe</code> — patch sozinho não basta<br>
<b>7.</b> Depois: conferir leiaute em S-1.3 e se <code>tpJornada</code> aceita 2 dígitos<br>
<b>8.</b> Só então rodar a conferência de cálculo
</div>

<h3>Como isso muda o escopo do serviço</h3>
<div class="tbl-wrap">
<table>
<thead><tr><th>Situação do cliente</th><th>O que o serviço inclui</th></tr></thead>
<tbody>
<tr><td>Já em 12.1.2610 + patch</td><td>Só cadastro (jornada, horário, escala) + conferência + S-2206</td></tr>
<tr><td>Em 12.1.2606</td><td>Provavelmente <b>subir para 2610</b> antes. É upgrade, não patch</td></tr>
<tr><td>Em 12.1.2510 ou anterior</td><td><b>Upgrade de release obrigatório</b> — projeto maior, com homologação</td></tr>
<tr><td>Abaixo de 12.1.2402</td><td>Além do upgrade, está fora de conformidade do S-1.3 <b>desde 12/2024</b> — risco retroativo</td></tr>
</tbody>
</table>
</div>

<p class="sub" style="margin-top:18px">
<b>Fontes:</b> totvs-help.zendesk.com (Ciclo de vida do software) · centraldeatendimento.totvs.com
articles/26091695488919 (Leiaute S-1.3) · informa.totvs.com (releases compatíveis) ·
totvs.com/blog/fiscal-clientes (NT 08/2026) · gov.br/esocial (NT S-1.3 nº 08/2026) ·
CLT art. 41 § único (valores de multa).
</p>

<h2>12. Método e revisão</h2>
<p>Fechado o conhecimento, aqui está o que depende de você. Nada disso é lacuna técnica minha —
a primeira parte é escolha de método, a segunda é onde você me corrige.</p>

<div id="lista-perguntas"></div>

<div class="btns">
  <button class="prim" id="btEnviar" onclick="enviar()">Enviar para o DATA</button>
  <button onclick="gerarRespostas()">Gerar respostas</button>
  <button onclick="baixar()">Baixar .md</button>
  <button onclick="limpar()">Limpar respostas</button>
</div>
<div class="info" id="status" style="display:none"></div>
<label for="saida-txt" class="oculto" id="lbl-saida">Texto consolidado — já selecionado, é só Ctrl+C</label>
<textarea id="saida-txt" class="oculto" rows="14" readonly></textarea>

<h2>13. Vigia diária — sua decisão, já em operação</h2>
<p>Você pediu revisão <b>todos os dias</b>, no mínimo uma vez. Isso está rodando: uma varredura
às <b>06:00</b> (horário de Brasília) compara o conteúdo de 8 fontes oficiais com o do dia anterior.
<b>Só te aviso quando algo muda de verdade</b> — mudança de menu, rodapé ou contador de visitas não conta.</p>

<div class="tab-wrap">
<table>
<thead><tr><th>Fonte vigiada</th><th>O que interessa nela</th></tr></thead>
<tbody>
<tr><td>eSocial — Notas Técnicas S-1.3</td><td>nota nova, leiaute novo, prazo de produção</td></tr>
<tr><td>eSocial — Documentação Técnica</td><td>versão de leiaute, avisos de manutenção</td></tr>
<tr><td>INSS — tabela de contribuição</td><td>faixas, alíquotas, teto</td></tr>
<tr><td>Receita Federal — tabelas de IRPF</td><td>faixas, deduções, redutor</td></tr>
<tr><td>MTE — NR-1 vigente</td><td>Portaria, item 1.5, GRO, psicossocial</td></tr>
<tr><td>MTE — manuais e publicações</td><td>manual GRO/PGR, guias de SST</td></tr>
<tr><td>FGTS Digital</td><td>nota orientativa, regra de recolhimento</td></tr>
<tr><td>TOTVS — blog fiscal</td><td>nota técnica, versão que atende a exigência</td></tr>
</tbody>
</table>
</div>

<div class="aviso">
<b>Como funciona na prática.</b> Às 06:00 o robô lê as 8 páginas e calcula uma "impressão digital"
do texto de cada uma. Se todas forem iguais às de ontem, ele encerra sem gastar nada e sem te
incomodar. Se alguma mudou, eu abro a página, leio o que mudou, avalio o impacto no RM e te aviso
com o prazo. Este painel é atualizado junto.
</div>

<div class="ok">
<b>Por que assim e não "toda hora".</b> Norma de folha não muda de madrugada para o dia. Uma vez
por dia, de manhã cedo, pega tudo antes de você começar a trabalhar e custa quase nada. Verificar
de hora em hora não traria informação nova — só ruído.
</div>

<h2>14. Eventos × jornada — o que muda de 220 h para 210 h</h2>
<p>Quais verbas do RM <b>usam a jornada do cadastro como divisor</b> e por isso mudam de valor na
virada. A lista não é opinião: o fator de cada evento foi <b>medido</b> sobre o movimento real da
base de exemplo. Se o evento calcula <code>valor = horas × (salário ÷ jornada) × fator</code>,
dividir o valor pelas horas e comparar com o salário-hora do cadastro dá a mesma razão para todos
os funcionários — é essa constância que prova a dependência.</p>

<div class="box">
  <div class="k">Eventos medidos</div><div class="v">__EV_MEDIDOS__</div>
</div>
<div class="box">
  <div class="k">Usam a jornada</div><div class="v">__EV_USAM__</div>
</div>
<div class="box">
  <div class="k">Entram na base do DSR</div><div class="v">__EV_DSR__</div>
</div>
<div class="box">
  <div class="k">Cadastrados sem movimento</div><div class="v">__EV_SEM_MOV__</div>
</div>

<p><small>Base: __EV_BASE__ · medição de __EV_DATA__. A medição exclui as 8 chapas que o teste
alterou, para o fator ser o da base TOTVS pura.</small></p>

<div class="alerta">
  <b>O adicional noturno não é o que geralmente se supõe.</b> A base da TOTVS paga o evento
  <code>0155</code> a <b>×1,0 (hora cheia)</b>, não ×0,2. Prova na chapa 00003, competência
  2011/08: 103,05 h × R$ 25,4978 = R$ 2.627,55, e o valor-hora efetivo pago é exatamente o
  salário-hora do cadastro. Não é erro da base — é <b>configuração</b>, e o cliente pode estar
  no outro regime. <b>Confirmar antes de criar o evento novo.</b>
</div>

<h3>Filtro</h3>
<div class="filtros" id="filtros-ev">
  <button class="fbtn ativo" data-f="todos">Todos (__EV_TOTAL__)</button>
  <button class="fbtn" data-f="jornada">Usam a jornada</button>
  <button class="fbtn" data-f="dsr">Entram no DSR</button>
  <button class="fbtn" data-f="semmov">Sem movimento</button>
</div>

<div class="tbl-wrap">
<table id="tb-eventos">
<thead><tr>
  <th>Código</th><th>Descrição (literal TOTVS)</th><th>Tipo</th><th>Fator medido</th>
  <th>DSR</th><th>Lanç.</th><th>Novo ÷210</th>
</tr></thead>
<tbody>
__EV_LINHAS__
</tbody>
</table>
</div>
<p><small><b>Fator</b> = multiplicador medido sobre o valor-hora do cadastro. <b>Lanç.</b> =
quantidade de lançamentos na base de exemplo. <b>Novo ÷210</b> = evento que substitui este na 2ª
quinzena, com divisor 210 fixo na fórmula.</small></p>

<h3>O que precisa ser criado</h3>
<p>A 1ª quinzena (01–15/12) continua com os eventos tradicionais: eles recebem o valor já apurado,
com o cadastro ainda em 220. A 2ª quinzena (16–31/12) usa eventos novos com divisor 210 escrito na
fórmula, e não lido do cadastro.</p>

<div class="aviso">
  <b>Fórmula padrão dos eventos novos:</b>
  <code>(HR('&lt;código do ponto&gt;') / 60) × (RC / 210) × &lt;fator&gt;</code><br>
  <code>HR('x')</code> = minutos lançados no evento · <code>RC</code> = salário nominal ·
  <code>210</code> = divisor fixo. O divisor estar escrito é o ponto central: é o que impede o
  evento de seguir o cadastro.
</div>

<div class="aviso">
  <b>Regra do DSR.</b> Todo evento com <code>INCDSR = 1</code> que ganhar par ÷210 precisa entrar na
  fórmula do DSR da 2ª quinzena. Hoje ela soma <code>C('9102') + C('9104') + C('9106')</code>.
  Criar evento novo com DSR e esquecer de somar ali faz o DSR sair <b>menor</b> do que deveria —
  erro silencioso, sem mensagem.
</div>

<h3>Perguntas para a Cátia — marque a resposta</h3>
<p><small>As opções estão em ordem de probabilidade: a primeira é o que eu apostaria. Pode marcar mais de uma
onde couber, e o campo embaixo de cada pergunta aceita texto livre. As respostas ficam salvas neste
aparelho enquanto você não envia.</small></p>

<div id="lista-eventos"></div>

<div class="btns">
  <button class="prim" id="btEnviarEv" onclick="enviar('btEnviarEv','status-ev')">Enviar respostas ao DATA</button>
  <button onclick="baixar()">Baixar respostas .md</button>
</div>
<div class="info" id="status-ev" style="display:none"></div>

<h3>Correções no meu próprio trabalho</h3>
__EV_CORRECOES__

</div><!-- /conteudo -->
</div><!-- /layout -->

<div class="rodape">
  <b>Fontes.</b> gov.br/esocial (leiautes S-1.3, Tabela 03, Notas Técnicas 04/2025 e 08/2026) ·
  gov.br/inss (tabela de contribuição mensal) · gov.br/fazenda (IRRF 2026) · DOU / Casa Civil
  (Decreto 13.173/2026) · Agência Câmara (EC 141/2026) · gov.br/trabalho-e-emprego (NR-1) ·
  TDN e Central de Atendimento TOTVS (conceito de produto).<br><br>
  <b>Validade.</b> Dados verificados até <b>__DATA_REF__</b>. Em folha e eSocial nada disso é
  permanente: a Tabela 03 muda a cada Nota Técnica e as faixas mudam todo janeiro. Confira a data
  antes de usar em cliente.
</div>

<script>
/* ===== DADOS ===== */
const BLOCOS = __BLOCOS_JSON__;
const PERGUNTAS = BLOCOS.flatMap(b => b.perguntas);
const NATUREZAS = __NATUREZAS_JSON__;
const NATUREZAS_TODAS = __NATUREZAS_TODAS_JSON__;
const RUBRICAS = __RUBRICAS_JSON__;
const TITULO_META = __META_JSON__;
const ENDPOINT = __ENDPOINT_JSON__;

/* ===== LOGICA PURA (testada fora do navegador) ===== */
const FAIXAS_INSS = [
  {ate: 1621.00, aliq: 0.075},
  {ate: 2902.84, aliq: 0.09},
  {ate: 4354.27, aliq: 0.12},
  {ate: 8475.55, aliq: 0.14}
];

function calcINSS(bruto){
  let total = 0, anterior = 0;
  for (const f of FAIXAS_INSS){
    if (bruto > anterior){
      const base = Math.min(bruto, f.ate) - anterior;
      total += base * f.aliq;
      anterior = f.ate;
    }
  }
  return Math.round(total * 100) / 100;
}

const FAIXAS_IRRF = [
  {ate: 2428.80, aliq: 0,     ded: 0},
  {ate: 2826.65, aliq: 0.075, ded: 182.16},
  {ate: 3751.05, aliq: 0.15,  ded: 394.16},
  {ate: 4664.68, aliq: 0.225, ded: 675.49},
  {ate: Infinity, aliq: 0.275, ded: 908.73}
];

/* Desconto simplificado mensal = 25% do limite da 1a faixa (25% de 2.428,80).
   Regra da Lei 15.270/2025: a fonte pagadora compara o desconto simplificado com a
   soma das deducoes legais e aplica o MAIS VANTAJOSO (a menor base de calculo). */
const DESC_SIMPLIFICADO = 607.20;

function calcImpostoTabela(base){
  const f = FAIXAS_IRRF.find(x => base <= x.ate);
  const imp = base * f.aliq - f.ded;
  return Math.max(0, Math.round(imp * 100) / 100);
}

function calcRedutor(renda){
  if (renda <= 5000) return 312.89;
  if (renda <= 7350) return Math.max(0, 978.62 - 0.133145 * renda);
  return 0;
}

function calcular(bruto, outras){
  const inss = calcINSS(bruto);
  const baseSimpl = Math.max(0, Math.round((bruto - DESC_SIMPLIFICADO) * 100) / 100);
  const baseLegal = Math.max(0, Math.round((bruto - inss - outras) * 100) / 100);
  const usaSimpl = baseSimpl < baseLegal;
  const base = usaSimpl ? baseSimpl : baseLegal;
  const impostoTabela = calcImpostoTabela(base);
  const redutor = Math.min(calcRedutor(bruto), impostoTabela);
  const irrf = Math.max(0, Math.round((impostoTabela - redutor) * 100) / 100);
  const liquido = Math.round((bruto - inss - irrf - outras) * 100) / 100;
  return {inss, base, baseSimpl, baseLegal, usaSimpl, impostoTabela,
          redutor: Math.round(redutor*100)/100, irrf, liquido};
}

/* Persistencia: guarda {sel:[...], txt:"..."} por pergunta.
   Aceita formato antigo (texto puro) para nao perder resposta ja digitada. */
function carregaResp(id){
  try {
    const raw = localStorage.getItem('catia-rm:' + id);
    if (!raw) return {sel: [], txt: ''};
    if (raw.charAt(0) === '{'){
      const o = JSON.parse(raw);
      return {sel: Array.isArray(o.sel) ? o.sel : [], txt: o.txt || ''};
    }
    return {sel: [], txt: raw};
  } catch(e){ return {sel: [], txt: ''}; }
}

function salvaResp(id, sel, txt){
  const vazio = (!sel || !sel.length) && !(txt || '').trim();
  if (vazio) localStorage.removeItem('catia-rm:' + id);
  else localStorage.setItem('catia-rm:' + id, JSON.stringify({sel: sel || [], txt: txt || ''}));
}

function respostaDe(id){
  const {sel, txt} = carregaResp(id);
  const partes = [];
  if (sel.length) partes.push(sel.join('; '));
  if ((txt || '').trim()) partes.push(txt.trim());
  return partes.join(' — ');
}

function montarTexto(){
  const linhas = [];
  linhas.push('# Painel TOTVS RM — respostas');
  linhas.push('');
  linhas.push('De: __PARA__');
  linhas.push('Gerado em: ' + new Date().toLocaleString('pt-BR'));
  linhas.push('Dados do painel apurados até: ' + TITULO_META.data_referencia);
  linhas.push('');
  let n = 0;
  for (const b of BLOCOS){
    const doBloco = b.perguntas.filter(q => respostaDe(q.id));
    if (!doBloco.length) continue;
    linhas.push('# ' + b.titulo);
    linhas.push('');
    for (const q of doBloco){
      n++;
      linhas.push('## ' + n + '. ' + q.pergunta);
      linhas.push('');
      linhas.push('_Tema: ' + q.tema + ' · prioridade: ' + q.prioridade + '_');
      linhas.push('');
      linhas.push(respostaDe(q.id));
      linhas.push('');
    }
  }
  if (n === 0) linhas.push('_Nenhuma resposta ainda._');
  return {texto: linhas.join('\n'), respondidas: n};
}
/* ===== FIM LOGICA PURA ===== */

/* ===== UI ===== */
function esc(s){
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
                  .replace(/"/g,'&quot;').replace(/'/g,'&#39;');
}
function brl(v){
  return 'R$ ' + v.toLocaleString('pt-BR', {minimumFractionDigits:2, maximumFractionDigits:2});
}

function atualizarCalculo(){
  const bruto = parseFloat(document.getElementById('bruto').value) || 0;
  const outras = parseFloat(document.getElementById('outras').value) || 0;
  const r = calcular(bruto, outras);
  document.getElementById('r-inss').textContent = brl(r.inss);
  document.getElementById('r-base').textContent = brl(r.base);
  document.getElementById('r-irrf').textContent = brl(r.irrf);
  document.getElementById('r-liq').textContent = brl(r.liquido);
  let det = 'Base adotada: ' +
            (r.usaSimpl ? 'desconto simplificado de R$ 607,20'
                        : 'deduções legais (INSS + outras)') +
            ' · imposto pela tabela: ' + brl(r.impostoTabela) +
            ' · redutor aplicado: ' + brl(r.redutor);
  if (r.redutor >= r.impostoTabela && r.impostoTabela > 0){
    det += ' (redutor zerou o imposto — renda até R$ 5.000)';
  }
  document.getElementById('r-det').textContent = det;
}

function renderNaturezas(filtro){
  const f = (filtro || '').toLowerCase().trim();
  const tb = document.getElementById('tb-nat');
  const lista = NATUREZAS.filter(n =>
      !f || String(n.cod).includes(f) || n.nome.toLowerCase().includes(f));
  if (!lista.length){
    tb.innerHTML = '<tr><td colspan="3"><small>Nenhuma natureza com esse filtro.</small></td></tr>';
    return;
  }
  tb.innerHTML = lista.map(n =>
    '<tr><td class="num">' + n.cod + '</td><td>' + esc(n.nome) + '</td>' +
    '<td><small>' + esc(n.inicio) + ' → ' + esc(n.termino || '—') + '</small></td></tr>'
  ).join('');
}

function opcoesHTML(q){
  if (!q.opcoes || !q.opcoes.length) return '';
  const {sel} = carregaResp(q.id);
  const tipo = q.tipo === 'multipla' ? 'checkbox' : 'radio';
  return '<div class="opcoes">' + q.opcoes.map((o, k) => {
    const marcada = sel.indexOf(o) >= 0;
    return '<label class="op' + (marcada ? ' marcada' : '') + '">' +
      '<input type="' + tipo + '" name="op-' + q.id + '" value="' + esc(o) + '"' +
      (marcada ? ' checked' : '') + '>' +
      '<span>' + esc(o) + '</span></label>';
  }).join('') + '</div>';
}

function renderBlocos(containerId, filtro){
  const alvo = document.getElementById(containerId);
  if (!alvo) return 0;
  let html = '';
  let global = 0;
  for (const b of BLOCOS){
    if (filtro && !filtro(b.id)) continue;
    html += '<h3 class="bloco-tit">' + esc(b.titulo) + '</h3>';
    if (b.intro) html += '<p class="bloco-intro">' + esc(b.intro) + '</p>';
    for (const q of b.perguntas){
      global++;
      const r = respostaDe(q.id);
      const {txt} = carregaResp(q.id);
      const cls = r ? 'q respondida' : 'q';
      const st = r
        ? '<span class="st sim">✓ respondida</span>'
        : '<span class="st nao">em branco</span>';
      const temOpcoes = q.opcoes && q.opcoes.length;
      const ph = temOpcoes
        ? (q.tipo === 'multipla' ? 'Complemento, se quiser…' : 'Observação, se quiser…')
        : 'Sua resposta…';
      html += '' +
        '<div class="' + cls + '" id="q-' + q.id + '">' +
          '<div class="cab">' +
            '<span class="tag ' + q.prioridade + '">' + q.prioridade + '</span>' +
            '<small>' + esc(q.tema) + '</small>' +
            '<span style="flex:1"></span>' + st +
          '</div>' +
          '<div class="qtxt">' + global + '. ' + esc(q.pergunta) + '</div>' +
          '<p class="pq"><b>Por que importa:</b> ' + esc(q.porque) + '</p>' +
          (q.retorno_data ? '<div class="info" style="margin:8px 0"><b>Retorno do DATA:</b> ' +
                            esc(q.retorno_data) + '</div>' : '') +
          opcoesHTML(q) +
          '<textarea id="ta-' + q.id + '" placeholder="' + esc(ph) + '">' + esc(txt) + '</textarea>' +
        '</div>';
    }
  }
  alvo.innerHTML = html;
  return global;
}

function renderPerguntas(){
  // perguntas de método/revisão na seção 12; perguntas de eventos na seção 14
  renderBlocos('lista-perguntas', id => id !== 'eventos');
  renderBlocos('lista-eventos', id => id === 'eventos');
  ligarEventos();   // uma vez só, depois dos dois render
}

function marcarEstado(id){
  const box = document.getElementById('q-' + id);
  if (!box) return;
  const st = box.querySelector('.st');
  const r = respostaDe(id);
  if (r){
    box.classList.add('respondida');
    st.className = 'st sim'; st.textContent = '✓ respondida';
  } else {
    box.classList.remove('respondida');
    st.className = 'st nao'; st.textContent = 'em branco';
  }
}

function ligarEventos(){
  for (const q of PERGUNTAS){
    const ta = document.getElementById('ta-' + q.id);
    if (!ta) continue;

    const persistir = () => {
      const caixas = Array.from(
        document.querySelectorAll('input[name="op-' + q.id + '"]:checked')
      ).map(c => c.value);
      try {
        salvaResp(q.id, caixas, ta.value);
      } catch(e) {
        const s = document.getElementById('status');
        s.style.display = 'block';
        s.textContent = 'Atenção: o navegador bloqueou o salvamento automático. ' +
                        'Sua resposta está na tela, mas clique em "Gerar respostas" antes de fechar.';
        return;
      }
      marcarEstado(q.id);
    };

    ta.addEventListener('input', persistir);

    for (const inp of document.querySelectorAll('input[name="op-' + q.id + '"]')){
      inp.addEventListener('change', () => {
        // radio: marca só a escolhida; checkbox: reflete o estado
        for (const outro of document.querySelectorAll('input[name="op-' + q.id + '"]')){
          const lab = outro.closest('.op');
          if (lab) lab.classList.toggle('marcada', outro.checked);
        }
        persistir();
      });
    }
  }
}

/* Envia as respostas para a planilha (Apps Script).
   Content-Type text/plain evita o preflight OPTIONS, que o Apps Script nao trata. */
async function enviar(idBotao, idStatus){
  const s = document.getElementById(idStatus || 'status');
  const bt = document.getElementById(idBotao || 'btEnviar');
  s.style.display = 'block';

  const preenchidas = PERGUNTAS.filter(q => respostaDe(q.id));
  if (!preenchidas.length){
    s.className = 'aviso';
    s.textContent = 'Nenhuma resposta preenchida ainda. Escreva ao menos uma acima.';
    return;
  }

  if (!ENDPOINT){
    s.className = 'aviso';
    s.innerHTML = '<b>Envio ainda não configurado.</b> O endereço da planilha não foi ' +
                  'inserido neste painel. Use “Baixar .md” e mande o arquivo.';
    return;
  }

  const respostas = preenchidas.map(q => ({
    tema: q.tema,
    prioridade: q.prioridade,
    pergunta: q.pergunta,
    resposta: respostaDe(q.id)
  }));

  const rotulo = bt.textContent;
  bt.disabled = true;
  bt.textContent = 'Enviando…';
  s.className = 'info';
  s.textContent = 'Enviando ' + respostas.length + ' resposta(s)…';

  try {
    const resp = await fetch(ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify({ de: 'Catia', origem: 'painel-rm', respostas: respostas })
    });

    const txt = await resp.text();
    let j = null;
    try { j = JSON.parse(txt); } catch(e){}

    if (j && j.ok){
      // Reporta o que o SERVIDOR confirmou, não o que tentamos enviar.
      const gravadas = (typeof j.gravadas === 'number') ? j.gravadas : respostas.length;
      const aba = j.aba ? ' (aba “' + esc(j.aba) + '”)' : '';
      s.className = 'info';
      s.innerHTML = '<b>Enviado.</b> ' + gravadas + ' resposta(s) confirmada(s) na ' +
                    'planilha' + aba + '. O DATA já pode ler.';
      bt.textContent = 'Enviado ✓';
    } else {
      throw new Error(j && j.erro ? j.erro : ('resposta inesperada: ' + txt.slice(0, 160)));
    }
  } catch (err) {
    s.className = 'alerta';
    s.innerHTML = '<b>Não consegui enviar.</b> ' + esc(String(err && err.message || err)) +
                  '<br>Suas respostas continuam salvas neste aparelho. ' +
                  'Use “Baixar .md” como alternativa — nada foi perdido.';
    bt.textContent = rotulo;
  } finally {
    bt.disabled = false;
    if (bt.textContent.indexOf('Enviado') < 0) bt.textContent = rotulo;
    s.scrollIntoView({ block: 'nearest' });
  }
}

function gerarRespostas(){
  const {texto, respondidas} = montarTexto();
  const ta = document.getElementById('saida-txt');
  const lbl = document.getElementById('lbl-saida');
  const s = document.getElementById('status');
  ta.classList.remove('oculto');
  lbl.classList.remove('oculto');
  ta.value = texto;
  ta.focus();
  ta.select();
  s.className = 'info';
  s.style.display = 'block';
  if (respondidas === 0){
    s.textContent = 'Nenhuma resposta ainda. Preencha ao menos uma pergunta acima.';
  } else {
    s.innerHTML = '<b>' + respondidas + ' resposta(s)</b> consolidada(s). O texto está ' +
                  'selecionado — Ctrl+C copia. Ou use “Baixar .md”.';
  }
}

function baixar(){
  const {texto} = montarTexto();
  const blob = new Blob([texto], {type: 'text/markdown;charset=utf-8'});
  const a = document.createElement('a');
  const d = new Date();
  const stamp = d.getFullYear() + '-' +
                String(d.getMonth()+1).padStart(2,'0') + '-' +
                String(d.getDate()).padStart(2,'0');
  a.href = URL.createObjectURL(blob);
  a.download = 'respostas-catia-' + stamp + '.md';
  a.click();
  URL.revokeObjectURL(a.href);
}

function limpar(){
  if (!confirm('Apagar todas as respostas deste painel?')) return;
  for (const q of PERGUNTAS){
    try { localStorage.removeItem('catia-rm:' + q.id); } catch(e){}
  }
  renderPerguntas();
  document.getElementById('saida-txt').classList.add('oculto');
  document.getElementById('lbl-saida').classList.add('oculto');
  document.getElementById('status').style.display = 'none';
}
function envolveTabelas(){
  document.querySelectorAll('table').forEach(t => {
    const pai = t.parentElement;
    if (pai && pai.classList.contains('tbl-wrap')) return;
    const w = document.createElement('div');
    w.className = 'tbl-wrap';
    pai.insertBefore(w, t);
    w.appendChild(t);
  });
}

/* ---- Consulta de rubricas (295 do material de treinamento) ---- */
function normTxt(s){
  return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
}

function renderRubricas(){
  const q = normTxt(document.getElementById('bRub').value);
  const nq = document.getElementById('bNat').value.trim();
  const tb = document.getElementById('tbRub');
  const resumo = document.getElementById('rubResumo');

  let lista = RUBRICAS;
  if (q) lista = lista.filter(r => normTxt(r.nome).indexOf(q) >= 0);
  if (nq) lista = lista.filter(r => String(r.nat) === nq);

  resumo.textContent = lista.length + ' rubrica(s)' +
    (lista.length > 150 ? ' — refine a busca para ver menos' : '');

  const L = 150;
  tb.innerHTML = lista.slice(0, L).map(r => {
    const nat = NATUREZAS.find(n => n.cod === r.nat);
    const alerta = (r.inss === '15' || r.inss === '16') && nat && nat.ok === false;
    return '<tr' + (alerta ? ' style="background:rgba(185,28,28,.08)"' : '') + '>' +
      '<td>' + esc(r.nome) + (alerta ? ' <b style="color:#b91c1c">⚠</b>' : '') + '</td>' +
      '<td>' + r.nat + ' — ' + esc(r.nat_nome) + '</td>' +
      '<td class="num">' + esc(r.inss) + '</td>' +
      '<td class="num">' + esc(r.irrf) + '</td>' +
      '<td class="num">' + esc(r.fgts) + '</td>' +
      '<td class="num">' + esc(r.pis) + '</td></tr>';
  }).join('') || '<tr><td colspan="6"><small>Nenhuma rubrica com esse filtro.</small></td></tr>';
}

function validarCombinacao(){
  const nat = parseInt(document.getElementById('vNat').value, 10);
  const inc = parseInt(document.getElementById('vInc').value, 10);
  const alvo = document.getElementById('vRes');
  if (!nat || !inc){ alvo.innerHTML = ''; return; }

  const n = NATUREZAS_TODAS.find(x => x.cod === nat);
  if (inc !== 15 && inc !== 16){
    alvo.innerHTML = '<div class="info"><b>OK.</b> codIncCP ' + inc +
      ' não exige compatibilidade de natureza — a regra da NT 04/2025 vale só para 15 e 16.</div>';
    return;
  }
  if (!n){
    alvo.innerHTML = '<div class="aviso"><b>Indeterminado.</b> Natureza ' + nat +
      ' não está na Tabela 03 medida (cons. NT 06/2026). Confira na tabela oficial do eSocial.</div>';
    return;
  }
  if (n.ok === true){
    alvo.innerHTML = '<div class="info"><b>OK.</b> Natureza ' + nat + ' (' + esc(n.nome) +
      ') aceita codIncCP ' + inc + '.</div>';
  } else {
    alvo.innerHTML = '<div class="alerta"><b>Vai dar erro 1984.</b> Natureza ' + nat + ' (' +
      esc(n.nome) + ') <b>não</b> aceita codIncCP ' + inc +
      '. Corrija a natureza ou a incidência antes de enviar o S-1010.</div>';
  }
}

/* Diagnostico: com ?debug=1 mede o overflow horizontal e escreve no titulo
   para eu poder conferir de fora (chrome --dump-dom). Nao afeta uso normal. */
function relataOverflow(){
  if (!/[?&]debug=1/.test(location.search)) return;
  const sw = document.documentElement.scrollWidth;
  const cw = document.documentElement.clientWidth;
  const d = document.createElement('div');
  d.style.cssText = 'position:fixed;bottom:0;left:0;right:0;background:#000;color:#0f0;' +
                    'font:12px monospace;padding:6px;z-index:9999';
  d.textContent = 'scrollWidth=' + sw + ' clientWidth=' + cw + ' overflow=' + (sw - cw) + 'px';
  document.body.appendChild(d);
  document.title = 'OVERFLOW=' + (sw - cw);
}

function diasAte(){
  const alvo = new Date('2026-12-16T00:00:00-03:00');
  const hoje = new Date();
  const dias = Math.ceil((alvo - hoje) / 86400000);
  const el = document.getElementById('dias-restantes');
  if (dias > 1) el.textContent = 'Faltam ' + dias + ' dias.';
  else if (dias === 1) el.textContent = 'É amanhã.';
  else if (dias === 0) el.textContent = 'É hoje.';
  else el.textContent = 'Já em vigor há ' + Math.abs(dias) + ' dias.';
}

document.getElementById('bruto').addEventListener('input', atualizarCalculo);
document.getElementById('outras').addEventListener('input', atualizarCalculo);
document.getElementById('busca-nat').addEventListener('input', e => renderNaturezas(e.target.value));
document.getElementById('bRub').addEventListener('input', renderRubricas);
document.getElementById('bNat').addEventListener('input', renderRubricas);
document.getElementById('vNat').addEventListener('input', validarCombinacao);
document.getElementById('vInc').addEventListener('input', validarCombinacao);

atualizarCalculo();
renderNaturezas('');
renderRubricas();
renderPerguntas();
envolveTabelas();
diasAte();
relataOverflow();

/* ══════════════ navegação por tópicos ══════════════ */
function abrirTopico(n, semHash, semRolar) {
  var alvo = document.getElementById('t' + n);
  if (!alvo) return;
  document.querySelectorAll('.topico').forEach(function (s) {
    s.classList.toggle('on', s === alvo);
  });
  document.querySelectorAll('.nav-btn').forEach(function (b) {
    b.classList.toggle('on', b.dataset.t === String(n));
  });
  if (!semHash && location.hash !== '#t' + n) {
    history.replaceState(null, '', '#t' + n);
  }
  // no mobile, fecha o menu depois de escolher
  if (window.innerWidth <= 900) document.getElementById('nav').classList.add('collapsed');
  // rola para o TOPO DO CONTEÚDO — mas só quando o usuário pediu um tópico.
  // Na carga inicial não rola: o cabeçalho (título, aviso de prazo) deve aparecer.
  if (semRolar) return;
  var topo = document.getElementById('conteudo');
  if (topo) {
    var y = topo.getBoundingClientRect().top + window.pageYOffset - 12;
    window.scrollTo({ top: y, behavior: 'smooth' });
  }
}

function toggleNav() {
  document.getElementById('nav').classList.toggle('collapsed');
}

(function iniciarNav() {
  var hash = (location.hash || '').replace('#t', '');
  var alvo = hash && document.getElementById('t' + hash) ? hash : null;
  if (!alvo) {
    var primeiro = document.querySelector('.topico');
    alvo = primeiro ? primeiro.dataset.t : null;
  }
  if (alvo) {
    // limpa o hash ANTES de posicionar, para o navegador não rolar sozinho
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
    abrirTopico(alvo, true, true);   // sem rolar: mantém o cabeçalho visível
  }
  window.addEventListener('hashchange', function () {
    var h = (location.hash || '').replace('#t', '');
    if (h && document.getElementById('t' + h)) abrirTopico(h, true);
  });
})();

/* ══════════════ filtro da tabela de eventos ══════════════ */
(function filtroEventos() {
  var caixa = document.getElementById('filtros-ev');
  if (!caixa) return;
  caixa.addEventListener('click', function (ev) {
    var b = ev.target.closest('.fbtn');
    if (!b) return;
    caixa.querySelectorAll('.fbtn').forEach(function (x) { x.classList.remove('ativo'); });
    b.classList.add('ativo');
    var f = b.dataset.f;
    document.querySelectorAll('#tb-eventos tbody tr').forEach(function (tr) {
      var g = (tr.dataset.g || '').split(' ');
      tr.hidden = !(f === 'todos' || g.indexOf(f) !== -1);
    });
  });
})();
</script>
</body>
</html>
"""


def main() -> None:
    with open(PERGUNTAS, encoding="utf-8") as fh:
        dados = json.load(fh)

    aceita, armadilhas = carrega_naturezas()
    naturezas_todas = carrega_naturezas_todas()
    endpoint = carrega_endpoint()
    rubricas = carrega_rubricas()
    ev = carrega_eventos_jornada()
    meta = dados["meta"]
    blocos = dados["blocos"]
    perguntas = [q for b in blocos for q in b["perguntas"]]

    linhas_armadilha = "\n    ".join(
        f'<tr><td class="num">{r["cod"]}</td><td>{r["nome"]}</td></tr>' for r in armadilhas
    )

    html = TEMPLATE
    html = html.replace("__TITULO__", meta["titulo"])
    html = html.replace("__PARA__", meta["para"])
    html = html.replace("__DE__", meta["de"])
    html = html.replace("__DATA_REF__", date.fromisoformat(meta["data_referencia"]).strftime("%d/%m/%Y"))
    html = html.replace("__N_ACEITA__", str(len(aceita)))
    html = html.replace("__LINHAS_ARMADILHA__", linhas_armadilha)
    # JSON puro (sem escape HTML) para dentro do <script>
    html = html.replace("__BLOCOS_JSON__", json.dumps(blocos, ensure_ascii=False))
    html = html.replace("__PERGUNTAS_JSON__", json.dumps(perguntas, ensure_ascii=False))
    html = html.replace("__NATUREZAS_JSON__", json.dumps(aceita, ensure_ascii=False))
    html = html.replace("__NATUREZAS_TODAS_JSON__", json.dumps(naturezas_todas, ensure_ascii=False))
    html = html.replace("__META_JSON__", json.dumps(meta, ensure_ascii=False))
    html = html.replace("__ENDPOINT_JSON__", json.dumps(endpoint, ensure_ascii=False))
    html = html.replace("__RUBRICAS_JSON__", json.dumps(rubricas, ensure_ascii=False))

    # ---- seção 14: eventos × jornada ----
    totais = (ev.get("meta") or {}).get("totais") or {}
    ev_meta = ev.get("meta") or {}
    html = html.replace("__EV_MEDIDOS__", str(totais.get("medidos", "—")))
    html = html.replace("__EV_USAM__", str(totais.get("usam_jornada", "—")))
    html = html.replace("__EV_DSR__", str(totais.get("com_dsr", "—")))
    html = html.replace("__EV_SEM_MOV__", str(totais.get("sem_movimento", "—")))
    html = html.replace("__EV_TOTAL__", str(len(ev.get("eventos") or [])))
    html = html.replace("__EV_BASE__", str(ev_meta.get("base", "—")))
    html = html.replace("__EV_DATA__", str(ev_meta.get("data", "—")))
    html = html.replace("__EV_LINHAS__", monta_tabela_eventos(ev))

    perguntas_ev = ""  # as perguntas de eventos vivem em perguntas.json (bloco 'eventos')
    html = html.replace("__EV_PERGUNTAS__", perguntas_ev)

    correcoes_ev = "".join(
        f"<li>{c}</li>" for c in (ev.get("correcoes") or [])
    )
    correcoes_ev = f"<ul>{correcoes_ev}</ul>" if correcoes_ev else "<p><small>—</small></p>"
    html = html.replace("__EV_CORRECOES__", correcoes_ev)

    # ---- navegação por tópicos (depois do conteúdo, antes de validar sobras) ----
    html, nav = monta_navegacao(html)
    html = html.replace("__NAV__", nav)

    # guarda de sanidade: nenhum placeholder pode sobrar no arquivo final
    sobras = [t for t in ("__BLOCOS_JSON__", "__PERGUNTAS_JSON__", "__NATUREZAS_JSON__",
                          "__NATUREZAS_TODAS_JSON__", "__META_JSON__", "__ENDPOINT_JSON__",
                          "__RUBRICAS_JSON__", "__TITULO__", "__PARA__", "__DE__",
                          "__DATA_REF__", "__N_ACEITA__", "__LINHAS_ARMADILHA__",
                          "__EV_MEDIDOS__", "__EV_USAM__", "__EV_DSR__", "__EV_SEM_MOV__",
                          "__EV_TOTAL__", "__EV_BASE__", "__EV_DATA__", "__EV_LINHAS__",
                          "__EV_PERGUNTAS__", "__EV_CORRECOES__", "__NAV__")
              if t in html]
    if sobras:
        raise SystemExit(f"ERRO: placeholders nao substituidos: {sobras}")

    with open(SAIDA, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)

    print(f"OK  {SAIDA}")
    print(f"    {len(html)} bytes")
    print(f"    {len(perguntas)} perguntas | {len(aceita)} naturezas 15/16 | {len(armadilhas)} armadilhas")


if __name__ == "__main__":
    main()
