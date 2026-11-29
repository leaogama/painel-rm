#!/usr/bin/env python3
"""PONTA A PONTA (v2) — folha 12/2026, caixa 01/2027, eventos 91xx.

Usa o desenho real da virada: um evento por quinzena, com divisor fixo.
  0082 / 2082  HE 50%    (÷220 na 1a quinzena / ÷210 na 2a)
  0083 / 2083  HE 100%   (÷220 na 1a quinzena / ÷210 na 2a)
  0155 / 2155  ADN       (÷220 na 1a quinzena / ÷210 na 2a)
  DSR sobre variáveis: fica só no 0102 tradicional. O RM calcula DSR pelo
  módulo Automação de Ponto, não é verba que se lança — por isso NÃO existe
  evento 210h para DSR.

  NUMERACAO (critério 0->2): o evento de 210h é o tradicional com o 0 trocado
  por 2 no primeiro dígito. 0082 -> 2082. A primeira quinzena NÃO tem evento
  novo: usa os tradicionais que já existem, e neles não se mexe.

Cadeia: motor do app gera o SQL → SQL roda na base real → saída vira linhas
→ motor classifica → compara com o esperado. Só leitura.

Uso:  python testar_ponta_a_ponta_91xx.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(AQUI, "..", "..", "index.html"))
ENGINE = os.path.join(AQUI, "engine.js")
BASE = "RM_EXEMPLO2306"

EVENTOS = [
    {"tipo": "HE50",  "desc": "Hora extra 50%",   "fator": 1.5, "dsr": True, "nat": "P", "codA": "0082", "codB": "2082"},
    {"tipo": "HE100", "desc": "Hora extra 100%",  "fator": 2.0, "dsr": True, "nat": "P", "codA": "0083", "codB": "2083"},
    {"tipo": "ADN",   "desc": "Adicional noturno", "fator": 0.2, "dsr": False, "nat": "P", "codA": "0155", "codB": "2155"},
]

CFG = {
    "alvo": "ssms", "colig": 1, "periodo": 1,
    "comp": "2026-12", "dataMud": "2026-12-16",
    "divA": 220, "divB": 210, "tol": 0.02, "arred": "",
    "feriados": "25", "sabado": True, "metodo": "periodo",
    "ptoIni": "2026-12-01", "ptoFim": "2026-12-31",
    "codDsr": "0102", "codBase": "",
}

# esperado: chave (chapa, tipo) -> status que o app DEVE dar
SEM_DSR = {"00006", "00017"}   # so tem ADN, e 0155 tem INCDSR=0 na base

ESPERADO = {
    ("00002", "HE50"):  "ok",  ("00002", "DSR"): "ok",
    ("00005", "HE100"): "ok",  ("00005", "DSR"): "ok",
    ("00006", "ADN"):   "ok",
    ("00018", "HE100"): "ok",  ("00018", "DSR"): "ok",
    ("00014", "HE50"):  "ok",  ("00014", "DSR"): "bad",   # só o DSR está errado
    ("00017", "ADN"):   "bad",   # divisores trocados; so tem ADN, e ADN nao gera DSR
    ("00008", "HE100"): "bad", ("00008", "DSR"): "ok",    # cadastro em 220
    ("00001", "HE50"):  "bad", ("00001", "DSR"): "ok",    # troca antecipada
}


def engine(req: dict) -> dict:
    r = subprocess.run(["node", ENGINE, APP], input=json.dumps(req),
                       capture_output=True, text=True, timeout=120)
    if not r.stdout.strip():
        raise RuntimeError(f"engine sem saida: {r.stderr[:500]}")
    d = json.loads(r.stdout)
    if not d.get("ok"):
        raise RuntimeError(f"engine erro: {d.get('erro')}")
    return d


def sqlcmd(consulta: str) -> list[list[str]]:
    r = subprocess.run(
        ["sqlcmd", "-S", "localhost", "-U", "sa", "-P", "sa", "-d", BASE,
         "-b", "-W", "-s", "|", "-Q", "SET NOCOUNT ON; " + consulta],
        capture_output=True, text=True, errors="replace", timeout=180)
    if r.returncode != 0:
        raise RuntimeError(f"sqlcmd falhou: {(r.stdout or '')[:400]} {(r.stderr or '')[:400]}")
    linhas = [l for l in (r.stdout or "").splitlines()
              if l.strip() and not set(l.strip()) <= {"-", "|", " "}]
    return [l.split("|") for l in linhas]


def num(txt: str):
    t = (txt or "").strip().replace(",", ".")
    if not t or t.upper() in ("NULL", "-"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def desenho_na_base() -> str:
    """Descobre em que desenho a base está.

    'catia'  — 1a quinzena nos tradicionais (0082/0083/0155/0102) e 2a nos 210h
               (2082/2083/2155/2102). Os dois conjuntos coexistem de propósito:
               o evento 210h é o tradicional com o 0 trocado por 2.
    '91xx'   — desenho antigo, com o par ÷220/÷210 nos eventos 91xx.
    'vazio'  — nada lançado.
    """
    try:
        linhas = sqlcmd(
            "SELECT CODEVENTO FROM PFFINANC "
            "WHERE CODCOLIGADA=1 AND ANOCOMP=2026 AND MESCOMP=12 "
            "AND CODEVENTO IN ('0082','0083','0155','2082','2083','2155',"
            "'9101','9102','9103','9104','9105','9106')")
    except Exception:
        return "desconhecido"
    cods = {(l[0] or "").strip() for l in linhas[1:]}
    tem_210 = cods & {"2082", "2083", "2155"}
    tem_91 = cods & {"9101", "9102", "9103", "9104", "9105", "9106"}
    trad = cods & {"0082", "0083", "0155"}
    if tem_210 and trad:
        return "catia"
    if tem_91:
        return "91xx"
    if tem_210:
        return "210h (sem tradicional na 1a)"
    if trad:
        return "só tradicional (2a quinzena sem evento 210h)"
    return "vazio"


def main() -> int:
    print("PONTA A PONTA — desenho da Cátia × base real RM_EXEMPLO2306 (eventos 210h)")
    print("Competência 12/2026 · caixa 01/2027 · 1ª quinzena tradicional ÷220, 2ª com 2xxx ÷210")
    print("=" * 98)

    # pré-condição: este teste assume os eventos TRADICIONAIS na 1ª quinzena
    desenho = desenho_na_base()
    if desenho != "catia":
        print(f"ABORTADO: a base está no desenho '{desenho}', este teste exige 'catia'.")
        print()
        print("  Este teste valida o desenho SIMPLIFICADO da Cátia:")
        print("  1ª quinzena com 0082/0083/0155 (tradicionais), 2ª com 2082/2083/2155.")
        print()
        print("  Para testar o desenho completo: python testar_ponta_a_ponta_91xx.py")
        print("  Para voltar ao desenho da Cátia: ajustar_cenario_desenho_catia.sql -v COMMIT=1")
        return 2

    d = engine({"acao": "sql", "cfg": CFG, "eventos": EVENTOS})
    sql = d["sql"]
    print(f"1) SQL gerado: {len(sql)} caracteres · DSR: {'sim' if ('0102' in sql) else 'NAO'}")

    tabela = sqlcmd(sql)
    if not tabela:
        print("ERRO: consulta não devolveu nada")
        return 1
    cab = [c.strip().upper() for c in tabela[0]]
    corpo = tabela[1:]
    print(f"2) executou no SQL Server: {len(corpo)} linhas")

    i = {c: k for k, c in enumerate(cab)}
    linhas, dsr_vals = [], {}
    for row in corpo:
        chapa = row[i["CHAPA"]].strip()
        tipo = (row[i["TIPO"]] or "").strip()
        if tipo == "DSR":
            dsr_vals[chapa] = num(row[i["VALOR_RM"]])
            continue
        linhas.append({
            "chapa": chapa, "nome": row[i["NOME"]].strip(),
            "salario": f"{num(row[i['SALARIO']]):.2f}".replace(".", ","),
            "jornA": f"{num(row[i['JORNADA_A']]):.2f}" if num(row[i["JORNADA_A"]]) else "",
            "jornB": "",
            "jornCad": f"{num(row[i['JORNADA_CADASTRO']]):.2f}" if num(row[i["JORNADA_CADASTRO"]]) else "",
            "tipo": tipo,
            "hA": str(num(row[i["HORAS_A"]]) or 0).replace(".", ","),
            "hB": str(num(row[i["HORAS_B"]]) or 0).replace(".", ","),
            "hT": str(num(row[i["HORAS_TOTAL"]]) or 0).replace(".", ","),
            "rm": f"{num(row[i['VALOR_RM']]):.2f}".replace(".", ","),
            "inc": (row[i["INC_CFG"]] or "") if "INC_CFG" in i else "",
        })
    print(f"3) convertido: {len(linhas)} eventos + {len(dsr_vals)} DSR")

    req = {"acao": "calcular", "cfg": CFG, "eventos": EVENTOS, "linhas": linhas,
           "dsr": {k: {"rm": f"{v:.2f}".replace(".", ",")}
                   for k, v in dsr_vals.items() if v is not None}}
    res = engine(req)["resultado"]

    print()
    print(f"{'CHAPA':7}{'TIPO':7}{'H_A':>7}{'H_B':>7}{'RM':>10}{'DEVIDO':>10}{'DIF':>9}{'STATUS':>7}{'PREV':>6}{'BATE':>6}")
    print("-" * 82)
    divergencias = []
    for r in res:
        ch, tipo = r["chapa"], r["tipo"]
        prev = ESPERADO.get((ch, tipo))
        veio = r["status"]
        if prev is not None and prev != veio:
            divergencias.append(((ch, tipo), prev, veio))
        f = lambda v: f"{v:>10.2f}" if isinstance(v, (int, float)) else f"{'—':>10}"
        hA, hB = r.get("hA"), r.get("hB")
        print(f"{ch:7}{tipo:7}"
              f"{(f'{hA:>7.1f}' if isinstance(hA,(int,float)) else f'{'—':>7}')}"
              f"{(f'{hB:>7.1f}' if isinstance(hB,(int,float)) else f'{'—':>7}')}"
              f"{f(r.get('rm'))}{f(r.get('esp'))}{f(r.get('dif'))}"
              f"{veio:>7}{str(prev or '--'):>6}{('sim' if prev == veio else ('--' if prev is None else 'NAO')):>6}")

    print()
    print("=" * 98)
    if divergencias:
        print(f"{len(divergencias)} divergência(s) entre previsto e resposta do app:")
        for chave, prev, veio in divergencias:
            print(f"  {chave[0]} {chave[1]}: previsto {prev}, veio {veio}")
        return 1

    # o app nao pode inventar DSR para quem nao tem evento com INCDSR=1
    tem_dsr = {r["chapa"] for r in res if r["tipo"] == "DSR"}
    inventado = sorted(tem_dsr & SEM_DSR)
    if inventado:
        print(f"ERRO: o app gerou DSR para quem so tem ADN (INCDSR=0): {', '.join(inventado)}")
        return 1

    pegos = [k for k, v in ESPERADO.items() if v == "bad"]
    print("O app respondeu exatamente o previsto, lendo os dados reais da base.")
    print(f"  · acusou os {len(pegos)} problemas plantados: " + ", ".join(f"{c}/{t}" for c, t in pegos))
    print("  · não acusou nada nos eventos corretos (5 funcionários)")
    print(f"  · não inventou DSR para {', '.join(sorted(SEM_DSR))} (só ADN, INCDSR=0)")

    # ---- prova de que a divergência tela x base é sinalizada ----
    EV_TELA_ERRADA = [dict(e, dsr=True) if e["tipo"] == "ADN" else e for e in EVENTOS]
    r2 = engine({"acao": "calcular", "cfg": CFG, "eventos": EV_TELA_ERRADA,
                 "linhas": linhas, "dsr": req["dsr"]})["resultado"]
    avisos = [r for r in r2 if r["tipo"] == "ADN" and any("INCDSR" in a for a in r.get("avisos") or [])]
    if not avisos:
        print("ERRO: a tela marcou ADN como gerador de DSR e o app nao avisou a divergencia.")
        return 1
    print(f"  · avisou a divergência tela×base em {len(avisos)} linha(s) de ADN:")
    print(f"      \"{avisos[0]['avisos'][0]}\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
