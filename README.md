# 🛡️ BackupCheck

Painel em Django para uma equipe de suporte acompanhar os backups dos
bancos de dados dos clientes: quais estão **em dia**, **atrasados**,
**com falha** ou **sem registro** — com os problemas sempre primeiro.

Projeto construído com **Spec-Driven Development (SDD)** usando o fluxo
do [Spec Kit](https://github.com/github/spec-kit): a especificação, o
plano e as tarefas de cada feature estão versionados em
[`specs/`](specs/) e os princípios
do projeto em [`.specify/memory/constitution.md`](.specify/memory/constitution.md).

## Funcionalidades

- Cadastro de bancos por cliente, ambiente (produção/homologação) e
  periodicidade esperada do backup
- Registro de execuções de backup (sucesso/falha, tamanho, observação)
- Situação calculada automaticamente: sem registro → falha → atrasado → em dia
- Painel com contadores, filtro por cliente e situação
- Histórico completo por banco
- Acesso só com login; excluir banco é só para administradores;
  corrigir execução é só para o autor ou administrador
- **Registro automático via API**: o script de backup avisa o painel ao
  terminar, autenticado por token por banco (só o hash fica salvo),
  com idempotência para reenvio seguro

## Rodando localmente (SQLite, para estudar)

Requer Python 3.12+.

```bash
git clone <url-do-repositorio> backupcheck
cd backupcheck
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --username <seu-usuario>   # dados de demonstração
python manage.py runserver
```

Abra http://127.0.0.1:8000/ e entre com o usuário criado.
O `seed_demo` cria um banco de cada situação para você ver o painel funcionando.

## Rodando com Docker + PostgreSQL

```bash
docker compose up --build
# em outro terminal:
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_demo --username <seu-usuario>
```

Abra http://127.0.0.1:8000/.

## Registro automático via API

1. Como administrador, abra o banco no painel e clique em **Gerar token**.
   O token aparece uma única vez — copie e configure no servidor do
   cliente como variável de ambiente `BACKUPCHECK_TOKEN`.
2. Adapte [`examples/backup_e_avisa.sh`](examples/backup_e_avisa.sh):
   ele roda o `pg_dump` e avisa o painel ao terminar.
3. O aviso é um `POST /api/runs/` com JSON:

```bash
curl -X POST "https://seu-backupcheck.exemplo.com/api/runs/" \
  -H "Authorization: Bearer $BACKUPCHECK_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $(hostname)-$(date +%F)" \
  -d '{"status": "success", "size_bytes": 883671040, "notes": "backup noturno"}'
```

Respostas: `201` criado · `200` reenvio idempotente (não duplicou) ·
`400` dados inválidos · `401` token inválido/revogado ·
`409` chave de idempotência reusada com dados diferentes.
A especificação completa está em
[`specs/002-registro-automatico-api/`](specs/002-registro-automatico-api/).

## Testes

```bash
pytest
```

Os testes cobrem a regra de situação (todos os cenários das specs),
validações, autenticação, filtros, permissões, token e idempotência.

## Estrutura

```text
.specify/memory/constitution.md   princípios do projeto (SDD)
specs/001-painel-backups/         feature 001: painel (spec, plan, tasks)
specs/002-registro-automatico-api/ feature 002: API (spec, plan, tasks)
config/                           settings, urls
backups/                          models, forms, views, api, tests, seed_demo
examples/backup_e_avisa.sh        pg_dump + aviso ao painel
templates/ · static/css/          interface server-side
```

## Próximos passos

- Notificação por e-mail/WhatsApp quando um backup atrasar
- Relatório mensal por cliente
