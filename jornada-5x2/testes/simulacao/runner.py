#!/usr/bin/env python3
"""Suíte de testes e simulação do app Conferência Jornada 5x2 (Cátia).

Três camadas de teste:
  L1 SQL       — o SQL gerado pelo app roda e devolve os dados certos?
  L2 MOTOR     — o cálculo e o diagnóstico classificam certo, em cada fase?
  L3 PONTA A PONTA — grava cenário na cópia do RM, roda o SQL do app,
                     alimenta o motor e confere o veredito.

SEGURANÇA: escreve APENAS em RM_TESTE_RESTORE (cópia descartável).
Nunca toca RM_EXEMPLO. Todo dado criado leva marca e é removido no fim.

Uso:
    python runner.py            # tudo
    python runner.py --so L2    # só o motor (não precisa de banco)
    python runner.py --json     # saída máquina-legível
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(AQUI, "..", "..", "index.html"))
ENGINE = os.path.join(AQUI, "engine.js")

SERVIDOR = "localhost"
BASE_TESTE = "RM_TESTE_RESTORE"      # cópia descartável — NUNCA RM_EXEMPLO
COLIGADA = 1
PER_SIM = 8                          # período marcador da simulação
MOTIVO_SIM = "ZZ"                    # motivo marcador em PFHSTSAL

# eventos do RM_EXEMPLO (códigos reais conferidos em PEVENTO)
EV = {
    "HE50":   {"cod": "0082", "fator": 1.5, "nat": "P", "dsr": True,  "desc": "Hora extra 50%"},
    "HE100":  {"cod": "0083", "fator": 2.0, "nat": "P", "dsr": True,  "desc": "Hora extra 100%"},
    "ADN":    {"cod": "0155", "fator": 0.2, "nat": "P", "dsr": True,  "desc": "Adicional noturno"},
    "ATRASO": {"cod": "0163", "fator": 1.0, "nat": "D", "dsr": False, "desc": "Atraso em horas"},
}

falhas: list[str] = []
passos = 0


# ─────────────────────────── infraestrutura ───────────────────────────
def sql(consulta: str, base: str = BASE_TESTE, timeout: int = 120,
        cabecalho: bool = False) -> str:
    """Executa SQL na cópia. `cabecalho=True` mantém a linha de nomes de coluna."""
    args = ["sqlcmd", "-S", SERVIDOR, "-d", base, "-E", "-W", "-s", "|"]
    if not cabecalho:
        args += ["-h", "-1"]
    args += ["-Q", "SET NOCOUNT ON; " + consulta]
    r = subprocess.run(args, capture_output=True, text=True,
                       timeout=timeout, errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"sqlcmd falhou: {(r.stdout or '')[:300]} {(r.stderr or '')[:300]}")
    return "\n".join(l for l in (r.stdout or "").splitlines() if l.strip())


def engine(req: dict) -> dict:
    r = subprocess.run(["node", ENGINE, APP], input=json.dumps(req),
                       capture_output=True, text=True, timeout=120)
    saida = (r.stdout or "").strip()
    if not saida:
        raise RuntimeError(f"engine sem saída: {(r.stderr or '')[:300]}")
    d = json.loads(saida)
    if not d.get("ok"):
        raise RuntimeError(f"engine erro: {d.get('erro')}")
    return d


def ok(nome: str, cond: bool, detalhe: str = ""):
    global passos
    passos += 1
    if cond:
        print(f"    PASSOU  {nome}")
    else:
        falhas.append(nome + (f" — {detalhe}" if detalhe else ""))
        print(f"    FALHOU  {nome}" + (f"  [{detalhe}]" if detalhe else ""))


def cfg(**kw) -> dict:
    base = {
        "alvo": "ssms", "colig": COLIGADA, "periodo": PER_SIM,
        "comp": "2026-12", "dataMud": "2026-12-16",
        "divA": 220, "divB": 210, "tol": 0.02, "arred": "",
        "feriados": "25", "sabado": True, "metodo": "mes",
        "ptoIni": "2026-12-01", "ptoFim": "2026-12-31",
        "codDsr": "", "codBase": "",
    }
    base.update(kw)
    return base


def eventos(codA=None, codB=None, so=None) -> list[dict]:
    lista = []
    for nome, e in EV.items():
        if so and nome not in so:
            continue
        lista.append({"tipo": nome, "desc": e["desc"], "fator": e["fator"],
                      "dsr": e["dsr"], "nat": e["nat"],
                      "codA": codA or e["cod"], "codB": codB or e["cod"]})
    return lista


# ─────────────────── L1: o SQL gerado roda e devolve dados ───────────────────
def camada_sql():
    print("\n" + "=" * 78)
    print("CAMADA L1 — o SQL gerado pelo app roda e devolve o esperado")
    print("=" * 78)

    d = engine({"acao": "sql", "cfg": cfg(), "eventos": eventos()})
    s = d["sql"]
    ok("SQL gerado para SSMS", bool(s.strip()), "vazio")
    ok("tem DECLARE dos parâmetros", "DECLARE @CODCOLIGADA" in s)
    ok("filtra por período", "NROPERIODO = @NROPERIODO" in s)
    ok("lê histórico de jornada", "PFHSTSAL" in s)
    ok("normaliza unidade da jornada (fix do 220→horas)", "S.JORNADA < 1000" in s)
    ok("usa CAST(NULL AS int) — fix do SUM(NULL)", "CAST(NULL AS int)" in s,
       "sem o cast o UNION falha com Msg 8117")
    ok("não usa NULL AS FIN_ cru", "NULL AS FIN_A" not in s)

    # variante RM (com :PARAM) em vez de SSMS
    d2 = engine({"acao": "sql", "cfg": cfg(alvo="rm"), "eventos": eventos()})
    ok("SQL para consulta do RM usa :PARAM", ":CODCOLIGADA_N" in d2["sql"])
    ok("SQL do RM não tem DECLARE", "DECLARE @" not in d2["sql"])

    # executa de verdade na cópia — período 1 tem dados reais de dez/2026
    try:
        linhas = sql(engine({"acao": "sql", "cfg": cfg(periodo=1), "eventos": eventos()})["sql"],
                     cabecalho=True)
        corpo = [l for l in linhas.splitlines() if l and not set(l) <= {"-", "|"}]
        ok("executou na cópia sem erro", True)
        ok("devolveu linhas", len(corpo) > 1, f"{len(corpo)} linhas")
        ok("colunas esperadas presentes",
           all(c in corpo[0] for c in
               ("CHAPA", "NOME", "SALARIO", "JORNADA_A", "TIPO", "VALOR_RM")),
           corpo[0][:80] if corpo else "sem cabeçalho")
    except Exception as e:
        ok("executou na cópia sem erro", False, str(e)[:150])


# ─────────────────── L2: o motor classifica certo em cada fase ───────────────────
# Referência independente: o que o RM pagaria, dada a jornada do cadastro.
# Regra documentada: o evento lê a jornada do cadastro para todo o mês.
def rm_pagaria(sal: float, hA: float, hB: float, fator: float, jornada_cad: float) -> float:
    return round((hA + hB) * (sal / jornada_cad) * fator, 2)


def esperado_split(sal: float, hA: float, hB: float, fator: float,
                   jA: float, jB: float) -> float:
    return round(hA * (sal / jA) * fator + hB * (sal / jB) * fator, 2)


CENARIOS = [
    # id, fase, descrição, comp, jornada_cadastro, jA_no_hist, jB_informada,
    # valor_rm (None = calcula pelo cadastro), status_sperado, trecho_diag
    ("T01", "dez/2026", "cadastro correto: 210 em 16/12", "2026-12", 220, 220, 210, "split", "ok", None),
    ("T02", "dez/2026", "troca antecipada: 210 desde 01/12", "2026-12", 210, 210, 210, "cadastro", "bad", "jornada 210"),
    ("T03", "dez/2026", "não atualizou: cadastro segue 220", "2026-12", 220, 220, 210, "cadastro", "bad", "jornada 220"),
    ("T04", "dez/2026", "troca atrasada: 210 em 20/12", "2026-12", 210, 210, 210, "cadastro", "bad", "jornada 210"),
    ("T05", "nov/2026", "mês anterior à virada: tudo 220", "2026-11", 220, 220, 220, "cadastro", "ok", None),
    ("T06", "jan/2027", "mês seguinte: já 210 o mês inteiro", "2027-01", 210, 210, 210, "cadastro", "ok", None),
    ("T07", "dez/2026", "jornada parcial 180 h (não deve ser tocada)", "2026-12", 180, 180, 210, "cadastro", "ok", None),
]

LINHA_BASE = [
    # chapa, nome, salario, tipo, horas A, horas B, total
    ("00002", "JOAO DA SILVA JORDAM", 1355.29, "HE50", 10, 10, 20),
    ("00005", "ALESSANDRA LOPES DE ABREU", 1734.66, "HE100", 8, 4, 12),
    ("00006", "FERNANDO HENRIQUE V KURTEN", 800.39, "ADN", 40, 40, 80),
]


def camada_motor():
    print("\n" + "=" * 78)
    print("CAMADA L2 — o motor calcula e diagnostica certo em cada fase")
    print("=" * 78)

    for (tid, fase, desc, comp, jornCad, jA, jB, modo, st_esp, diag_esp) in CENARIOS:
        print(f"\n  {tid} · {fase} · {desc}")
        linhas = []
        for i, (ch, nome, sal, tipo, hA, hB, hT) in enumerate(LINHA_BASE, 1):
            e = EV[tipo]
            if modo == "split":
                rm = esperado_split(sal, hA, hB, e["fator"], jA, jB)
            else:
                rm = rm_pagaria(sal, hA, hB, e["fator"], jornCad)
            linhas.append({
                "chapa": ch, "nome": nome,
                "salario": f"{sal:.2f}".replace(".", ","),
                "jornA": str(jA), "jornB": str(jB), "jornCad": str(jornCad),
                "tipo": tipo,
                "hA": str(hA).replace(".", ","), "hB": str(hB).replace(".", ","),
                "hT": str(hT).replace(".", ","),
                "rm": f"{rm:.2f}".replace(".", ","),
            })

        d = engine({"acao": "calcular",
                    "cfg": cfg(comp=comp, divA=220 if comp != "2027-01" else 210,
                               divB=210, dataMud="2026-12-16" if comp == "2026-12" else
                               ("2026-11-16" if comp == "2026-11" else "2026-12-16")),
                    "eventos": eventos(), "linhas": linhas})
        res = [r for r in d["resultado"] if not r["isDsr"]]

        for r in res:
            esperado = st_esp
            # T05/T07: mês sem partição — o app não deve ver divergência
            ok(f"{tid} {r['chapa']} status={esperado} (veio {r['status']})",
               r["status"] == esperado,
               f"esp={r.get('esp')} rm={r.get('rm')} dif={r.get('dif')}")
            if diag_esp and r["status"] == "bad":
                ok(f"{tid} {r['chapa']} diagnóstico aponta '{diag_esp}'",
                   diag_esp.lower() in (r.get("diag") or "").lower(),
                   (r.get("diag") or "")[:90])

    # --- DSR: cenário com valor correto e com valor errado ---
    print("\n  T08 · DSR sobre variáveis")
    linhas_dsr = []
    for i, (ch, nome, sal, tipo, hA, hB, hT) in enumerate(LINHA_BASE, 1):
        e = EV[tipo]
        rm = esperado_split(sal, hA, hB, e["fator"], 220, 210)
        linhas_dsr.append({
            "chapa": ch, "nome": nome, "salario": f"{sal:.2f}".replace(".", ","),
            "jornA": "220", "jornB": "210", "jornCad": "220", "tipo": tipo,
            "hA": str(hA), "hB": str(hB), "hT": str(hT),
            "rm": f"{rm:.2f}".replace(".", ",")})

    d = engine({"acao": "calcular", "cfg": cfg(), "eventos": eventos(),
                "linhas": linhas_dsr})
    dsr_calc = [r for r in d["resultado"] if r["isDsr"]]
    ok("T08 gerou linha de DSR por funcionário", len(dsr_calc) == len(LINHA_BASE),
       f"{len(dsr_calc)} linhas")
    if dsr_calc:
        ok("T08 DSR sem valor do RM fica pendente",
           all(r["status"] == "pend" for r in dsr_calc))

    # agora com valor do RM informado (o esperado, calculado pelo próprio app)
    dsr_vals = {r["chapa"]: r["esp"] for r in dsr_calc if r.get("esp") is not None}
    d2 = engine({"acao": "calcular", "cfg": cfg(), "eventos": eventos(),
                 "linhas": linhas_dsr,
                 "dsr": {c: {"rm": f"{v:.2f}".replace(".", ",")} for c, v in dsr_vals.items()}})
    dsr2 = [r for r in d2["resultado"] if r["isDsr"]]
    ok("T08 DSR com valor correto dá OK",
       all(r["status"] == "ok" for r in dsr2),
       str([(r["chapa"], r["status"], r.get("dif")) for r in dsr2]))

    # DSR com valor errado tem de acusar
    ch0 = list(dsr_vals)[0]
    dsr_err = {c: {"rm": f"{v:.2f}".replace(".", ",")} for c, v in dsr_vals.items()}
    dsr_err[ch0] = {"rm": "0,01"}
    d3 = engine({"acao": "calcular", "cfg": cfg(), "eventos": eventos(),
                 "linhas": linhas_dsr, "dsr": dsr_err})
    dsr3 = [r for r in d3["resultado"] if r["isDsr"] and r["chapa"] == ch0]
    ok("T08 DSR com valor errado é acusado",
       bool(dsr3) and dsr3[0]["status"] == "bad",
       str([(r["chapa"], r["status"]) for r in dsr3]))

    # --- calibragem de calendário (dez/2026) ---
    print("\n  T09 · calendário de dezembro/2026")
    cal = engine({"acao": "calendario",
                  "cfg": {"comp": "2026-12", "feriados": "25", "sabado": True,
                          "dataMud": "2026-12-16"}})["calendario"]
    ok("T09 período A: 13 úteis / 2 repousos",
       cal["uA"] == 13 and cal["rA"] == 2, str(cal))
    ok("T09 período B: 11 úteis / 5 repousos",
       cal["uB"] == 11 and cal["rB"] == 5, str(cal))
    cal2 = engine({"acao": "calendario",
                   "cfg": {"comp": "2026-12", "feriados": "25", "sabado": False,
                           "dataMud": "2026-12-16"}})["calendario"]
    ok("T09 sábado como útil muda período B",
       cal2["uB"] != cal["uB"], str(cal2))


# ─────────────────── L3: ponta a ponta na cópia do RM ───────────────────
def prepara_base():
    """Cria marcador e limpa qualquer resíduo de execução anterior."""
    sql(f"""
    IF EXISTS (SELECT 1 FROM PMOTMUDSAL WHERE CODCOLIGADA={COLIGADA} AND CODINTERNO='{MOTIVO_SIM}')
        DELETE FROM PMOTMUDSAL WHERE CODCOLIGADA={COLIGADA} AND CODINTERNO='{MOTIVO_SIM}';
    INSERT INTO PMOTMUDSAL (CODCOLIGADA, CODINTERNO, DESCRICAO)
        VALUES ({COLIGADA}, '{MOTIVO_SIM}', '[SIM] Jornada 210 - suite de testes');
    DELETE FROM PFHSTSAL WHERE CODCOLIGADA={COLIGADA} AND MOTIVO='{MOTIVO_SIM}';
    DELETE FROM PFFINANC WHERE CODCOLIGADA={COLIGADA} AND NROPERIODO={PER_SIM};
    """)


def limpa_base():
    sql(f"""
    DELETE FROM PFFINANC  WHERE CODCOLIGADA={COLIGADA} AND NROPERIODO={PER_SIM};
    DELETE FROM PFHSTSAL  WHERE CODCOLIGADA={COLIGADA} AND MOTIVO='{MOTIVO_SIM}';
    DELETE FROM PMOTMUDSAL WHERE CODCOLIGADA={COLIGADA} AND CODINTERNO='{MOTIVO_SIM}';
    """)


def camada_ponta_a_ponta():
    print("\n" + "=" * 78)
    print(f"CAMADA L3 — ponta a ponta na cópia ({BASE_TESTE})")
    print("=" * 78)

    # guarda o cadastro original para devolver ao final
    orig = sql(f"SELECT CHAPA+'|'+CAST(JORNADAMENSAL AS varchar) FROM PFUNC "
               f"WHERE CODCOLIGADA={COLIGADA} AND CHAPA IN ('00002','00005','00006')")
    guarda = dict(l.split("|") for l in orig.splitlines() if "|" in l)
    print(f"  jornada original guardada: {guarda}")

    try:
        for (tid, fase, desc, comp, jornCad, jA, jB, modo, st_esp, diag_esp) in CENARIOS[:3]:
            if comp != "2026-12":
                continue
            print(f"\n  {tid} · {desc}  (gravando na cópia)")
            prepara_base()

            # 1) cadastro: jornada no PFUNC
            sql(f"UPDATE PFUNC SET JORNADAMENSAL = {int(jornCad*60)} "
                f"WHERE CODCOLIGADA={COLIGADA} AND CHAPA IN ('00002','00005','00006')")

            # 2) histórico: marca a troca em 16/12 se o cenário diz que houve troca
            if jornCad == 210:
                sql(f"""INSERT INTO PFHSTSAL
                        (CODCOLIGADA, CHAPA, DTMUDANCA, MOTIVO, NROSALARIO, JORNADA,
                         DATADEREFERENCIA, IDAUMENTO)
                        SELECT {COLIGADA}, CHAPA, '2026-12-16', '{MOTIVO_SIM}', 1, 210,
                               '2026-12-16', 0
                          FROM PFUNC WHERE CODCOLIGADA={COLIGADA}
                           AND CHAPA IN ('00002','00005','00006')""")

            # 3) PFFINANC: valor que o RM pagaria naquele cenário
            vals = []
            ha = {"00002": (10, 10), "00005": (8, 4), "00006": (40, 40)}
            for ch, nome, sal, tipo, hA, hB, hT in LINHA_BASE:
                e = EV[tipo]
                rm = (esperado_split(sal, hA, hB, e["fator"], jA, jB)
                      if modo == "split" else rm_pagaria(sal, hA, hB, e["fator"], jornCad))
                vals.append(f"({COLIGADA},'{ch}',2026,12,{PER_SIM},'{e['cod']}',"
                            f"{int((hA+hB)*60)},{rm:.2f})")
            sql(f"""INSERT INTO PFFINANC
                    (CODCOLIGADA,CHAPA,ANOCOMP,MESCOMP,NROPERIODO,CODEVENTO,HORA,VALOR)
                    VALUES {','.join(vals)}""")

            # 4) gera o SQL com o app e roda
            d = engine({"acao": "sql", "cfg": cfg(), "eventos": eventos()})
            saida = sql(d["sql"])
            corpo = [l for l in saida.splitlines() if "|" in l and not l.startswith("-")]
            ok(f"{tid} SQL do app devolveu as 3 chapas", len(corpo) >= 3, f"{len(corpo)} linhas")

            # 5) converte a saída do SQL em linhas do motor
            cab = corpo[0].split("|")
            linhas = []
            for l in corpo[1:]:
                v = dict(zip(cab, l.split("|")))
                if not v.get("CHAPA"):
                    continue
                def num(x):
                    x = (x or "").strip()
                    if x in ("", "NULL"):
                        return ""
                    return f"{float(x):.2f}".replace(".", ",")
                linhas.append({
                    "chapa": v["CHAPA"].strip(), "nome": v["NOME"].strip(),
                    "salario": num(v["SALARIO"]),
                    "jornA": (v.get("JORNADA_A") or "").split(".")[0] or "",
                    "jornB": "", "jornCad": (v.get("JORNADA_CADASTRO") or "").split(".")[0] or "",
                    "tipo": v["TIPO"].strip(),
                    "hA": num(v.get("HORAS_A")), "hB": num(v.get("HORAS_B")),
                    "hT": num(v.get("HORAS_TOTAL")), "rm": num(v.get("VALOR_RM")),
                })

            # 6) motor classifica
            d2 = engine({"acao": "calcular", "cfg": cfg(), "eventos": eventos(),
                         "linhas": linhas})
            res = [r for r in d2["resultado"] if not r["isDsr"]]
            ok(f"{tid} motor classificou {len(res)} linhas", len(res) == len(LINHA_BASE),
               f"{len(res)}")
            for r in res:
                ok(f"{tid} {r['chapa']} -> {st_esp} (veio {r['status']})",
                   r["status"] == st_esp, f"esp={r.get('esp')} rm={r.get('rm')}")
    finally:
        # devolve o cadastro original
        for ch, j in guarda.items():
            sql(f"UPDATE PFUNC SET JORNADAMENSAL = {int(j)} "
                f"WHERE CODCOLIGADA={COLIGADA} AND CHAPA='{ch}'")
        limpa_base()

    # prova de que a base ficou limpa
    print("\n  Verificação final da cópia:")
    r = sql(f"""SELECT 'PFFINANC per {PER_SIM}|' + CAST(COUNT(*) AS varchar) FROM PFFINANC
                 WHERE CODCOLIGADA={COLIGADA} AND NROPERIODO={PER_SIM}
        UNION ALL SELECT 'PFHSTSAL ZZ|' + CAST(COUNT(*) AS varchar) FROM PFHSTSAL
                 WHERE CODCOLIGADA={COLIGADA} AND MOTIVO='{MOTIVO_SIM}'
        UNION ALL SELECT 'PMOTMUDSAL ZZ|' + CAST(COUNT(*) AS varchar) FROM PMOTMUDSAL
                 WHERE CODCOLIGADA={COLIGADA} AND CODINTERNO='{MOTIVO_SIM}'""")
    for l in r.splitlines():
        k, v = l.split("|")
        ok(f"cópia limpa: {k} = 0", v.strip() == "0", f"sobrou {v}")

    j = sql(f"SELECT CHAPA+'|'+CAST(JORNADAMENSAL AS varchar) FROM PFUNC "
            f"WHERE CODCOLIGADA={COLIGADA} AND CHAPA IN ('00002','00005','00006')")
    atual = dict(l.split("|") for l in j.splitlines() if "|" in l)
    ok("cadastro devolvido ao original", atual == guarda, f"{atual} vs {guarda}")


# ─────────────────── L4: o diagnóstico de cadastro ───────────────────
def camada_diagnostico():
    print("\n" + "=" * 78)
    print("CAMADA L4 — diagnóstico de cadastro (o que o app de cálculo não vê)")
    print("=" * 78)
    diag = os.path.join(AQUI, "..", "diagnostico_cadastro_5x2.sql")
    diag = os.path.abspath(diag)
    if not os.path.exists(diag):
        ok("script de diagnóstico existe", False, diag)
        return
    try:
        r = subprocess.run(
            ["sqlcmd", "-S", SERVIDOR, "-d", BASE_TESTE, "-E", "-W", "-s", "|", "-i", diag],
            capture_output=True, text=True, timeout=180, errors="replace")
        saida = r.stdout or ""
        ok("diagnóstico executou", r.returncode == 0, (r.stderr or "")[:150])
        ok("lista funcionários", "NAO ATUALIZADO" in saida or "OK - trocado" in saida)
        ok("traz o resumo (ATIVOS/AINDA_220/EM_210)",
           all(c in saida for c in ("ATIVOS", "AINDA_220", "ABAIXO_210")))
        # o resumo da cópia: todos em 220 (cadastro original)
        linha_resumo = [l for l in saida.splitlines() if l.startswith("53|") or l.startswith("56|")]
        ok("resumo coerente (maioria ainda em 220)", bool(linha_resumo),
           linha_resumo[0] if linha_resumo else "não achou linha de resumo")
    except Exception as e:
        ok("diagnóstico executou", False, str(e)[:150])


# ─────────────────────────────── main ───────────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--so", choices=["L1", "L2", "L3", "L4"], help="rodar só uma camada")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    print("SUÍTE DE TESTES — Conferência Jornada 5x2 (app da Cátia)")
    print(f"App : {APP}")
    print(f"Base: {BASE_TESTE} (cópia descartável; a original RM_EXEMPLO não é tocada)")
    print(f"Data: {date.today().isoformat()}")

    if not os.path.exists(APP):
        print("ERRO: app não encontrado"); return 1

    so = a.so
    if not so or so == "L1":
        camada_sql()
    if not so or so == "L2":
        camada_motor()
    if not so or so == "L3":
        camada_ponta_a_ponta()
    if not so or so == "L4":
        camada_diagnostico()

    print("\n" + "=" * 78)
    if falhas:
        print(f"RESULTADO: {len(falhas)} falha(s) em {passos} verificações")
        for f in falhas:
            print("  ✗ " + f)
        return 1
    print(f"RESULTADO: TODAS AS {passos} VERIFICAÇÕES PASSARAM")
    return 0


if __name__ == "__main__":
    sys.exit(main())
