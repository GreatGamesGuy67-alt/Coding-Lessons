# Python LAN Server with Bot & HTML-Escaping Firewalls

"""
Zero-dependency Python LAN Web & REST API Server with Firewalls & Auto-Shutdown.
- Supports GET, POST, PATCH, and DELETE over your local network (0.0.0.0).
- Stores records in 'Stored_Server_data/DataManifest.json'.
- Bot Firewall: Blocks requests with bot/crawler User-Agent headers (e.g., Googlebot,
  curl, python-requests, etc.) with HTTP 403 unless User-Agent contains 'GrapeGreenBot'.
- HTML Escaping Firewall: Automatically HTML-escapes incoming string values on
  POST/PATCH requests unless the valid password ('Qwerty123Abc') is provided via
  the 'X-Raw-Html-Password' header or 'raw_html_password' JSON field.
- Auto-Shutdown: Tracks active browser tabs via heartbeat and stops when 0 tabs remain."""
import hmacimport htmlimport jsonimport osimport reimport socketimport threadingimport timefrom http.server import SimpleHTTPRequestHandler, ThreadingHTTPServerfrom urllib.parse import parse_qs, urlparse
HOST = "0.0.0.0"PORT = 8000DATA_FILE = os.path.join("Stored_Server_data", "DataManifest.json")
# Firewall configurationALLOWED_BOT_NAME = "GrapeGreenBot"RAW_HTML_PASSWORD = "Qwerty123Abc"
# Common bot/scraper signatures in User-Agent headersBOT_PATTERN = re.compile(
    r"(bot|crawler|spider|slurp|googlebot|bingbot|yandex|baiduspider|duckduckbot|"
    r"facebookexternalhit|twitterbot|rogerbot|linkedinbot|embedly|quora link preview|"
    r"showyoubot|outbrain|pinterest|slackbot|vkshare|w3c_validator|whatsapp|discordbot|"
    r"scrapy|httpclient|curl|wget|python-requests|aiohttp|go-http-client|headless)",
    re.IGNORECASE,
)
# Auto-shutdown settingsHEARTBEAT_TIMEOUT = 10.0     # Seconds without a ping before a tab is considered closedINITIAL_GRACE_PERIOD = 30.0  # Seconds after startup before checking for 0 users
# Track active browser tabs: { tab_id: last_seen_timestamp }ACTIVE_TABS: dict[str, float] = {}TABS_LOCK = threading.Lock()HAS_EVER_HAD_USER = False
# Lightweight script injected into served HTML pages to track open tabsHEARTBEAT_SNIPPET = """
<script>
(function() {
  const tabId = sessionStorage.getItem('ggl_tab_id') ||
    (Date.now().toString(36) + Math.random().toString(36).slice(2));
  sessionStorage.setItem('ggl_tab_id', tabId);

  function ping() {
    fetch('/api/heartbeat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tabId: tabId }),
      keepalive: true
    }).catch(() => {});
  }

  ping();
  setInterval(ping, 3000);

  window.addEventListener('pagehide', function() {
    const blob = new Blob([JSON.stringify({ tabId: tabId })], { type: 'application/json' });
    navigator.sendBeacon('/api/leave', blob);
  });
})();
</script>"""

def get_lan_ip() -> str:
    """Detect the local LAN IPv4 address of this machine."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()

def ensure_data_dir() -> None:
    """Ensure the parent directory for DATA_FILE exists."""
    parent_dir = os.path.dirname(DATA_FILE)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

