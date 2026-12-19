#!/usr/bin/env bash
# BackupCheck — exemplo: faz o backup com pg_dump e avisa o painel.
#
# Uso (no servidor do cliente, ex.: via cron):
#   export DATABASE_URL="postgresql://usuario:senha@localhost:5432/banco"
#   export BACKUPCHECK_URL="https://backupcheck.exemplo.com"
#   export BACKUPCHECK_TOKEN="bc_..."   # token gerado na tela do banco
#   ./backup_e_avisa.sh
#
# Conceitos deste script:
# - O código de saída do pg_dump ($?) diz se o backup deu certo.
# - O aviso é um POST JSON com o token no cabeçalho Authorization.
# - A Idempotency-Key (host + data) faz o reenvio ser seguro: se a rede
#   falhar e o script rodar de novo, o painel não duplica o registro.

set -u

BACKUP_DIR="${BACKUP_DIR:-/var/backups/postgresql}"
mkdir -p "$BACKUP_DIR"

ARQUIVO="$BACKUP_DIR/backup-$(date +%F-%H%M).dump"
EXECUTADO_EM="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

if pg_dump -Fc "$DATABASE_URL" > "$ARQUIVO"; then
  STATUS="success"
  TAMANHO_BYTES="$(stat -c%s "$ARQUIVO" 2>/dev/null || stat -f%z "$ARQUIVO")"
else
  STATUS="failure"
  TAMANHO_BYTES=0
  rm -f "$ARQUIVO"
fi

curl -sS -X POST "$BACKUPCHECK_URL/api/runs/" \
  -H "Authorization: Bearer $BACKUPCHECK_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $(hostname)-$(date +%F)" \
  -d "{\"status\": \"$STATUS\", \"executed_at\": \"$EXECUTADO_EM\", \"size_bytes\": $TAMANHO_BYTES, \"notes\": \"backup via script em $(hostname)\"}"

echo
[ "$STATUS" = "success" ]
