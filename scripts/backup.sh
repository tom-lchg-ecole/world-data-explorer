#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="${ENV_FILE:-$PROJECT_DIR/.env}"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups}"

usage() { echo "Usage: $0 [archive-file]"; }
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
[[ $# -le 1 ]] || { usage >&2; exit 2; }
command -v mongodump >/dev/null 2>&1 || { echo "Erreur : mongodump est introuvable. Installez MongoDB Database Tools." >&2; exit 127; }
[[ -f "$ENV_FILE" ]] || { echo "Erreur : fichier .env introuvable ($ENV_FILE)." >&2; exit 1; }
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
: "${MONGODB_URI:?Erreur : MONGODB_URI est absente de $ENV_FILE}"
: "${MONGODB_DATABASE:?Erreur : MONGODB_DATABASE est absente de $ENV_FILE}"
[[ "$MONGODB_DATABASE" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,37}$ ]] || {
  echo "Erreur : MONGODB_DATABASE contient un nom de base invalide." >&2
  exit 2
}

mkdir -p "$BACKUP_DIR"
archive="${1:-$BACKUP_DIR/${MONGODB_DATABASE}-$(date +%Y%m%d_%H%M%S).archive.gz}"
mkdir -p "$(dirname -- "$archive")"
[[ ! -e "$archive" ]] || { echo "Erreur : l’archive existe déjà : $archive" >&2; exit 2; }
mongodump --uri="$MONGODB_URI" --db="$MONGODB_DATABASE" --archive="$archive" --gzip
echo "Sauvegarde créée : $archive"
