# CRUD Relacional — PostgreSQL na AWS (Engenharia de Dados, Parte 1)

Programa em Python (CLI) que faz **Create, Read, Update e Delete** nas tabelas
`usuario`, `professor`, `leciona` e `turma` do esquema *universidade*,
em um PostgreSQL hospedado no AWS RDS.

Cada operação mostra o efeito no banco (linhas inseridas, antes/depois do update,
linha removida), e as colunas/chaves são lidas do `information_schema`.

## Como rodar
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env     # preencha com os dados do RDS
python main.py
```

## Banco
1. Crie a instância RDS PostgreSQL (veja o passo a passo combinado com o grupo).
2. Rode o script `universidade-dump-engdados.sql` no banco (DBeaver/pgAdmin/psql). Na primeira execução, apague (ou ignore o erro da) linha 1, `DROP SCHEMA universidade CASCADE;`, pois o schema ainda não existe. As tabelas ficam no schema `universidade` (configurável em `PGSCHEMA` no `.env`).
3. Garanta que o Security Group libera a porta 5432 para o seu IP.

## Detalhes do esquema tratados
- `usuario.email` e `usuario.telefone` são arrays: digite vários valores separados por vírgula.
- Campos ENUM (formação, jornada) mostram as opções válidas ao digitar.
- `turma.id_turma` usa `seq_turma`; como o dump insere ids fixos, o programa alinha a sequence antes de inserir (evita erro de chave duplicada).
- `leciona` tem chave composta (id_turma, mat_professor).

## Grupo
- Nome 1, Nome 2, Nome 3
