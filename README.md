# 🛡️ BackupCheck

Painel em Django para uma equipe de suporte acompanhar os backups dos
bancos de dados dos clientes: quais estão **em dia**, **atrasados**,
**com falha** ou **sem registro** — com os problemas sempre primeiro.

Projeto construído com **Spec-Driven Development (SDD)** usando o fluxo
do [Spec Kit](https://github.com/github/spec-kit): a especificação, o
plano e as tarefas estão versionados em
[`specs/001-painel-backups/`](specs/001-painel-backups/) e os princípios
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

## Testes

```bash
pytest
```

Os testes cobrem a regra de situação (todos os cenários da spec),
validações, autenticação, filtros e permissões.

## Estrutura

```text
.specify/memory/constitution.md   princípios do projeto (SDD)
specs/001-painel-backups/         spec.md · plan.md · data-model.md · tasks.md
config/                           settings, urls
backups/                          models, forms, views, tests, seed_demo
templates/ · static/css/          interface server-side
```

## Próximos passos (fora do escopo da v1)

- Notificação por e-mail/WhatsApp quando um backup atrasar
- Registro automático de execuções via API (o script de backup avisa o painel)
- Relatório mensal por cliente
