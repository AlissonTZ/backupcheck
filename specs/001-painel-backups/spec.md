# Feature Specification: Painel de Backups

**Feature**: 001-painel-backups
**Status**: Implementada

## Resumo

Painel para uma equipe de suporte acompanhar os backups dos bancos de
dados dos clientes: quais estão em dia, atrasados, com falha ou sem
registro. Usuários são técnicos autenticados; não há cadastro público —
contas são criadas por um administrador.

## User Scenarios & Testing

### User Story 1 — Registrar banco e execução de backup (P1)

Como técnico de suporte, quero cadastrar um banco e registrar suas
execuções de backup para ter um histórico confiável.

**Acceptance Scenarios:**

1. **Given** um técnico autenticado, **When** cadastra um banco com
   cliente, nome, ambiente e periodicidade, **Then** o banco aparece
   no painel com situação "sem registro".
2. **Given** um banco cadastrado, **When** o técnico registra uma
   execução com status "sucesso", **Then** ela aparece no histórico
   com data, hora e autor do registro.

### User Story 2 — Identificar backups atrasados (P2)

Como técnico, quero ver de imediato quais bancos estão atrasados para
agir antes que o cliente perceba.

**Acceptance Scenarios:**

1. **Given** um banco com periodicidade de 24h e último sucesso há 30h,
   **When** abro o painel, **Then** ele é destacado como "atrasado".
2. **Given** um banco cuja última execução foi falha, **When** abro o
   painel, **Then** ele é destacado como "falha", mesmo que exista um
   sucesso anterior dentro do prazo.

### User Story 3 — Filtrar e consultar histórico (P3)

Como técnico, quero filtrar por cliente e situação e abrir o histórico
de um banco para investigar um problema específico.

**Acceptance Scenarios:**

1. **Given** vários bancos cadastrados, **When** filtro por situação
   "atrasado", **Then** só os atrasados são listados.
2. **Given** um banco com execuções, **When** abro seu detalhe,
   **Then** vejo o histórico completo, do mais recente ao mais antigo.

## Requirements

- **FR-001**: O sistema MUST exigir autenticação para qualquer acesso.
- **FR-002**: O sistema MUST permitir cadastrar banco com cliente, nome,
  ambiente (produção/homologação) e periodicidade em horas maior que zero.
- **FR-003**: O sistema MUST impedir dois bancos com mesmo cliente, nome
  e ambiente (sem diferenciar maiúsculas/minúsculas).
- **FR-004**: O sistema MUST registrar execuções com data/hora, status
  (sucesso/falha), tamanho opcional e observação opcional.
- **FR-005**: A situação do banco MUST ser derivada das execuções, nesta
  ordem de prioridade: sem registro → falha → atrasado → em dia.
  O atraso conta a partir do último **sucesso** (clarify).
- **FR-006**: O sistema MUST permitir filtrar por cliente e situação,
  mostrando os problemas primeiro.
- **FR-007**: Excluir banco MUST ser restrito a administradores (clarify).
- **FR-008**: Corrigir uma execução MUST ser restrito ao autor do
  registro ou a administradores, registrando quem alterou (clarify).

## Success Criteria

- **SC-001**: Um técnico cadastra um banco e registra o primeiro backup
  em menos de 2 minutos, sem treinamento.
- **SC-002**: 100% dos bancos atrasados aparecem destacados no painel
  sem nenhuma ação manual de atualização.
- **SC-003**: Nenhum usuário não autenticado acessa qualquer página
  do painel.

## Edge Cases

- Periodicidade zero ou negativa: recusada com mensagem clara.
- Execução com data futura: recusada.
- Tamanho de arquivo negativo: recusado.
- Ambiente sempre visível junto ao banco, para não confundir
  homologação atrasada com produção.

## Fora do escopo (v1)

Executar o backup de verdade, e-mails/notificações, integração com
nuvem, cadastro público de usuários, relatórios em PDF.
