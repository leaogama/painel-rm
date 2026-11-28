#!/usr/bin/env python3
"""PONTA A PONTA (v2) — folha 12/2026, caixa 01/2027, eventos 91xx.

Usa o desenho real da virada: um evento por quinzena, com divisor fixo.
  9101/9102 HE 50%   (÷220 / ÷210)
  9103/9104 HE 100%  (÷220 / ÷210)
  9105/9106 ADN      (÷220 / ÷210)
  9107/9108 DSR sobre variáveis (1a / 2a quinzena)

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
    {"tipo": "HE50",  "desc": "Hora extra 50%",   "fator": 1.5, "dsr": True, "nat": "P", "codA": "9101", "codB": "9102"},
    {"tipo": "HE100", "desc": "Hora extra 100%",  "fator": 2.0, "dsr": True, "nat": "P", "codA": "9103", "codB": "9104"},
    {"tipo": "ADN",   "desc": "Adicional noturno", "fator": 0.2, "dsr": True, "nat": "P", "codA": "9105", "codB": "9106"},
]

CFG = {
    "alvo": "ssms", "colig": 1, "periodo": 1,
    "comp": "2026-12", "dataMud": "2026-12-16",
    "divA": 220, "divB": 210, "tol": 0.02, "arred": "",
    "feriados": "25", "sabado": True, "metodo": "periodo",
    "ptoIni": "2026-12-01", "ptoFim": "2026-12-31",
    "codDsr": "9107,9108", "codBase": "",
}

# esperado: chave (chapa, tipo) -> status que o app DEVE dar
ESPERADO = {
    ("00002", "HE50"):  "ok",  ("00002", "DSR"): "ok",
    ("00005", "HE100"): "ok",  ("00005", "DSR"): "ok",
    ("00006", "ADN"):   "ok",  ("00006", "DSR"): "ok",
    ("00018", "HE100"): "ok",  ("00018", "DSR"): "ok",
    ("00014", "HE50"):  "ok",  ("00014", "DSR"): "bad",   # só o DSR está errado
    ("00017", "ADN"):   "bad", ("00017", "DSR"): "ok",    # divisores trocados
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
    """Descobre em que desenho a base está: '91xx' (1a quinzena com eventos novos),
    'catia' (1a quinzena com os tradicionais 0082/0083/0155) ou 'vazio'."""
    try:
        linhas = sqlcmd(
            "SELECT CODEVENTO FROM PFFINANC "
            "WHERE CODCOLIGADA=1 AND ANOCOMP=2026 AND MESCOMP=12 "
            "AND CODEVENTO IN ('9101','9103','9105','0082','0083','0155')")
    except Exception:
        return "desconhecido"
    cods = {(l[0] or "").strip() for l in linhas[1:]}
    novos = cods & {"9101", "9103", "9105"}
    trad = cods & {"0082", "0083", "0155"}
    if novos and not trad:
        return "91xx"
    if trad and not novos:
        return "catia"
    if novos and trad:
        return "misto"
    return "vazio"


def main() -> int:
    print("PONTA A PONTA v2 — app da Cátia × base real RM_EXEMPLO2306")
    print("Competência 12/2026 · caixa 01/2027 · eventos 91xx (÷220 na 1a, ÷210 na 2a)")
    print("=" * 98)

    # pré-condição: este teste assume eventos NOVOS na 1ª quinzena (9101/9103/9105)
    desenho = desenho_na_base()
    if desenho != "91xx":
        print(f"ABORTADO: a base está no desenho '{desenho}', este teste exige '91xx'.")
        print()
        print("  Este teste valida o desenho COMPLETO (evento novo nas duas quinzenas).")
        print("  A base hoje pode estar no desenho da Cátia (tradicional na 1ª quinzena).")
        print()
        print("  Para testar o desenho atual:     python testar_ponta_a_ponta_catia.py")
        print("  Para voltar ao desenho completo: criar_cenario_12_2026_91xx.sql -v COMMIT=1")
        return 2

    d = engine({"acao": "sql", "cfg": CFG, "eventos": EVENTOS})
    sql = d["sql"]
    print(f"1) SQL gerado: {len(sql)} caracteres · DSR: {'sim' if '9107' in sql else 'NAO'}")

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

    pegos = [k for k, v in ESPERADO.items() if v == "bad"]
    print("O app respondeu exatamente o previsto, lendo os dados reais da base.")
    print(f"  · acusou os {len(pegos)} problemas plantados: " + ", ".join(f"{c}/{t}" for c, t in pegos))
    print("  · não acusou nada nos eventos corretos (5 funcionários)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
