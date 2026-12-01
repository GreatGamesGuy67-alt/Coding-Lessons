# Auto-Start & Stop Shell Script for LAN.py

#!/usr/bin/env bash# ==============================================================================# GrapeGreen Lessons - LAN Server Network Watcher (lan_watcher.sh)# - Starts LAN.py automatically when Wi-Fi / LAN connects.# - Stops LAN.py cleanly when the network disconnects.# - Respects LAN.py's auto-shutdown when the last browser tab closes, and only#   re-arms on a fresh network reconnect (or manual restart).# ==============================================================================
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_SCRIPT="${SCRIPT_DIR}/LAN.py"
DATA_MANIFEST="${SCRIPT_DIR}/Stored_Server_data/DataManifest.json"
CHECK_INTERVAL=3

SERVER_PID=""
WAS_ONLINE=0
AUTO_STOPPED_BY_TABS=0
# Pick the available Python executableif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"else
  echo "[ERROR] Python is not installed or not in PATH."
  exit 1fi
if [[ ! -f "${SERVER_SCRIPT}" ]]; then
  echo "[ERROR] Could not find ${SERVER_SCRIPT}"
  exit 1fi
# Ensure Stored_Server_data/ directory exists before launching
mkdir -p "$(dirname "${DATA_MANIFEST}")"
# Check if the machine currently has a non-loopback LAN IPv4 address
has_lan_connection() {
  local ip=""

  # Linux (hostname -I or ip route)
  if command -v hostname >/dev/null 2>&1; then
    ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  fi

  # macOS fallback (en0 Wi-Fi / en1 Ethernet)
  if [[ -z "${ip}" ]] && command -v ipconfig >/dev/null 2>&1; then
    ip="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)"
  fi

  # Windows Git Bash / MSYS2 fallback
  if [[ -z "${ip}" ]] && command -v ipconfig.exe >/dev/null 2>&1; then
    ip="$(ipconfig.exe 2>/dev/null | grep -E "IPv4 Address" | grep -v "127.0.0.1" | head -n 1 | awk -F': ' '{print $2}' | tr -d '\r')"
  fi

  [[ -n "${ip}" && "${ip}" != "127.0.0.1" ]]
}

start_server() {
  if [[ -n "${SERVER_PID}" ]] && kill -0 "${SERVER_PID}" 2>/dev/null; then
    return
  fi

  echo "[$(date '+%H:%M:%S')] Network connected! Starting LAN.py..."
  (
    cd "${SCRIPT_DIR}" || exit 1
    exec "${PYTHON_BIN}" "${SERVER_SCRIPT}"
  ) &
  SERVER_PID=$!
  AUTO_STOPPED_BY_TABS=0
  echo "[$(date '+%H:%M:%S')] LAN.py running (PID: ${SERVER_PID})"
}

stop_server() {
  if [[ -n "${SERVER_PID}" ]] && kill -0 "${SERVER_PID}" 2>/dev/null; then
    echo "[$(date '+%H:%M:%S')] Stopping LAN.py (PID: ${SERVER_PID})..."
    kill -TERM "${SERVER_PID}" 2>/dev/null || true
    wait "${SERVER_PID}" 2>/dev/null || true
    echo "[$(date '+%H:%M:%S')] LAN.py stopped."
  fi
  SERVER_PID=""
}

cleanup() {
  echo ""
  echo "[$(date '+%H:%M:%S')] Exiting lan_watcher.sh..."
  stop_server
  exit 0
}
# Cleanly stop LAN.py when pressing Ctrl+C or closing the terminal
trap cleanup SIGINT SIGTERM EXIT

echo "===================================================="
echo " GrapeGreen Lessons - Network Watcher Active"
echo " Watching : ${SERVER_SCRIPT}"
echo " Manifest : ${DATA_MANIFEST}"
echo " Press Ctrl+C to stop."
echo "===================================================="
while true; do
  if has_lan_connection; then
    if [[ "${WAS_ONLINE}" -eq 0 ]]; then
      WAS_ONLINE=1
      AUTO_STOPPED_BY_TABS=0
      start_server
    elif [[ -n "${SERVER_PID}" ]] && ! kill -0 "${SERVER_PID}" 2>/dev/null; then
      # LAN.py exited cleanly on its own (e.g., last browser tab closed)
      if [[ "${AUTO_STOPPED_BY_TABS}" -eq 0 ]]; then
        echo "[$(date '+%H:%M:%S')] LAN.py exited (all browser tabs closed). Waiting for next network reconnect..."
        AUTO_STOPPED_BY_TABS=1
        SERVER_PID=""
      fi
    fi
  else
    if [[ "${WAS_ONLINE}" -eq 1 ]]; then
      echo "[$(date '+%H:%M:%S')] Network disconnected!"
      WAS_ONLINE=0
      AUTO_STOPPED_BY_TABS=0
      stop_server
    fi
  fi

  sleep "${CHECK_INTERVAL}"done


