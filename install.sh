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

is_steamos() {
  [[ -f /etc/os-release ]] && grep -qiE 'steamos|steamdeck' /etc/os-release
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

run_root() {
  if need_cmd pkexec && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    pkexec "$@"
  elif need_cmd sudo; then
    sudo "$@"
  else
    echo "Нужен pkexec или sudo" >&2
    exit 1
  fi
}

pause_if_needed() {
  if [[ "${STEAMDECK_ZAPRET_PAUSE:-}" == "1" ]]; then
    echo
    read -r -p "Нажмите Enter, чтобы закрыть окно..." _
  fi
}

trap pause_if_needed EXIT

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

mkdir -p "${PREFIX}" "${BIN_DIR}" "${APP_DIR}"

PYTHON_BIN="python3"
if [[ -x "${PREFIX}/venv/bin/python" ]] && "${PREFIX}/venv/bin/python" -c "import PySide6" >/dev/null 2>&1; then
  PYTHON_BIN="${PREFIX}/venv/bin/python"
elif is_steamos || ! python3 -c "import PySide6" >/dev/null 2>&1; then
  echo "Ставлю PySide6 в ${PREFIX}/venv"
  python3 -m venv "${PREFIX}/venv"
  "${PREFIX}/venv/bin/python" -m pip install -r "${ROOT}/requirements.txt"
  PYTHON_BIN="${PREFIX}/venv/bin/python"
fi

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
  echo "Ставлю nftables..."
  if is_steamos; then
    run_root bash -c 'steamos-readonly disable; pacman -S --noconfirm --needed nftables; steamos-readonly enable'
  else
    run_root bash -c 'pacman -S --noconfirm --needed nftables || apt-get install -y nftables'
  fi
fi

if ! need_cmd nft; then
  echo "nftables так и не появился" >&2
  exit 1
fi

cat > "${BIN_DIR}/steamdeck-zapret" <<EOF
#!/usr/bin/env bash
export STEAMDECK_ZAPRET_HOME="${PREFIX}"
export PYTHONPATH="${PREFIX}/src\${PYTHONPATH:+:\${PYTHONPATH}}"
exec ${PYTHON_BIN} "${PREFIX}/steamdeck-zapret.py" "\$@"
EOF
chmod +x "${BIN_DIR}/steamdeck-zapret"

cat > "${BIN_DIR}/steamdeck-zapret-helper" <<EOF
#!/usr/bin/env bash
export STEAMDECK_ZAPRET_HOME="${PREFIX}"
export PYTHONPATH="${PREFIX}/src\${PYTHONPATH:+:\${PYTHONPATH}}"
exec "${PREFIX}/helper/zapret-helper" "\$@"
EOF
chmod +x "${BIN_DIR}/steamdeck-zapret-helper"

cat > "${APP_DIR}/steamdeck-zapret.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Steam Deck Zapret
Comment=DPI bypass for YouTube
Exec=${BIN_DIR}/steamdeck-zapret
Icon=network-vpn
Terminal=false
Categories=Network;
EOF

if [[ -d "${DESKTOP_DIR}" ]]; then
  cp "${APP_DIR}/steamdeck-zapret.desktop" "${DESKTOP_DIR}/steamdeck-zapret.desktop"
  chmod +x "${DESKTOP_DIR}/steamdeck-zapret.desktop" || true
fi

echo "Ставлю системную службу..."
run_root "${BIN_DIR}/steamdeck-zapret-helper" install

echo
echo "Готово. Откройте Steam Deck Zapret из меню приложений или с рабочего стола."

if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" && "${STEAMDECK_ZAPRET_NO_LAUNCH:-}" != "1" ]]; then
  "${BIN_DIR}/steamdeck-zapret" >/dev/null 2>&1 &
fi
