#!/usr/bin/env python3
"""Previsão do cenário 2027/01 — roda o MOTOR DO APP sem tocar no banco.

Objetivo: antes de gravar nada na base, saber exatamente o que o app da Cátia
vai responder para cada funcionário do cenário. Se a previsão e a execução
divergirem depois, ou o cenário está errado ou o app mudou.

Uso:  python prever_cenario.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from decimal import Decimal as D, ROUND_HALF_UP

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(AQUI, "..", "..", "index.html"))
ENGINE = os.path.join(AQUI, "engine.js")

DIV_OK = D("210")     # divisor correto a partir de 16/12/2026
DIV_ANT = D("220")    # divisor antigo (6x1)


def r2(x) -> D:
    return D(x).quantize(D("0.01"), rounding=ROUND_HALF_UP)


# chapa, nome, salario, jornada_cadastro, evento, fator, horas no ponto,
# divisor que o RM usou, situacao (para relatório)
CENARIO = [
    ("00001", "ITAMAR MENDES DA SILVEIRA",  D("3192.80"), 220, "HE50",  D("1.5"), D("20"),  DIV_ANT, "cadastro 220: RM pagou com divisor antigo"),
    ("00002", "JOAO DA SILVA JORDAM",       D("1355.29"), 210, "HE50",  D("1.5"), D("10"),  DIV_OK,  "cadastro atualizado, valor correto"),
    ("00005", "ALESSANDRA LOPES DE ABREU",  D("1734.66"), 210, "HE100", D("2.0"), D("12"),  DIV_OK,  "cadastro atualizado, valor correto"),
    ("00006", "FERNANDO HENRIQUE V KURTEN", D("800.39"),  210, "ADN",   D("0.2"), D("80"),  DIV_OK,  "adicional noturno correto"),
    ("00007", "JOAQUIM FARIAS DAMASCENO",   D("497.00"),  210, "ATRASO", D("1.0"), D("1.5"), DIV_OK, "atraso (desconto) correto"),
    ("00008", "ZELIA APARECIDA DA SILVA",   D("6787.51"), 220, "HE100", D("2.0"), D("6"),   DIV_ANT, "cadastro 220: RM pagou com divisor antigo"),
    ("00048", "DENISE FRAGA",               D("1632.00"), 210, "HE50",  D("1.5"), D("8"),   DIV_OK,  "mes com FERIAS: HE correta"),
    ("00050", "GEMA MATTOLI DE MENEZES",    D("3000.00"), 180, "HE50",  D("1.5"), D("15"),  D("180"), "jornada PARCIAL 180h: RM correto com 180"),
    ("00052", "MAURO SANTAREM DUARTE",      D("3000.00"), 180, "HE100", D("2.0"), D("10"),  D("180"), "jornada PARCIAL 180h: RM correto com 180"),
]

EVENTOS = [
    {"tipo": "HE50",   "desc": "Hora extra 50%",  "fator": 1.5, "dsr": True,  "nat": "P", "codA": "0082", "codB": "0082"},
    {"tipo": "HE100",  "desc": "Hora extra 100%", "fator": 2.0, "dsr": True,  "nat": "P", "codA": "0083", "codB": "0083"},
    {"tipo": "ADN",    "desc": "Adicional noturno", "fator": 0.2, "dsr": True, "nat": "P", "codA": "0155", "codB": "0155"},
    {"tipo": "ATRASO", "desc": "Atraso",          "fator": 1.0, "dsr": False, "nat": "D", "codA": "0163", "codB": "0163"},
]

CFG = {
    "alvo": "ssms", "colig": 1, "periodo": 1,
    "comp": "2027-01", "dataMud": "2026-12-16",
    "divA": 220, "divB": 210, "tol": 0.02, "arred": "",
    "feriados": "25", "sabado": True, "metodo": "mes",
    "ptoIni": "2027-01-01", "ptoFim": "2027-01-31",
    "codDsr": "", "codBase": "",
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
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> int:
    linhas = []
    previsto = {}
    for ch, nome, sal, jcad, ev, fat, h, divrm, desc in CENARIO:
        fat = D(str(fat))
        rm = r2(h * (sal / divrm) * fat)      # o que o RM pagou
        esp = r2(h * (sal / DIV_OK) * fat)    # o que o app vai esperar (divB=210)
        previsto[ch] = "ok" if abs(rm - esp) <= D("0.02") else "bad"

        linhas.append({
            "chapa": ch, "nome": nome,
            "salario": f"{sal:.2f}".replace(".", ","),
            "jornA": str(jcad), "jornB": "210", "jornCad": str(jcad),
            "tipo": ev,
            "hA": "0", "hB": f"{h:.2f}".replace(".", ","),
            "hT": f"{h:.2f}".replace(".", ","),
            "rm": f"{rm:.2f}".replace(".", ","),
        })

    d = engine({"acao": "calcular", "cfg": CFG, "eventos": EVENTOS, "linhas": linhas})
    res = {r["chapa"]: r for r in d["resultado"] if not r["isDsr"]}

    print("CENÁRIO 2027/01 — previsão do veredito do app (sem tocar no banco)")
    print("=" * 108)
    print(f"{'CHAPA':6} {'EVENTO':7} {'h':>6} {'RM_PAGOU':>11} {'APP_ESPERA':>11} {'DIF':>10}  {'PREVI':>6} {'VEIO':>6} {'BATE':>5}  SITUAÇÃO")
    print("-" * 108)

    falhas = 0
    for ch, nome, sal, jcad, ev, fat, h, divrm, desc in CENARIO:
        r = res.get(ch)
        if not r:
            print(f"{ch:6} {ev:7}  -- NAO APARECEU NA SAIDA DO MOTOR --")
            falhas += 1
            continue
        veio = r["status"]
        previ = previsto[ch]
        bate = "sim" if veio == previ else "NAO"
        if veio != previ:
            falhas += 1
        print(f"{ch:6} {ev:7} {str(h):>6} {brl(D(str(r['rm']))):>11} {brl(D(str(r['esp']))):>11} "
              f"{brl(D(str(r['dif']))):>10}  {previ:>6} {veio:>6} {bate:>5}  {desc}")
        if r.get("diag"):
            print(f"{'':6}   ↳ diagnóstico: {r['diag'][:96]}")

    print()
    if falhas:
        print(f"ATENÇÃO: {falhas} caso(s) não bateram com a previsão. Rever antes de gravar.")
        return 1
    print("Todos os 9 casos confirmados: o app responde exatamente como previsto.")
    print()
    print("Leitura do cenário:")
    print("  • 00002, 00005, 00006, 00007, 00048 → OK (o app acerta o que está certo)")
    print("  • 00001, 00008 → divergente (RM pagou com divisor 220: erro real, o app pega)")
    print("  • 00050, 00052 → divergente (RM está CERTO com 180h; o app acusa errado)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
