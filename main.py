"""CRUD relacional em PostgreSQL (AWS RDS) — Trabalho Prático de Engenharia de Dados, Parte 1.
Tabelas: usuario, professor, leciona, turma."""
import sys

import psycopg2

import crud
from db import conectar


def mostrar(titulo, cabecalho, linhas):
    print(f"\n--- {titulo} ({len(linhas)} linha(s)) ---")
    if not linhas:
        print("(nenhuma linha)")
        return
    larg = [max(len(str(c)), *(len(str(l[i])) for l in linhas)) for i, c in enumerate(cabecalho)]
    fmt = " | ".join(f"{{:<{w}}}" for w in larg)
    print(fmt.format(*cabecalho))
    print("-+-".join("-" * w for w in larg))
    for l in linhas:
        print(fmt.format(*[str(v) if v is not None else "NULL" for v in l]))


def escolher_tabela(tabelas):
    print("\nTabelas:")
    for i, t in enumerate(tabelas, 1):
        print(f"  {i}) {t}")
    op = input("Escolha a tabela (número): ").strip()
    if op.isdigit() and 1 <= int(op) <= len(tabelas):
        return tabelas[int(op) - 1]
    print("Opção inválida.")
    return None


def pedir_pk(pk):
    return {c: input(f"  {c} (chave) : ").strip() for c in pk}


def dica(c):
    marca = "opcional" if (c["nulo"] or c["default"]) else "obrigatório"
    extra = ""
    if c["opcoes"]:
        extra = " opções: " + " / ".join(c["opcoes"])
    if c["array"]:
        extra = " separe vários valores por vírgula"
    return f"{c['nome']} [{c['tipo']}, {marca}{';' if extra else ''}{extra}]"


def executar(conn, tabela, acao):
    cur = conn.cursor()
    try:
        cols = crud.colunas(cur, tabela)
        pk = crud.chave_primaria(cur, tabela)
        nomes = [c["nome"] for c in cols]

        if acao == "C":
            print("Deixe vazio para NULL (ou para usar o valor padrão/serial).")
            dados = {}
            for c in cols:
                v = input(f"  {dica(c)}: ")
                if v.strip() != "" or not c["default"]:
                    dados[c["nome"]] = v
            mostrar("INSERIDO", nomes, crud.inserir(cur, tabela, dados, cols))

        elif acao == "R":
            print("1) Listar todos   2) Buscar por chave")
            if input("Opção: ").strip() == "2":
                cab, linhas = crud.ler(cur, tabela, pedir_pk(pk))
            else:
                cab, linhas = crud.ler(cur, tabela)
            mostrar(f"LEITURA de {tabela}", cab, linhas)

        elif acao == "U":
            chave = pedir_pk(pk)
            _, antes = crud.ler(cur, tabela, chave)
            mostrar("ANTES", nomes, antes)
            if not antes:
                return
            print("Novos valores (vazio = manter; digite NULL para anular):")
            novos = {}
            for c in cols:
                v = input(f"  {dica(c)}: ")
                if v.strip() != "":
                    novos[c["nome"]] = "" if v.strip().upper() == "NULL" else v
            if not novos:
                print("Nada a atualizar.")
                return
            mostrar("DEPOIS", nomes, crud.atualizar(cur, tabela, novos, chave, cols))

        elif acao == "D":
            chave = pedir_pk(pk)
            _, antes = crud.ler(cur, tabela, chave)
            mostrar("A REMOVER", nomes, antes)
            if antes and input("Confirmar exclusão? (s/n): ").lower() == "s":
                mostrar("REMOVIDO", nomes, crud.remover(cur, tabela, chave))
            else:
                print("Cancelado.")
                conn.rollback()
                return

        conn.commit()
        print("OK: alteração confirmada (commit).")
    except psycopg2.Error as e:
        conn.rollback()
        print(f"\n[ERRO do banco] {e.pgerror or e}")
    finally:
        cur.close()


def main():
    try:
        conn = conectar()
    except psycopg2.Error as e:
        sys.exit(f"Falha ao conectar no RDS: {e}")
    cur = conn.cursor()
    existentes = crud.tabelas_existentes(cur)
    tabelas = [t for t in crud.TABELAS if t in existentes]
    faltando = [t for t in crud.TABELAS if t not in existentes]
    cur.close()
    if faltando:
        print(f"Atenção: tabelas não encontradas no banco: {faltando}. "
              f"Existentes em '{crud.SCHEMA}': {sorted(existentes)}")
    if not tabelas:
        sys.exit("Nenhuma tabela do esquema encontrada. Rode o dump no banco primeiro.")

    print("Conectado ao PostgreSQL (RDS).")
    while True:
        print("\n=== CRUD ===\n C) Create   R) Read   U) Update   D) Delete   S) Sair")
        acao = input("Operação: ").strip().upper()
        if acao == "S":
            break
        if acao not in {"C", "R", "U", "D"}:
            print("Operação inválida.")
            continue
        tabela = escolher_tabela(tabelas)
        if tabela:
            executar(conn, tabela, acao)
    conn.close()


if __name__ == "__main__":
    main()
