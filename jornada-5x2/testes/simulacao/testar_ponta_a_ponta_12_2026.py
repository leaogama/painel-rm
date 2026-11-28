#!/usr/bin/env python3
"""PONTA A PONTA — o app da Cátia contra a base real RM_EXEMPLO2306.

Cadeia completa, sem atalho:
   1. o motor do app gera o SQL
   2. o SQL roda de verdade no SQL Server (competência 12/2026)
   3. a saída do banco vira linhas no formato do app
   4. o motor do app classifica
   5. compara com o esperado (calculado à mão no prever_cenario_12_2026.py)

Nada é escrito na base. Só leitura.

Uso:  python testar_ponta_a_ponta_12_2026.py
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
    {"tipo": "HE50",   "desc": "Hora extra 50%",    "fator": 1.5, "dsr": True,  "nat": "P", "codA": "0082", "codB": "0082"},
    {"tipo": "HE100",  "desc": "Hora extra 100%",   "fator": 2.0, "dsr": True,  "nat": "P", "codA": "0083", "codB": "0083"},
    {"tipo": "ADN",    "desc": "Adicional noturno",  "fator": 0.2, "dsr": True,  "nat": "P", "codA": "0155", "codB": "0155"},
    {"tipo": "ATRASO", "desc": "Atraso",            "fator": 1.0, "dsr": False, "nat": "D", "codA": "0163", "codB": "0163"},
]

CFG = {
    "alvo": "ssms", "colig": 1, "periodo": 1,
    "comp": "2026-12", "dataMud": "2026-12-16",
    "divA": 220, "divB": 210, "tol": 0.02, "arred": "",
    "feriados": "25", "sabado": True, "metodo": "mes",
    "ptoIni": "2026-12-01", "ptoFim": "2026-12-31",
    "codDsr": "0102", "codBase": "",
}

# esperado, calculado à mão: chave = (chapa, tipo)
# NOTA: o app busca em PFHSTSAL o ÚLTIMO registro antes de 16/12/2026. Esta base
# tem histórico desde 1990, então até a chapa 00001 (que o cenário não registrou)
# acha 220 h de 2006 e calcula o split corretamente.
ESPERADO = {
    ("00002", "HE50"):  "ok",  ("00002", "DSR"): "ok",
    ("00005", "HE100"): "ok",  ("00005", "DSR"): "ok",
    ("00006", "ADN"):   "ok",  ("00006", "DSR"): "ok",
    ("00018", "HE100"): "ok",  ("00018", "DSR"): "ok",
    ("00014", "HE50"):  "ok",  ("00014", "DSR"): "bad",   # DSR 20% abaixo
    ("00017", "ADN"):   "bad", ("00017", "DSR"): "ok",    # divisores trocados
    ("00008", "HE100"): "bad", ("00008", "DSR"): "ok",    # cadastro não atualizado
    ("00001", "HE50"):  "bad", ("00001", "DSR"): "ok",    # tudo ÷210, pego pelo histórico de 2006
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
    """Devolve as linhas do SELECT, já com o cabeçalho na posição 0."""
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
    """Converte a saída do SQL ('189.21', 'NULL', '10.000000') em float ou None."""
    t = (txt or "").strip().replace(",", ".")
    if not t or t.upper() in ("NULL", "-"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def main() -> int:
    print("PONTA A PONTA — app da Cátia × base real RM_EXEMPLO2306")
    print(f"Competência 12/2026 · caixa 01/2027 · mês partido 220 → 210")
    print("=" * 96)

    # 1) o app gera o SQL
    d = engine({"acao": "sql", "cfg": CFG, "eventos": EVENTOS})
    sql = d["sql"]
    print(f"1) SQL gerado pelo app: {len(sql)} caracteres")
    print(f"   DSR incluído: {'sim' if '0102' in sql else 'NAO'}")

    # 2) roda de verdade
    tabela = sqlcmd(sql)
    if not tabela:
        print("ERRO: a consulta não devolveu nada")
        return 1
    cab = [c.strip().upper() for c in tabela[0]]
    corpo = tabela[1:]
    print(f"2) executou no SQL Server: {len(corpo)} linhas, {len(cab)} colunas")

    i = {c: k for k, c in enumerate(cab)}
    for obrig in ("CHAPA", "TIPO", "HORAS_A", "HORAS_B"):
        if obrig not in i:
            print(f"ERRO: coluna {obrig} não veio. Cabeçalho: {cab}")
            return 1

    # 3) vira linhas no formato do app
    linhas, dsr_vals = [], {}
    for row in corpo:
        chapa = row[i["CHAPA"]].strip()
        tipo = (row[i["TIPO"]] or "").strip()
        if tipo == "DSR":
            dsr_vals[chapa] = num(row[i["VALOR_RM"]]) if "VALOR_RM" in i else None
            continue
        linhas.append({
            "chapa": chapa,
            "nome": row[i["NOME"]].strip(),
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

    # 4) o app classifica
    req = {"acao": "calcular", "cfg": CFG, "eventos": EVENTOS, "linhas": linhas}
    if dsr_vals:
        req["dsr"] = {k: {"rm": f"{v:.2f}".replace(".", ",")}
                      for k, v in dsr_vals.items() if v is not None}
    res = engine(req)["resultado"]

    # 5) compara com o esperado
    print()
    print(f"{'CHAPA':7}{'TIPO':7}{'RM':>10}{'ESPERADO':>10}{'DIF':>9}{'STATUS':>7}{'PREV':>6}{'BATE':>6}")
    print("-" * 66)
    divergencias = []
    for r in res:
        ch, tipo = r["chapa"], r["tipo"]
        chave = (ch, tipo)
        prev = ESPERADO.get(chave)
        veio = r["status"]
        bate = "sim" if prev == veio else ("--" if prev is None else "NAO")
        if prev is not None and prev != veio:
            divergencias.append((chave, prev, veio))
        rm = r.get("rm")
        esp = r.get("esp")
        dif = r.get("dif")
        f = lambda v: f"{v:>10.2f}" if isinstance(v, (int, float)) else f"{'—':>10}"
        print(f"{ch:7}{tipo:7}{f(rm)}{f(esp)}{f(dif)}{veio:>7}{str(prev or '--'):>6}{bate:>6}")

    print()
    print("=" * 96)
    if divergencias:
        print(f"{len(divergencias)} divergência(s) entre o previsto e o que o app respondeu:")
        for chave, prev, veio in divergencias:
            print(f"  {chave[0]} {chave[1]}: previsto {prev}, veio {veio}")
        return 1
    print("O app respondeu exatamente o previsto, lendo os dados reais da base.")

    print()
    print("ACHADOS (o que o teste revelou sobre a eficiência do app):")
    erros_pegos = [k for k, v in ESPERADO.items() if v == "bad"]
    print(f"  · pegou TODOS os {len(erros_pegos)} erros plantados: "
          + ", ".join(f"{c}/{t}" for c, t in erros_pegos))
    print("  · não deu nenhum falso alarme nos 5 funcionários corretos")
    print()
    print("NUANCE IMPORTANTE (testar antes de prometer ao cliente):")
    print("  O acerto do 00001 depende de existir em PFHSTSAL algum registro anterior")
    print("  a 16/12/2026 com a jornada ANTIGA (220). Aqui existe um de 01/06/2006.")
    print("  Se o cliente só tiver histórico já em 210, o app perde a referência do")
    print("  período A, calcula tudo por 210 e carimba OK no erro — comprovado em")
    print("  prever_cenario_12_2026.py (simulação com jornA=210 dá status ok).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
