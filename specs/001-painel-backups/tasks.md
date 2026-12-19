# Tasks: Painel de Backups

## Phase 1: Setup

- [x] T001 Criar projeto Django (`config/`) e app `backups`
- [x] T002 Configurar PostgreSQL via variáveis de ambiente e Docker Compose
- [x] T003 Configurar pytest-django

## Phase 2: Foundational

- [x] T004 Criar modelos `DatabaseInstance` e `BackupRun` com constraints
- [x] T005 Gerar migrations iniciais
- [x] T006 Proteger todas as views com login obrigatório

## Phase 3: User Story 1 — Registrar banco e execução (P1)

- [x] T007 [US1] Teste: cadastro recusa periodicidade ≤ 0
- [x] T008 [US1] Teste: duplicidade cliente+nome+ambiente é recusada
- [x] T009 [US1] Formulários e views de cadastro/edição de banco
- [x] T010 [US1] Formulário e view de registro de execução
- [x] T011 [US1] Template do painel listando os bancos

## Phase 4: User Story 2 — Backups atrasados (P2)

- [x] T012 [US2] Teste da regra de situação (cenários da spec)
- [x] T013 [US2] Implementar cálculo de situação
- [x] T014 [US2] Destaque visual e contadores por situação no painel

## Phase 5: User Story 3 — Filtros e histórico (P3)

- [x] T015 [US3] Filtro por cliente e situação, problemas primeiro
- [x] T016 [US3] Página de detalhe com histórico de execuções

## Phase 6: Permissões e polish

- [x] T017 Excluir banco só para administradores (FR-007)
- [x] T018 Corrigir execução só autor/admin, com registro de quem alterou (FR-008)
- [x] T019 Comando `seed_demo` com um banco de cada situação
- [x] T020 README com instruções de execução
- [x] T021 Rodar suíte completa e corrigir falhas
