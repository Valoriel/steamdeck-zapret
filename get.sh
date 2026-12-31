#!/usr/bin/env bash
# Download Steam Deck Zapret and run the installer. No git required.
set -euo pipefail

DEST="${STEAMDECK_ZAPRET_SRC:-${HOME}/steamdeck-zapret}"
ZIP_URL="${STEAMDECK_ZAPRET_ZIP:-https://github.com/Valoriel/steamdeck-zapret/archive/refs/heads/main.zip}"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "Этот установщик рассчитан на Steam Deck / Linux" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Нужен python3" >&2
  exit 1
fi

tmp="$(mktemp -d)"
cleanup() { rm -rf "${tmp}"; }
trap cleanup EXIT

echo "Скачиваю Steam Deck Zapret..."
if command -v curl >/dev/null 2>&1; then
  curl -L --fail --retry 3 -o "${tmp}/src.zip" "${ZIP_URL}"
elif command -v wget >/dev/null 2>&1; then
  wget -O "${tmp}/src.zip" "${ZIP_URL}"
else
  echo "Нужен curl или wget" >&2
  exit 1
fi

python3 - "${tmp}/src.zip" "${tmp}" <<'PY'
import sys, zipfile
zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])
PY

src="$(find "${tmp}" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
if [[ -z "${src}" || ! -f "${src}/install.sh" ]]; then
  echo "В архиве нет install.sh" >&2
  exit 1
fi

rm -rf "${DEST}"
mkdir -p "$(dirname "${DEST}")"
mv "${src}" "${DEST}"
chmod +x "${DEST}/install.sh" "${DEST}/get.sh" 2>/dev/null || true
bash "${DEST}/install.sh"