def load_data() -> dict:
    """Load JSON storage from disk or initialize a default structure."""
    ensure_data_dir()
    if not os.path.exists(DATA_FILE):
        default_data = {
            "schema_version": "1.0.0",
            "project": "GrapeGreen Lessons",
            "storage_directory": "validated_pdf/",
            "last_upload": int(time.time() * 1000),
            "total_records": 0,
            "records": []
        }
        save_data(default_data)
        return default_data

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data: dict) -> None:
    """Persist JSON storage to disk with updated millisecond timestamp."""
    ensure_data_dir()
    active_records = [r for r in data.get("records", []) if r.get("student")]
    data["total_records"] = len(active_records)
    data["last_upload"] = int(time.time() * 1000)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def contains_raw_html(value) -> bool:
    """Recursively check if a payload contains unescaped HTML tags or angle brackets."""
    if isinstance(value, str):
        return bool(re.search(r"<[^>]+>", value)) or ("<" in value or ">" in value)
    if isinstance(value, dict):
        return any(contains_raw_html(v) for k, v in value.items() if k != "raw_html_password")
    if isinstance(value, list):
        return any(contains_raw_html(item) for item in value)
    return False

def escape_payload_strings(value):
    """Recursively HTML-escape all string values in a dictionary or list."""
    if isinstance(value, str):
        return html.escape(value, quote=True)
    if isinstance(value, dict):
        return {
            k: (v if k == "raw_html_password" else escape_payload_strings(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [escape_payload_strings(item) for item in value]
    return value

class LANRequestHandler(SimpleHTTPRequestHandler):
    """HTTP handler with Bot Firewall, HTML-Escaping Firewall, and tab tracking."""

    def log_message(self, format: str, *args) -> None:
        if args and ("/api/heartbeat" in str(args[0]) or "/api/leave" in str(args[0])):
            return
        super().log_message(format, *args)

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Authorization, X-Raw-Html-Password",
        )

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_bot_firewall(self) -> bool:
        """
        Block bots/crawlers detected in User-Agent unless 'GrapeGreenBot' is present.
        Returns True if request is allowed, False if blocked.
        """
        user_agent = self.headers.get("User-Agent", "").strip()

        # Allow trusted GrapeGreenBot explicitly
        if ALLOWED_BOT_NAME.lower() in user_agent.lower():
            return True

        # Block empty User-Agents or known bot/crawler signatures
        if not user_agent or BOT_PATTERN.search(user_agent):
            client_ip = self.client_address[0]
            print(f"[FIREWALL - BOT BLOCKED] IP={client_ip} User-Agent='{user_agent}'")
            self._send_json(
                403,
                {
                    "error": "Blocked by GrapeGreen Bot Firewall.",
                    "reason": f"Bot User-Agent detected. Only '{ALLOWED_BOT_NAME}' is permitted.",
                },
            )
            return False

        return True

    def _apply_html_firewall(self, body: dict) -> tuple[bool, dict]:
        """
        Enforce HTML escaping unless the valid password ('Qwerty123Abc') is supplied.
        Returns (is_allowed, processed_body).
        """
        supplied_password = (
            self.headers.get("X-Raw-Html-Password")
            or body.get("raw_html_password")
            or ""
        )
        password_valid = hmac.compare_digest(str(supplied_password), RAW_HTML_PASSWORD)

        if contains_raw_html(body):
            if password_valid:
                # Password matched: allow raw unescaped HTML through
                cleaned = {k: v for k, v in body.items() if k != "raw_html_password"}
                return True, cleaned

            # Reject if user explicitly sent a wrong password
            if supplied_password:
                client_ip = self.client_address[0]
                print(f"[FIREWALL - HTML AUTH FAILED] IP={client_ip} Invalid password attempt.")
                self._send_json(
                    403,
                    {
                        "error": "Blocked by HTML Escaping Firewall.",
                        "reason": "Invalid password for sending unescaped HTML.",
                    },
                )
                return False, {}

            # No password supplied: sanitize by HTML-escaping all strings automatically
            sanitized = escape_payload_strings(body)
            return True, sanitized

        return True, body

    def _read_json_body(self) -> dict | None:
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                return {}
            raw_body = self.rfile.read(content_length).decode("utf-8")
            return json.loads(raw_body)
        except (ValueError, json.JSONDecodeError):
            return None

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    # --- GET Requests ---
    def do_GET(self) -> None:
        if not self._check_bot_firewall():
            return

        parsed = urlparse(self.path)

        if parsed.path == "/api/records":
            try:
                data = load_data()
                query = parse_qs(parsed.query)
                student_filter = query.get("student", [None])[0]

                if student_filter:
                    matches = [
                        r for r in data.get("records", [])
                        if r.get("student") and r["student"].lower() == student_filter.lower()
                    ]
                    self._send_json(200, {"status": "ok", "matches": matches})
                else:
                    self._send_json(200, {"status": "ok", "data": data})
            except Exception as exc:
                self._send_json(500, {"error": f"Failed to read records: {exc}"})
            return

        # Serve HTML files with automatic tab-heartbeat tracking injected
        local_path = self.translate_path(parsed.path)
        if os.path.isdir(local_path):
            index_file = os.path.join(local_path, "index.html")
            if os.path.exists(index_file):
                local_path = index_file

        if os.path.isfile(local_path) and local_path.lower().endswith((".html", ".htm")):
            try:
                with open(local_path, "r", encoding="utf-8", errors="replace") as f:
                    page_html = f.read()

                if "</body>" in page_html.lower():
                    idx = page_html.lower().rfind("</body>")
                    page_html = page_html[:idx] + HEARTBEAT_SNIPPET + page_html[idx:]
                else:
                    page_html += HEARTBEAT_SNIPPET

                encoded = page_html.encode("utf-8")
                self.send_response(200)
                self._send_cors_headers()
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
                return
            except Exception as exc:
                self._send_json(500, {"error": f"Failed to serve HTML: {exc}"})
                return

        super().do_GET()

    # --- POST Requests ---
    def do_POST(self) -> None:
        global HAS_EVER_HAD_USER

        if not self._check_bot_firewall():
            return

        parsed = urlparse(self.path)

        # 1. Tab heartbeat ping
        if parsed.path == "/api/heartbeat":
            body = self._read_json_body() or {}
            tab_id = body.get("tabId")
            if tab_id:
                with TABS_LOCK:
                    ACTIVE_TABS[tab_id] = time.time()
                    HAS_EVER_HAD_USER = True
            self._send_json(200, {"status": "alive", "active_tabs": len(ACTIVE_TABS)})
            return

        # 2. Tab closed beacon
        if parsed.path == "/api/leave":
            body = self._read_json_body() or {}
            tab_id = body.get("tabId")
            with TABS_LOCK:
                if tab_id and tab_id in ACTIVE_TABS:
                    del ACTIVE_TABS[tab_id]
                remaining = len(ACTIVE_TABS)
            print(f"[INFO] Browser tab closed. Active tabs remaining: {remaining}")
            self._send_json(200, {"status": "left", "active_tabs": remaining})
            return

        # 3. Create student PDF record
        if parsed.path != "/api/records":
            self._send_json(404, {"error": "Endpoint not found."})
            return

        raw_body = self._read_json_body()
        if raw_body is None or not raw_body.get("student"):
            self._send_json(400, {"error": "Invalid JSON or missing 'student' field."})
            return

        allowed, body = self._apply_html_firewall(raw_body)
        if not allowed:
            return

        try:
            data = load_data()
            new_record = {
                "student": body["student"],
                "pdf": body.get("pdf", f"validated_pdf/{body['student']}.pdf"),
                "date_earned": body.get("date_earned", time.strftime("%Y-%m-%d")),
                "type_pdf": body.get("type_pdf", "beginner"),
            }

            placed = False
            for idx, item in enumerate(data["records"]):
                if item.get("student") is None:
                    data["records"][idx] = new_record
                    placed = True
                    break
            if not placed:
                data["records"].append(new_record)

            save_data(data)
            self._send_json(201, {"status": "created", "record": new_record})
        except Exception as exc:
            self._send_json(500, {"error": f"Server error on POST: {exc}"})

    # --- PATCH Requests ---
    def do_PATCH(self) -> None:
        if not self._check_bot_firewall():
            return

        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        raw_body = self._read_json_body()
        if raw_body is None or not raw_body.get("student"):
            self._send_json(400, {"error": "Invalid JSON or missing 'student' identifier."})
            return

        allowed, body = self._apply_html_firewall(raw_body)
        if not allowed:
            return

        try:
            data = load_data()
            target_student = body["student"].lower()
            updated_record = None

            for record in data["records"]:
                if record.get("student") and record["student"].lower() == target_student:
                    for field in ("pdf", "date_earned", "type_pdf"):
                        if field in body:
                            record[field] = body[field]
                    updated_record = record
                    break

            if not updated_record:
                self._send_json(404, {"error": f"Student '{body['student']}' not found."})
                return

            save_data(data)
            self._send_json(200, {"status": "updated", "record": updated_record})
        except Exception as exc:
            self._send_json(500, {"error": f"Server error on PATCH: {exc}"})

    # --- DELETE Requests ---
    def do_DELETE(self) -> None:
        if not self._check_bot_firewall():
            return

        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        query = parse_qs(parsed.query)
        body = self._read_json_body() or {}
        target = query.get("student", [body.get("student")])[0]

        if not target:
            self._send_json(400, {"error": "Provide 'student' in query (?student=Name) or JSON body."})
            return

        try:
            data = load_data()
            original_count = len([r for r in data["records"] if r.get("student")])
            data["records"] = [
                r for r in data["records"]
                if not (r.get("student") and r["student"].lower() == target.lower())
            ]
            new_count = len([r for r in data["records"] if r.get("student")])

            if new_count == original_count:
                self._send_json(404, {"error": f"Student '{target}' not found."})
                return

            save_data(data)
            self._send_json(200, {"status": "deleted", "student": target})
        except Exception as exc:
            self._send_json(500, {"error": f"Server error on DELETE: {exc}"})

def monitor_active_users(server: ThreadingHTTPServer) -> None:
    """Shut down the server automatically when all browser tabs have closed."""
    start_time = time.time()
    while True:
        time.sleep(2.0)
        now = time.time()

        with TABS_LOCK:
            expired = [
                tid for tid, last_seen in ACTIVE_TABS.items()
                if (now - last_seen) > HEARTBEAT_TIMEOUT
            ]
            for tid in expired:
                del ACTIVE_TABS[tid]

            active_count = len(ACTIVE_TABS)
            had_user = HAS_EVER_HAD_USER

        if not had_user and (now - start_time) < INITIAL_GRACE_PERIOD:
            continue

        if active_count == 0:
            time.sleep(3.0)
            with TABS_LOCK:
                if len(ACTIVE_TABS) == 0:
                    print("\n[INFO] Last browser tab closed (0 active users). Stopping LAN.py...")
                    server.shutdown()
                    break

if __name__ == "__main__":
    ensure_data_dir()
    lan_ip = get_lan_ip()
    server = ThreadingHTTPServer((HOST, PORT), LANRequestHandler)

    watcher_thread = threading.Thread(target=monitor_active_users, args=(server,), daemon=True)
    watcher_thread.start()

    print("====================================================")
    print(" GrapeGreen Lessons LAN Server Running!")
    print(f" Local URL : http://localhost:{PORT}")
    print(f" LAN URL   : http://{lan_ip}:{PORT}")
    print(f" API Route : http://{lan_ip}:{PORT}/api/records")
    print(f" Data File : {DATA_FILE}")
    print(f" Bot Rule  : Blocks bots unless UA is '{ALLOWED_BOT_NAME}'")
    print(" HTML Rule : Escapes HTML unless password is provided")
    print(" Auto-Stop : Shuts down automatically when all tabs close")
    print("====================================================")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down LAN server...")
    finally:
        server.server_close()


