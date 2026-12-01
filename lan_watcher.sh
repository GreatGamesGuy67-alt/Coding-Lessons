# Auto-Start & Stop Shell Script for LAN.py with BackupLAN.py Fallback

#!/usr/bin/env bash# ==============================================================================# GrapeGreen Lessons - LAN Server Network Watcher (lan_watcher.sh)# - Starts LAN.py automatically when Wi-Fi / LAN connects.# - Falls back to BackupLAN.py if LAN.py is missing, crashes, fails to start,#   or exits with any non-zero/error status (not caused by normal bot blocking,#   since bot blocks return HTTP 403 without stopping the server).# - Stops whichever server is running cleanly when the network disconnects.# - Respects clean auto-shutdown (exit code 0) when the last browser tab closes.# ==============================================================================
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PRIMARY_SCRIPT="${SCRIPT_DIR}/LAN.py"
BACKUP_SCRIPT="${SCRIPT_DIR}/BackupLAN.py"
DATA_MANIFEST="${SCRIPT_DIR}/Stored_Server_data/DataManifest.json"
CHECK_INTERVAL=3
STARTUP_HEALTH_DELAY=2

SERVER_PID=""
ACTIVE_SCRIPT=""
WAS_ONLINE=0
AUTO_STOPPED_BY_TABS=0
# Pick the available Python executableif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"else
  echo "[ERROR] Python is not installed or not in PATH."
  exit 1fi
if [[ ! -f "${PRIMARY_SCRIPT}" && ! -f "${BACKUP_SCRIPT}" ]]; then
  echo "[ERROR] Could not find ${PRIMARY_SCRIPT} or ${BACKUP_SCRIPT}"
  exit 1fi
# Ensure Stored_Server_data/ directory exists before launching
mkdir -p "$(dirname "${DATA_MANIFEST}")"
# Check if the machine currently has a non-loopback LAN IPv4 address
has_lan_connection() {
  local ip=""

  # Linux (hostname -I)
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

launch_script() {
  local target_script="$1"
  local label
  label="$(basename "${target_script}")"

  if [[ ! -f "${target_script}" ]]; then
    echo "[$(date '+%H:%M:%S')] [WARN] ${label} not found."
    return 1
  fi

  echo "[$(date '+%H:%M:%S')] Starting ${label}..."
  (
    cd "${SCRIPT_DIR}" || exit 1
    exec "${PYTHON_BIN}" "${target_script}"
  ) &
  local pid=$!

  # Brief health check to catch immediate syntax/import/port-in-use crashes
  sleep "${STARTUP_HEALTH_DELAY}"
  if ! kill -0 "${pid}" 2>/dev/null; then
    wait "${pid}" 2>/dev/null
    local exit_code=$?
    echo "[$(date '+%H:%M:%S')] [ERROR] ${label} failed during startup (exit code: ${exit_code})."
    return 1
  fi

  SERVER_PID="${pid}"
  ACTIVE_SCRIPT="${label}"
  AUTO_STOPPED_BY_TABS=0
  echo "[$(date '+%H:%M:%S')] ${label} running (PID: ${SERVER_PID})"
  return 0
}

start_server() {
  if [[ -n "${SERVER_PID}" ]] && kill -0 "${SERVER_PID}" 2>/dev/null; then
    return
  fi

  echo "[$(date '+%H:%M:%S')] Network connected! Launching server..."

  # Try primary LAN.py first; if it fails for any reason, fall back to BackupLAN.py
  if launch_script "${PRIMARY_SCRIPT}"; then
    return 0
  fi

  echo "[$(date '+%H:%M:%S')] [FALLBACK] Switching to BackupLAN.py..."
  if launch_script "${BACKUP_SCRIPT}"; then
    return 0
  fi

  echo "[$(date '+%H:%M:%S')] [ERROR] Both LAN.py and BackupLAN.py failed to start."
  SERVER_PID=""
  ACTIVE_SCRIPT=""
  return 1
}

stop_server() {
  if [[ -n "${SERVER_PID}" ]] && kill -0 "${SERVER_PID}" 2>/dev/null; then
    echo "[$(date '+%H:%M:%S')] Stopping ${ACTIVE_SCRIPT} (PID: ${SERVER_PID})..."
    kill -TERM "${SERVER_PID}" 2>/dev/null || true
    wait "${SERVER_PID}" 2>/dev/null || true
    echo "[$(date '+%H:%M:%S')] ${ACTIVE_SCRIPT} stopped."
  fi
  SERVER_PID=""
  ACTIVE_SCRIPT=""
}

cleanup() {
  echo ""
  echo "[$(date '+%H:%M:%S')] Exiting lan_watcher.sh..."
  stop_server
  exit 0
}
# Cleanly stop the active server when pressing Ctrl+C or closing the terminal
trap cleanup SIGINT SIGTERM EXIT

echo "===================================================="
echo " GrapeGreen Lessons - Network Watcher Active"
echo " Primary  : ${PRIMARY_SCRIPT}"
echo " Fallback : ${BACKUP_SCRIPT}"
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
      # Inspect the exit status of the server that just stopped
      wait "${SERVER_PID}" 2>/dev/null
      EXIT_CODE=$?
      PREV_SCRIPT="${ACTIVE_SCRIPT}"
      SERVER_PID=""
      ACTIVE_SCRIPT=""

      if [[ "${EXIT_CODE}" -eq 0 ]]; then
        # Exit code 0 = clean auto-shutdown when last browser tab closed
        if [[ "${AUTO_STOPPED_BY_TABS}" -eq 0 ]]; then
          echo "[$(date '+%H:%M:%S')] ${PREV_SCRIPT} exited cleanly (all browser tabs closed). Waiting for next reconnect..."
          AUTO_STOPPED_BY_TABS=1
        fi
      else
        # Non-zero exit code = unexpected crash or runtime failure
        echo "[$(date '+%H:%M:%S')] [ERROR] ${PREV_SCRIPT} crashed unexpectedly (exit code: ${EXIT_CODE})."
        if [[ "${PREV_SCRIPT}" == "LAN.py" ]]; then
          echo "[$(date '+%H:%M:%S')] [FALLBACK] Launching BackupLAN.py..."
          launch_script "${BACKUP_SCRIPT}" || true
        fi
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


