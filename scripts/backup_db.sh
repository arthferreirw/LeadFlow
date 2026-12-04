#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${ROOT_DIR}/backups"
mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

if [[ ! -f "${ROOT_DIR}/.env" ]]; then
  echo "ERRO: arquivo .env não encontrado em ${ROOT_DIR}" >&2
  exit 1
fi

POSTGRES_USER="$(grep -E '^POSTGRES_USER=' "${ROOT_DIR}/.env" | head -n1 | cut -d= -f2- | tr -d '"' | tr -d "'")"
POSTGRES_DB="$(grep -E '^POSTGRES_DB=' "${ROOT_DIR}/.env" | head -n1 | cut -d= -f2- | tr -d '"' | tr -d "'")"

if [[ -z "${POSTGRES_USER}" || -z "${POSTGRES_DB}" ]]; then
  echo "ERRO: POSTGRES_USER ou POSTGRES_DB ausentes no .env" >&2
  exit 1
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
OUT_FILE="${BACKUP_DIR}/${POSTGRES_DB}-${STAMP}.sql.gz"

DOCKER_CMD="docker"
if ! docker info >/dev/null 2>&1; then
  DOCKER_CMD="sudo docker"
fi

echo "Gerando backup de '${POSTGRES_DB}' em ${OUT_FILE}..."
${DOCKER_CMD} compose exec -T db pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" --no-owner --no-acl \
  | gzip -9 > "${OUT_FILE}"
chmod 600 "${OUT_FILE}"

echo "OK: backup salvo em ${OUT_FILE} ($(du -h "${OUT_FILE}" | cut -f1))."
echo "AVISO: nunca versione arquivos de backups/ no Git."
