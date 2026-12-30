#!/usr/bin/env bash
# Install Steam Deck Zapret into the user home directory.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${STEAMDECK_ZAPRET_HOME:-${HOME}/.local/share/steamdeck-zapret}"
BIN_DIR="${HOME}/.local/bin"
APP_DIR="${HOME}/.local/share/applications"
DESKTOP_DIR="${HOME}/Desktop"
ZAPRET2_URL="https://github.com/bol-van/zapret2/releases/download/v1.0.9/zapret2-v1.0.9.tar.gz"
ZAPRET2_SHA256="00144e38f19ad1a82e5671310fcf854f0a27a7af3a17e2038b027336eb8caac6"
NFQWS2_SHA256="4b2e7811b1f69968792702dc69a9b899055d42ac3195738fe2476cade6811936"
NFQWS2_PATH="zapret2-v1.0.9/binaries/linux-x86_64/nfqws2"

need_cmd() {
  command -v "$1" >/dev/null 2>&1
}

download() {
  local url="$1" dest="$2"
  if need_cmd curl; then
    curl -L --fail --retry 3 -o "${dest}" "${url}"
  elif need_cmd wget; then
    wget -O "${dest}" "${url}"
  else
    echo "Нужен curl или wget" >&2
    exit 1
  fi
}

sha256_of() {
  if need_cmd sha256sum; then
    sha256sum "$1" | awk '{print $1}'
  else
    python3 - "$1" <<'PY'
import hashlib, sys
print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())
PY
  fi
}

echo "== Steam Deck Zapret installer =="
echo "Каталог установки: ${PREFIX}"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "Установщик рассчитан на Linux / SteamOS" >&2
  exit 1
fi

if ! need_cmd python3; then
  echo "Нужен python3" >&2
  exit 1
fi

if ! python3 -c "import PySide6" >/dev/null 2>&1; then
  echo "Ставлю PySide6 в пользовательское окружение..."
  python3 -m pip install --user -r "${ROOT}/requirements.txt"
fi

mkdir -p "${PREFIX}" "${BIN_DIR}" "${APP_DIR}"
cp -a "${ROOT}/src" "${PREFIX}/"
cp -a "${ROOT}/data" "${PREFIX}/"
cp -a "${ROOT}/helper" "${PREFIX}/"
cp -a "${ROOT}/systemd" "${PREFIX}/"
cp -a "${ROOT}/polkit" "${PREFIX}/"
cp -a "${ROOT}/steamdeck-zapret.py" "${PREFIX}/"
cp -a "${ROOT}/requirements.txt" "${PREFIX}/"
chmod +x "${PREFIX}/helper/zapret-helper" "${PREFIX}/steamdeck-zapret.py"

if [[ ! -x "${PREFIX}/nfqws2" ]]; then
  tmp="$(mktemp -d)"
  echo "Скачиваю zapret2 v1.0.9..."
  download "${ZAPRET2_URL}" "${tmp}/zapret2.tar.gz"
  got="$(sha256_of "${tmp}/zapret2.tar.gz")"
  if [[ "${got}" != "${ZAPRET2_SHA256}" ]]; then
    echo "SHA256 архива zapret2 не совпал" >&2
    exit 1
  fi
  tar -xzf "${tmp}/zapret2.tar.gz" -C "${tmp}"
  cp "${tmp}/${NFQWS2_PATH}" "${PREFIX}/nfqws2"
  chmod +x "${PREFIX}/nfqws2"
  got_bin="$(sha256_of "${PREFIX}/nfqws2")"
  if [[ "${got_bin}" != "${NFQWS2_SHA256}" ]]; then
    echo "SHA256 nfqws2 не совпал" >&2
    exit 1
  fi
  rm -rf "${tmp}"
fi

if ! need_cmd nft; then
  echo
  echo "Не найден nftables. На SteamOS один раз выполните:"
  echo "  sudo steamos-readonly disable"
  echo "  sudo pacman -S nftables"
  echo "  sudo steamos-readonly enable"
  echo "После этого снова запустите install.sh"
fi

cat > "${BIN_DIR}/steamdeck-zapret" <<EOF
#!/usr/bin/env bash
export STEAMDECK_ZAPRET_HOME="${PREFIX}"
export PYTHONPATH="${PREFIX}/src\${PYTHONPATH:+:\${PYTHONPATH}}"
exec python3 "${PREFIX}/steamdeck-zapret.py" "\$@"
EOF
chmod +x "${BIN_DIR}/steamdeck-zapret"

cat > "${BIN_DIR}/steamdeck-zapret-helper" <<EOF
#!/usr/bin/env bash
export STEAMDECK_ZAPRET_HOME="${PREFIX}"
exec "${PREFIX}/helper/zapret-helper" "\$@"
EOF
chmod +x "${BIN_DIR}/steamdeck-zapret-helper"

cat > "${APP_DIR}/steamdeck-zapret.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Steam Deck Zapret
Comment=DPI bypass for Discord and YouTube
Exec=${BIN_DIR}/steamdeck-zapret
Icon=network-vpn
Terminal=false
Categories=Network;
EOF

if [[ -d "${DESKTOP_DIR}" ]]; then
  cp "${APP_DIR}/steamdeck-zapret.desktop" "${DESKTOP_DIR}/steamdeck-zapret.desktop"
  chmod +x "${DESKTOP_DIR}/steamdeck-zapret.desktop" || true
fi

echo
echo "Файлы скопированы. Для службы нужен sudo:"
echo "  pkexec ${BIN_DIR}/steamdeck-zapret-helper install"
if need_cmd pkexec; then
  pkexec "${BIN_DIR}/steamdeck-zapret-helper" install || true
elif need_cmd sudo; then
  sudo "${BIN_DIR}/steamdeck-zapret-helper" install || true
fi

echo
echo "Готово. Запуск: ${BIN_DIR}/steamdeck-zapret"
echo "Либо ярлык Steam Deck Zapret в меню приложений."
