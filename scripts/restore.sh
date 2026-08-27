#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="${ENV_FILE:-$PROJECT_DIR/.env}"
usage() { echo "Usage: $0 ARCHIVE [TARGET_DB] [--allow-source-overwrite]"; }
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" || $# -lt 1 ]]; then usage; exit $([[ $# -lt 1 ]] && echo 1 || echo 0); fi
command -v mongorestore >/dev/null 2>&1 || { echo "Erreur : mongorestore est introuvable. Installez MongoDB Database Tools." >&2; exit 127; }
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
archive="$1"; shift
[[ -f "$archive" ]] || { echo "Erreur : archive introuvable : $archive" >&2; exit 1; }
target_db="${1:-${MONGODB_DATABASE}_restore_$(date +%Y%m%d_%H%M%S)}"
[[ "$target_db" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,37}$ ]] || { echo "Erreur : nom de base cible invalide ou supérieur à 38 caractères." >&2; exit 2; }
[[ $# -le 2 ]] || { usage >&2; exit 2; }
allow_source=false
[[ "${2:-}" == "--allow-source-overwrite" ]] && allow_source=true
[[ -z "${2:-}" || "$allow_source" == true ]] || { usage >&2; exit 2; }
[[ "$target_db" != "$MONGODB_DATABASE" || "$allow_source" == true ]] || { echo "Erreur : restauration vers la base source refusée. Utilisez --allow-source-overwrite explicitement." >&2; exit 2; }
args=(--uri="$MONGODB_URI" --archive="$archive" --gzip --nsFrom="${MONGODB_DATABASE}.*" --nsTo="${target_db}.*" --drop)
mongorestore "${args[@]}"
echo "Restauration terminée dans la base : $target_db"
