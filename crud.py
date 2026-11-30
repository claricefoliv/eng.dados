"""CRUD genérico: descobre colunas, tipos e chaves primárias direto do banco
(information_schema), então funciona com o esquema 'universidade' do dump."""
import os
import re

from psycopg2 import sql

SCHEMA = os.getenv("PGSCHEMA", "universidade")
TABELAS = ["usuario", "professor", "leciona", "turma"]


def _t(tabela):
    return sql.Identifier(SCHEMA, tabela)


def colunas(cur, tabela):
    """Lista de dicts: nome, tipo, array, nulo, default, opcoes (enum)."""
    cur.execute(
        """SELECT column_name, udt_name, data_type, is_nullable = 'YES', column_default
           FROM information_schema.columns
           WHERE table_schema = %s AND table_name = %s
           ORDER BY ordinal_position""",
        (SCHEMA, tabela),
    )
    cols = []
    for nome, udt, dtype, nulo, default in cur.fetchall():
        array = dtype == "ARRAY"
        opcoes = []
        if dtype == "USER-DEFINED":
            cur.execute(
                """SELECT e.enumlabel FROM pg_enum e
                   JOIN pg_type t ON t.oid = e.enumtypid
                   JOIN pg_namespace n ON n.oid = t.typnamespace
                   WHERE n.nspname = %s AND t.typname = %s ORDER BY e.enumsortorder""",
                (SCHEMA, udt),
            )
            opcoes = [r[0] for r in cur.fetchall()]
        cols.append({
            "nome": nome,
            "tipo": (udt.lstrip("_") + "[]") if array else udt,
            "array": array, "nulo": nulo, "default": default, "opcoes": opcoes,
        })
    return cols


def chave_primaria(cur, tabela):
    cur.execute(
        """SELECT a.attname
           FROM pg_index i
           JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
           WHERE i.indrelid = %s::regclass AND i.indisprimary
           ORDER BY array_position(i.indkey, a.attnum)""",
        (f'"{SCHEMA}"."{tabela}"',),
    )
    return [r[0] for r in cur.fetchall()]


def tabelas_existentes(cur):
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (SCHEMA,))
    return {r[0] for r in cur.fetchall()}


def converter(valor, col):
    """'' -> NULL; colunas array (email, telefone) aceitam 'a, b, c'."""
    if valor is None:
        return None
    valor = valor.strip()
    if valor == "":
        return None
    if col and col["array"]:
        return [p.strip() for p in valor.split(",") if p.strip()]
    return valor


def _sincronizar_sequencias(cur, tabela, cols, usados):
    """O dump insere ids explícitos (ex.: turma 1..N) sem avançar a sequence.
    Antes de usar o DEFAULT (nextval), alinha a sequence ao MAX da coluna."""
    for c in cols:
        if c["nome"] in usados or not c["default"]:
            continue
        m = re.search(r"nextval\('([^']+)'", c["default"])
        if m:
            cur.execute(
                sql.SQL("SELECT setval(%s, COALESCE((SELECT MAX({}) FROM {}), 0) + 1, false)").format(
                    sql.Identifier(c["nome"]), _t(tabela)),
                (m.group(1),),
            )


def inserir(cur, tabela, dados, cols):
    _sincronizar_sequencias(cur, tabela, cols, set(dados))
    por_nome = {c["nome"]: c for c in cols}
    nomes = list(dados)
    q = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
        _t(tabela),
        sql.SQL(", ").join(map(sql.Identifier, nomes)),
        sql.SQL(", ").join(sql.Placeholder() * len(nomes)),
    )
    cur.execute(q, [converter(dados[n], por_nome[n]) for n in nomes])
    return cur.fetchall()


def ler(cur, tabela, filtro=None):
    q = sql.SQL("SELECT * FROM {}").format(_t(tabela))
    params = []
    if filtro:
        q += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(
            sql.SQL("{} = %s").format(sql.Identifier(c)) for c in filtro)
        params = list(filtro.values())
    q += sql.SQL(" ORDER BY 1")
    cur.execute(q, params)
    return [d[0] for d in cur.description], cur.fetchall()


def atualizar(cur, tabela, novos, pk, cols):
    por_nome = {c["nome"]: c for c in cols}
    q = sql.SQL("UPDATE {} SET {} WHERE {} RETURNING *").format(
        _t(tabela),
        sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in novos),
        sql.SQL(" AND ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in pk),
    )
    cur.execute(q, [converter(v, por_nome[c]) for c, v in novos.items()] + list(pk.values()))
    return cur.fetchall()


def remover(cur, tabela, pk):
    q = sql.SQL("DELETE FROM {} WHERE {} RETURNING *").format(
        _t(tabela),
        sql.SQL(" AND ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in pk),
    )
    cur.execute(q, list(pk.values()))
    return cur.fetchall()
