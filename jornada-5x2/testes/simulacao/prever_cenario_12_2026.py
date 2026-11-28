#!/usr/bin/env python3
"""Previsão — folha 12/2026 (caixa 01/2027), mês partido 220 -> 210.

Roda o MOTOR REAL do app (extraído do index.html) sem tocar no banco.
Simula exatamente as linhas que o SQL do app devolveria contra o cenário
de criar_cenario_12_2026.sql.

Uso:  python prever_cenario_12_2026.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from decimal import Decimal as D, ROUND_HALF_UP, getcontext

getcontext().prec = 28
AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(AQUI, "..", "..", "index.html"))
ENGINE = os.path.join(AQUI, "engine.js")

DIV_A, DIV_B = D("220"), D("210")   # A = 01-15/12 · B = 16-31/12


def r2(x) -> D:
    return D(x).quantize(D("0.01"), rounding=ROUND_HALF_UP)


# chapa, nome, salario, jornada_A(hist), jornada_cad, evento, fator,
# horas_A, horas_B, valor_RM, valor_DSR_RM, o que se espera
CENARIO = [
    ("00002", "JOAO DA SILVA JORDAM",       D("1355.29"), 220, 210, "HE50",  D("1.5"), D("10"), D("10"), D("189.21"), D("55.19"),  "correto: HE50 metade 220 metade 210"),
    ("00005", "ALESSANDRA LOPES DE ABREU",  D("1734.66"), 220, 210, "HE100", D("2.0"), D("8"),  D("4"),  D("192.24"), D("56.07"),  "correto: HE100 assimetrica"),
    ("00006", "FERNANDO HENRIQUE V KURTEN", D("800.39"),  220, 210, "ADN",   D("0.2"), D("40"), D("40"), D("59.60"),  D("17.38"),  "correto: adicional noturno"),
    ("00014", "PEDRO DE ALCANTARA",         D("2660.67"), 220, 210, "HE50",  D("1.5"), D("6"),  D("6"),  D("222.87"), D("52.01"),  "HE ok, DSR 20% abaixo"),
    ("00018", "TEREZA LIMA PEREIRA SOARES", D("1536.00"), 220, 210, "HE100", D("2.0"), D("3"),  D("9"),  D("173.55"), D("50.62"),  "correto: horas bem assimetricas"),
    ("00017", "ENIO DA COSTA ANTUNES",      D("1344.00"), 220, 210, "ADN",   D("0.2"), D("20"), D("10"), D("37.82"),  D("10.86"),  "ERRO no RM: divisores trocados"),
    ("00008", "ZELIA APARECIDA DA SILVA",   D("6787.51"), 220, 220, "HE100", D("2.0"), D("5"),  D("5"),  D("617.05"), D("184.26"), "ERRO no RM: cadastro 220"),
    ("00001", "ITAMAR MENDES DA SILVEIRA",  D("3192.80"), 210, 210, "HE50",  D("1.5"), D("12"), D("12"), D("547.34"), D("156.01"), "ERRO no RM: troca antecipada"),
]

EVENTOS = [
    {"tipo": "HE50",   "desc": "Hora extra 50%",   "fator": 1.5, "dsr": True,  "nat": "P", "codA": "0082", "codB": "0082"},
    {"tipo": "HE100",  "desc": "Hora extra 100%",  "fator": 2.0, "dsr": True,  "nat": "P", "codA": "0083", "codB": "0083"},
    {"tipo": "ADN",    "desc": "Adicional noturno", "fator": 0.2, "dsr": True, "nat": "P", "codA": "0155", "codB": "0155"},
    {"tipo": "ATRASO", "desc": "Atraso",           "fator": 1.0, "dsr": False, "nat": "D", "codA": "0163", "codB": "0163"},
]

CFG = {
    "alvo": "ssms", "colig": 1, "periodo": 1,
    "comp": "2026-12", "dataMud": "2026-12-16",
    "divA": 220, "divB": 210, "tol": 0.02, "arred": "",
    "feriados": "25", "sabado": True, "metodo": "mes",
    "ptoIni": "2026-12-01", "ptoFim": "2026-12-31",
    "codDsr": "0102", "codBase": "",
}


def engine(req: dict) -> dict:
    r = subprocess.run(["node", ENGINE, APP], input=json.dumps(req),
                       capture_output=True, text=True, timeout=120)
    if not r.stdout.strip():
        raise RuntimeError(f"engine sem saida: {r.stderr[:400]}")
    d = json.loads(r.stdout)
    if not d.get("ok"):
        raise RuntimeError(f"engine erro: {d.get('erro')}")
    return d


def brl(v) -> str:
    return f"{float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> int:
    linhas = []
    for ch, nome, sal, jA, jCad, ev, fat, hA, hB, rm, dsr_rm, _ in CENARIO:
        linhas.append({
            "chapa": ch, "nome": nome,
            "salario": f"{sal:.2f}".replace(".", ","),
            "jornA": str(jA), "jornB": "", "jornCad": str(jCad),
            "tipo": ev,
            "hA": f"{hA:.2f}".replace(".", ","),
            "hB": f"{hB:.2f}".replace(".", ","),
            "hT": f"{hA + hB:.2f}".replace(".", ","),
            "rm": f"{rm:.2f}".replace(".", ","),
        })

    d = engine({"acao": "calcular", "cfg": CFG, "eventos": EVENTOS, "linhas": linhas,
                "dsr": {ch: {"rm": f"{dsr_rm:.2f}".replace(".", ",")}
                        for ch, *_r, dsr_rm, _e in [(c[0],) + tuple(c[1:]) for c in CENARIO]}})
    nao_dsr = {r["chapa"]: r for r in d["resultado"] if not r["isDsr"]}
    dsr_calc = {r["chapa"]: r for r in d["resultado"] if r["isDsr"]}

    print("CENÁRIO 12/2026 (caixa 01/2027) — mês partido 220 → 210")
    print("=" * 100)
    print(f"{'CHAPA':6}{'EV':6}{'RM':>10}{'APP':>10}{'DIF':>9}{'STATUS':>8}   OBSERVAÇÃO")
    print("-" * 100)

    erros = 0
    for ch, nome, sal, jA, jCad, ev, fat, hA, hB, rm, dsr_rm, esperado in CENARIO:
        r = nao_dsr.get(ch)
        if not r:
            print(f"{ch:6}{ev:6}  -- não apareceu --")
            erros += 1
            continue
        print(f"{ch:6}{ev:6}{brl(r['rm']):>10}{brl(r['esp']):>10}{brl(r['dif']):>9}{r['status']:>8}   {esperado}")
        if r.get("diag"):
            print(f"{'':30}↳ {r['diag'][:88]}")

    print()
    print("─" * 100)
    print("DSR (evento 0102 · DESCANSO SEMANAL REMUNERADO)")
    print(f"{'CHAPA':6}{'RM':>10}{'APP':>10}{'DIF':>9}{'STATUS':>8}")
    print("-" * 45)
    for ch, nome, sal, jA, jCad, ev, fat, hA, hB, rm, dsr_rm, esperado in CENARIO:
        r = dsr_calc.get(ch)
        if not r:
            print(f"{ch:6}  -- sem linha de DSR --")
            erros += 1
            continue
        print(f"{ch:6}{brl(r['rm']):>10}{brl(r['esp']):>10}{brl(r['dif']):>9}{r['status']:>8}")

    # resumo
    ok_cnt = sum(1 for r in nao_dsr.values() if r["status"] == "ok")
    bad_cnt = sum(1 for r in nao_dsr.values() if r["status"] == "bad")
    pend_cnt = sum(1 for r in nao_dsr.values() if r["status"] == "pend")
    dsr_ok = sum(1 for r in dsr_calc.values() if r["status"] == "ok")
    dsr_bad = sum(1 for r in dsr_calc.values() if r["status"] == "bad")

    print()
    print("=" * 100)
    print(f"Eventos: {ok_cnt} OK · {bad_cnt} divergentes · {pend_cnt} pendentes")
    print(f"DSR    : {dsr_ok} OK · {dsr_bad} divergentes")
    print()
    print("LEITURA:")
    print("  • 00002, 00005, 00006, 00018 → OK nos eventos E no DSR (o app acerta)")
    print("  • 00017 → pega divisores trocados (erro real no RM)")
    print("  • 00008 → pega cadastro não atualizado (erro real no RM)")
    print("  • 00014 → HE certa, DSR errado: o app precisa acusar SÓ o DSR")
    print("  • 00001 → o teste decisivo: RM pagou tudo por 210 e o app tende a dizer OK")
    return 0 if erros == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
