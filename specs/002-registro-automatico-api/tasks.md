# Tasks: Registro Automático via API

## Phase 1: Modelo de dados

- [x] T001 Campos de token no `DatabaseInstance` (hash, criado em, último uso)
- [x] T002 `origin`, `idempotency_key` e fingerprint no `BackupRun`
- [x] T003 `registered_by` opcional (execução automática não tem usuário)
- [x] T004 Migration 0002

## Phase 2: User Story 2 — Token por banco (P1)

- [x] T005 [US2] Gerar token: aleatório, exibido uma vez, salvo só o hash
- [x] T006 [US2] Revogar token; gerar de novo substitui o anterior
- [x] T007 [US2] Só admin gera/revoga; cartão do token na tela do banco

## Phase 3: User Story 1 — Registro via API (P1)

- [x] T008 [US1] `POST /api/runs/` com autenticação Bearer
- [x] T009 [US1] Validações iguais às do manual; erros em JSON
- [x] T010 [US1] Origem "automática" no histórico

## Phase 4: User Story 3 — Idempotência (P2)

- [x] T011 [US3] Reenvio com mesma chave não duplica (200, sem criar)
- [x] T012 [US3] Mesma chave com payload diferente retorna 409

## Phase 5: Exemplo e polish

- [x] T013 `examples/backup_e_avisa.sh` (pg_dump + curl)
- [x] T014 Testes da API e suíte completa verde
- [x] T015 README atualizado com a seção da API
