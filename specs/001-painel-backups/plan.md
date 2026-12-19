# Implementation Plan: Painel de Backups

**Spec**: [spec.md](spec.md) · **Modelo de dados**: [data-model.md](data-model.md)

## Stack

- Python 3.12 + Django 5.2 (LTS)
- PostgreSQL em produção/Docker; SQLite automático para estudo e testes
  (quando `POSTGRES_HOST` não está definido)
- Templates server-side + CSS próprio, sem framework JavaScript
- pytest + pytest-django
- Docker Compose (app + PostgreSQL) para rodar localmente

## Decisões

- **Um único app** (`backups`) e projeto em `config/`.
- **Autenticação nativa do Django**; contas criadas pelo Admin ou
  `createsuperuser`. Sem cadastro público (FR-001).
- **Situação calculada, nunca salva**: propriedade derivada das
  execuções, impossível ficar desatualizada (FR-005).
- **Constraints no banco**, além da validação nos formulários:
  unicidade cliente+nome+ambiente (case-insensitive), periodicidade
  positiva, tamanho não negativo.
- **Configuração por variáveis de ambiente**; nenhum segredo no código
  (constitution, princípio 3).
- **Permissões simples**: excluir banco = staff/superuser; corrigir
  execução = autor ou staff (FR-007, FR-008).

## Estrutura

```text
backupcheck/
├── .specify/memory/constitution.md
├── specs/001-painel-backups/{spec,plan,data-model,tasks}.md
├── config/            # settings, urls, wsgi/asgi
├── backups/           # models, forms, views, urls, admin, tests
├── templates/         # base, login, painel, detalhe, formulários
├── static/css/app.css
├── docker-compose.yml + Dockerfile
└── requirements.txt / requirements-dev.txt
```
