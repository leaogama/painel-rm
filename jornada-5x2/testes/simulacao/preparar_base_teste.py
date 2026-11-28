#!/usr/bin/env python3
"""Recria a base descartável de teste a partir do backup da RM_EXEMPLO2306.

Por que existe: a bateria de testes do app da Cátia (runner.py) precisa de uma
base onde possa GRAVAR sem risco. Essa base é apagada quando não está em uso,
para não acumular. Este script a recria em ~10 segundos.

Uso:
    python preparar_base_teste.py                 # usa o backup mais novo
    python preparar_base_teste.py --ver           # só mostra o que faria
    python preparar_base_teste.py --backup ARQ    # backup específico
    python preparar_base_teste.py --apagar        # apaga a base de teste

Nunca toca em RM_EXEMPLO2306 nem em qualquer base de cliente.
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys

SERVIDOR = "localhost"
ORIGEM = "RM_EXEMPLO2306"          # base protegida — só é LIDA (origem do backup)
DESTINO = "RM_TESTE_RESTORE"       # base descartável — o runner.py espera este nome
PASTA_BACKUP = r"D:\backup_rm"
PASTA_DADOS = r"D:\RM_BASES"
# Tabelas que o runner.py usa, para conferência pós-restauração
TABELAS = ["PFUNC", "PFFINANC", "PFPERFF", "PFHSTSAL", "PEVENTO"]


def sql(consulta: str, base: str | None = None, cabecalho: bool = False) -> str:
    args = ["sqlcmd", "-S", SERVIDOR, "-U", "sa", "-P", "sa", "-b", "-W", "-s", "|"]
    if base:
        args += ["-d", base]
    if not cabecalho:
        args += ["-h", "-1"]
    args += ["-Q", "SET NOCOUNT ON; " + consulta]
    r = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"sqlcmd falhou: {(r.stdout or '')[:400]} {(r.stderr or '')[:400]}")
    return "\n".join(l for l in (r.stdout or "").splitlines() if l.strip())


def backup_mais_novo() -> str:
    arquivos = glob.glob(os.path.join(PASTA_BACKUP, f"{ORIGEM}_*.bak"))
    if not arquivos:
        raise SystemExit(f"Nenhum backup de {ORIGEM} em {PASTA_BACKUP}.\n"
                         f"Faça um antes:  BACKUP DATABASE {ORIGEM} TO DISK='...'  WITH COPY_ONLY, CHECKSUM, COMPRESSION")
    return max(arquivos, key=os.path.getmtime)


def existe(base: str) -> bool:
    return sql(f"SELECT CASE WHEN DB_ID('{base}') IS NULL THEN 'nao' ELSE 'sim' END") == "sim"


def apagar(base: str) -> None:
    sql(f"ALTER DATABASE [{base}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{base}];")


def nomes_logicos(arquivo_bak: str) -> tuple[str, str]:
    saida = sql(f"RESTORE FILELISTONLY FROM DISK = '{arquivo_bak}'", cabecalho=True)
    linhas = [l for l in saida.splitlines() if l and not set(l) <= {"-", "|"}]
    if len(linhas) < 3:
        raise RuntimeError(f"FILELISTONLY inesperado: {saida[:300]}")
    cab = [c.strip() for c in linhas[0].split("|")]
    i_nome = cab.index("LogicalName")
    i_tipo = cab.index("Type")
    dados = log = None
    for linha in linhas[1:]:
        campos = [c.strip() for c in linha.split("|")]
        if len(campos) <= max(i_nome, i_tipo):
            continue
        if campos[i_tipo] == "D":
            dados = campos[i_nome]
        elif campos[i_tipo] == "L":
            log = campos[i_nome]
    if not dados:
        raise RuntimeError("não achei o arquivo de dados (Type=D) no backup")
    return dados, log or dados + "_log"


def contar(base: str) -> dict[str, int]:
    consulta = "\nUNION ALL ".join(f"SELECT '{t}', COUNT(*) FROM {t}" for t in TABELAS)
    saida = sql(consulta, base=base)
    out = {}
    for linha in saida.splitlines():
        nome, qtd = linha.split("|")
        out[nome.strip()] = int(qtd)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Recria a base descartável de teste do app 5x2.")
    p.add_argument("--backup", help="caminho do .bak (padrão: o mais novo da RM_EXEMPLO2306)")
    p.add_argument("--ver", action="store_true", help="só mostra o plano, não executa")
    p.add_argument("--apagar", action="store_true", help="apaga a base de teste e sai")
    a = p.parse_args()

    if a.apagar:
        if not existe(DESTINO):
            print(f"{DESTINO} não existe — nada a apagar.")
            return 0
        print(f"Apagando {DESTINO}...")
        apagar(DESTINO)
        print("OK." if not existe(DESTINO) else "FALHOU: ainda existe.")
        return 0

    bak = a.backup or backup_mais_novo()
    if not os.path.exists(bak):
        print(f"Backup não existe: {bak}", file=sys.stderr)
        return 1

    dados, log = nomes_logicos(bak)
    mdf = os.path.join(PASTA_DADOS, f"{DESTINO}.mdf")
    ldf = os.path.join(PASTA_DADOS, f"{DESTINO}.ldf")

    print(f"Backup     : {bak}  ({os.path.getsize(bak)/1048576:.0f} MB)")
    print(f"Arquivos   : {dados} / {log}  →  {mdf}")
    print(f"Destino    : {DESTINO}")

    if a.ver:
        print("\n[--ver] nada foi executado.")
        return 0

    if existe(DESTINO):
        print(f"{DESTINO} já existe — será substituída.")
        apagar(DESTINO)

    os.makedirs(PASTA_DADOS, exist_ok=True)
    print("\nRestaurando...")
    sql(f"""
RESTORE DATABASE [{DESTINO}]
FROM DISK = '{bak}'
WITH MOVE '{dados}' TO '{mdf}',
     MOVE '{log}'   TO '{ldf}',
     RECOVERY, REPLACE;""")

    print("Conferindo contagens...")
    nova = contar(DESTINO)
    ref = contar(ORIGEM)
    divergiu = False
    for t in TABELAS:
        status = "ok" if nova.get(t) == ref.get(t) else "DIVERGIU"
        divergiu |= status != "ok"
        print(f"  {t:<10} {ORIGEM}={ref.get(t):<8} {DESTINO}={nova.get(t):<8} {status}")

    if divergiu:
        print("\nATENÇÃO: contagens diferentes da origem. Não use esta base para teste.", file=sys.stderr)
        return 2

    print(f"\nPRONTA. Agora:  python runner.py")
    print(f"Para apagar depois:  python preparar_base_teste.py --apagar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
