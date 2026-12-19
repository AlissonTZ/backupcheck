# Feature Specification: Registro Automático via API

**Feature**: 002-registro-automatico-api
**Status**: Implementada
**Depende de**: 001-painel-backups

## Resumo

Hoje o técnico lança cada execução de backup na mão. Nesta feature, o
script que roda o `pg_dump` no servidor do cliente avisa o BackupCheck
ao terminar, e a execução entra no painel sozinha. É o passo que
transforma o painel de "registro manual" em monitoramento de verdade.

## Decisões do clarify

1. **Token por banco** (não global): um servidor comprometido não
   compromete os outros clientes, e revogar um não afeta os demais.
2. **O script informa a data/hora** da execução (`executed_at`); se não
   informar, vale a hora em que o aviso chegou. O servidor valida.
3. **Reenvio seguro**: o script pode repetir o aviso após falha de rede
   usando a mesma chave de idempotência, sem duplicar o registro.

## User Scenarios & Testing

### User Story 1 — Script avisa o painel ao terminar o backup (P1)

Como técnico, quero que o script de backup registre a execução
automaticamente, para o painel estar sempre atualizado sem lançamento
manual.

**Acceptance Scenarios:**

1. **Given** um banco cadastrado com token de API ativo, **When** o
   script envia um registro de sucesso válido, **Then** a execução
   aparece no histórico marcada como origem "automática" e a situação
   do banco é recalculada na hora.
2. **Given** um registro de falha enviado pela API, **When** abro o
   painel, **Then** o banco aparece como "falha", igual ao lançamento
   manual.

### User Story 2 — Token por banco, revogável (P1)

Como administrador, quero gerar e revogar o token de cada banco, para
um servidor comprometido não comprometer os outros clientes.

**Acceptance Scenarios:**

1. **Given** um banco sem token, **When** o admin gera um, **Then** o
   token aparece uma única vez na tela (depois só o hash fica salvo).
2. **Given** um token revogado, **When** o script tenta registrar,
   **Then** recebe erro de autenticação e nada é gravado.

### User Story 3 — Reenvio não duplica (P2)

Como técnico, quero que o script possa reenviar em caso de falha de
rede sem duplicar o registro.

**Acceptance Scenarios:**

1. **Given** um registro já aceito com uma chave de idempotência,
   **When** o mesmo envio se repete, **Then** a API responde sucesso
   sem criar uma segunda execução.
2. **Given** uma chave de idempotência já usada com dados diferentes,
   **When** o envio se repete alterado, **Then** a API recusa com
   conflito (409), para não mascarar erro do script.

## Requirements

- **FR-001**: A API MUST aceitar registro de execução (status, data/hora,
  tamanho opcional, observação opcional) autenticado por token do banco,
  em `POST /api/runs/` com `Authorization: Bearer <token>`.
- **FR-002**: Token MUST ser por banco, gerado/revogado só por admin,
  exibido uma única vez e armazenado apenas como hash SHA-256.
- **FR-003**: Registro via API MUST respeitar as mesmas validações do
  lançamento manual (data não futura, tamanho não negativo, status válido).
- **FR-004**: Cada execução MUST guardar a origem: manual ou automática.
- **FR-005**: Reenvio com a mesma chave de idempotência MUST NOT duplicar;
  mesma chave com payload diferente MUST retornar 409.
- **FR-006**: Token inválido/revogado MUST retornar 401 com mensagem
  genérica, sem vazar se o banco existe.
- **FR-007**: Deve existir um script de exemplo (`examples/backup_e_avisa.sh`)
  mostrando `pg_dump` + aviso ao painel, pronto para adaptar.
- **FR-008**: O tamanho pode vir em `size_mb` ou `size_bytes` (o script
  conhece bytes; o painel exibe MB).

## Success Criteria

- **SC-001**: Um backup agendado aparece no painel sem nenhum
  lançamento manual.
- **SC-002**: 100% dos registros com token inválido são recusados.
- **SC-003**: Reenvios duplicados geram zero execuções repetidas.

## Fora do escopo (v2)

Notificações de atraso (e-mail/WhatsApp), executar o backup pelo
painel, relatório mensal por cliente, cadastro público.
