#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Uso: $0 <arquivo.sql.gz> <banco_destino>" >&2
  echo "Exemplo: $0 backups/leadflow-20261204-120000.sql.gz leadflow_restore_test" >&2
  exit 1
fi

BACKUP_FILE="$1"
TARGET_DB="$2"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "ERRO: arquivo de backup não encontrado: ${BACKUP_FILE}" >&2
  exit 1
fi

if [[ ! "${TARGET_DB}" =~ ^[a-zA-Z0-9_]+$ ]]; then
  echo "ERRO: nome de banco inválido: ${TARGET_DB}" >&2
  exit 1
fi

POSTGRES_USER="$(grep -E '^POSTGRES_USER=' "${ROOT_DIR}/.env" | head -n1 | cut -d= -f2- | tr -d '"' | tr -d "'")"
POSTGRES_DB="$(grep -E '^POSTGRES_DB=' "${ROOT_DIR}/.env" | head -n1 | cut -d= -f2- | tr -d '"' | tr -d "'")"

if [[ "${TARGET_DB}" == "${POSTGRES_DB}" && "${CONFIRM_OVERWRITE_PROD:-}" != "YES" ]]; then
  echo "RECUSADO: destino '${TARGET_DB}' é o banco principal. Para confirmar sobrescrita, defina CONFIRM_OVERWRITE_PROD=YES." >&2
  exit 1
fi

DOCKER_CMD="docker"
if ! docker info >/dev/null 2>&1; then
  DOCKER_CMD="sudo docker"
fi

echo "Criando banco '${TARGET_DB}' (se não existir) e restaurando ${BACKUP_FILE}..."
${DOCKER_CMD} compose exec -T db psql -U "${POSTGRES_USER}" -d postgres -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS ${TARGET_DB};" \
  -c "CREATE DATABASE ${TARGET_DB};"

gunzip -c "${BACKUP_FILE}" | ${DOCKER_CMD} compose exec -T db psql -U "${POSTGRES_USER}" -d "${TARGET_DB}" -v ON_ERROR_STOP=1 >/dev/null

echo "Contagem restaurada em '${TARGET_DB}':"
${DOCKER_CMD} compose exec -T db psql -U "${POSTGRES_USER}" -d "${TARGET_DB}" -c \
  "SELECT 'leads' AS tabela, COUNT(*) FROM leads
   UNION ALL SELECT 'conversations', COUNT(*) FROM conversations
   UNION ALL SELECT 'messages', COUNT(*) FROM messages
   UNION ALL SELECT 'lead_analyses', COUNT(*) FROM lead_analyses
   UNION ALL SELECT 'analysis_jobs', COUNT(*) FROM analysis_jobs
   UNION ALL SELECT 'reply_jobs', COUNT(*) FROM reply_jobs;"

echo "OK: restauração concluída em '${TARGET_DB}'."
