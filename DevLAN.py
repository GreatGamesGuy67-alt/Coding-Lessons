# DevLAN.py Sandbox Server with AES-256 Encryption (Port 9345)

"""
DevLAN.py - Dedicated Development / Sandbox LAN Server (Port 9345).
- Runs on port 9345 so it never collides with LAN.py (8000) or BackupLAN.py (8001).
- Uses an isolated sandbox manifest: 'DevServer/DataManifest.json'.
- Dev-Only AES-256 Access Gate: Every request to the Dev Server requires an
  AES-256 encrypted password token ('X-Dev-Auth') decrypting to DEV_ACCESS_PASSWORD.
- AES-256 Encrypted Transport: All incoming API payloads and outgoing API JSON
  responses are encrypted with AES-256 (using the 'cryptography' library's AESGCM
  256-bit authenticated encryption, with fallback support if installed).
- Bot Firewall: Blocks bot/crawler User-Agents with HTTP 403 unless 'GrapeGreenBot'.
- HTML Escaping Firewall: Automatically HTML-escapes incoming string values on
  POST/PATCH requests unless the valid raw-HTML password ('Qwerty123Abc') is provided.
- Dev Mode: Stays running when tabs close/refresh until Ctrl+C.

Requirement:
  pip install cryptography"""
import base64import hashlibimport hmacimport htmlimport jsonimport osimport reimport socketimport timefrom http.server import SimpleHTTPRequestHandler, ThreadingHTTPServerfrom urllib.parse import parse_qs, urlparse
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCMexcept ImportError as exc:
    raise ImportError(
        "AES-256 encryption requires the 'cryptography' package. "
        "Install it with: pip install cryptography"
    ) from exc
HOST = "0.0.0.0"PORT = 9345DATA_FILE = os.path.join("DevServer", "DataManifest.json")
# Firewall & AES-256 Security ConfigurationALLOWED_BOT_NAME = "GrapeGreenBot"RAW_HTML_PASSWORD = "Qwerty123Abc"DEV_ACCESS_PASSWORD = "DevSecretPassword256!"AES256_SHARED_SECRET = "GrapeGreen-DevServer-AES256-MasterKey"
# Derive a 32-byte (256-bit) AES key from the shared secret using SHA-256AES256_KEY = hashlib.sha256(AES256_SHARED_SECRET.encode("utf-8")).digest()
# Common bot/scraper signatures in User-Agent headersBOT_PATTERN = re.compile(
    r"(bot|crawler|spider|slurp|googlebot|bingbot|yandex|baiduspider|duckduckbot|"
    r"facebookexternalhit|twitterbot|rogerbot|linkedinbot|embedly|quora link preview|"
    r"showyoubot|outbrain|pinterest|slackbot|vkshare|w3c_validator|whatsapp|discordbot|"
    r"scrapy|httpclient|curl|wget|python-requests|aiohttp|go-http-client|headless)",
    re.IGNORECASE,
)

def aes256_encrypt(plaintext: str) -> str:
    """
    Encrypt a UTF-8 string using AES-256-GCM (256-bit key + 96-bit random nonce).
    Returns a Base64-encoded string containing nonce + ciphertext + auth tag.
    """
    nonce = os.urandom(12)
    aesgcm = AESGCM(AES256_KEY)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("ascii")

def aes256_decrypt(token_b64: str) -> str:
    """
    Decrypt a Base64-encoded AES-256-GCM payload back into a UTF-8 string.
    Raises ValueError if tampering or wrong key is detected.
    """
    try:
        raw = base64.b64decode(token_b64)
        if len(raw) < 28:  # 12-byte nonce + 16-byte GCM tag minimum
            raise ValueError("Encrypted payload too short.")
        nonce, ciphertext = raw[:12], raw[12:]
        aesgcm = AESGCM(AES256_KEY)
        plaintext_bytes = aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext_bytes.decode("utf-8")
    except Exception as exc:
        raise ValueError("AES-256 decryption failed or invalid token.") from exc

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
    """Ensure the DevServer/ directory exists."""
    parent_dir = os.path.dirname(DATA_FILE)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

def load_data() -> dict:
    """Load sandbox JSON storage from DevServer/DataManifest.json or initialize it."""
    ensure_data_dir()
    if not os.path.exists(DATA_FILE):
        default_data = {
            "schema_version": "1.0.0",
            "environment": "development",
            "encryption": "AES-256-GCM",
            "project": "GrapeGreen Lessons",
            "storage_directory": "validated_pdf/",
            "last_upload": int(time.time() * 1000),
            "total_records": 0,
            "records": [
                {
                    "student": "GreatGamesGuy67-Alt",
                    "pdf": "validated_pdf/GreatGamesGuy67-Alt_advanced.pdf",
                    "date_earned": time.strftime("%Y-%m-%d"),
                    "type_pdf": "advanced"
                },
                {
                    "student": None,
                    "pdf": None,
                    "date_earned": None,
                    "type_pdf": None
                }
            ]
        }
        save_data(default_data)
        return default_data

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data: dict) -> None:
    """Persist sandbox JSON storage with updated millisecond timestamp."""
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

class DevLANRequestHandler(SimpleHTTPRequestHandler):
    """Dev-only HTTP handler with AES-256 Dev Auth, AES-256 Data Transport, and Firewalls."""

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Authorization, X-Dev-Auth, X-Raw-Html-Password",
        )

    def _send_encrypted_json(self, status_code: int, payload: dict) -> None:
        """Encrypt the JSON payload with AES-256-GCM before sending over the network."""
        plaintext_json = json.dumps(payload)
        encrypted_blob = aes256_encrypt(plaintext_json)
        envelope = {
            "encryption": "AES-256-GCM",
            "payload": encrypted_blob,
        }
        body = json.dumps(envelope, indent=2).encode("utf-8")
        self.send_response(status_code)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("X-Encryption", "AES-256-GCM")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_bot_firewall(self) -> bool:
        """
        Block bots/crawlers detected in User-Agent unless 'GrapeGreenBot' is present.
        """
        user_agent = self.headers.get("User-Agent", "").strip()

        if ALLOWED_BOT_NAME.lower() in user_agent.lower():
            return True

        if not user_agent or BOT_PATTERN.search(user_agent):
            client_ip = self.client_address[0]
            print(f"[DEV FIREWALL - BOT BLOCKED] IP={client_ip} User-Agent='{user_agent}'")
            self._send_encrypted_json(
                403,
                {
                    "error": "Blocked by GrapeGreen Bot Firewall (Dev Server).",
                    "reason": f"Bot User-Agent detected. Only '{ALLOWED_BOT_NAME}' is permitted.",
                },
            )
            return False

        return True

    def _check_dev_aes256_auth(self) -> bool:
        """
        Verify that the request includes a valid AES-256 encrypted dev password token
        in 'X-Dev-Auth' (or '?dev_auth=' query param) that decrypts to DEV_ACCESS_PASSWORD.
        """
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        encrypted_token = (
            self.headers.get("X-Dev-Auth")
            or query.get("dev_auth", [None])[0]
            or ""
        )

        if not encrypted_token:
            self._send_encrypted_json(
                401,
                {
                    "error": "Dev Server Access Denied.",
                    "reason": "Missing AES-256 encrypted 'X-Dev-Auth' password header.",
                },
            )
            return False

        try:
            decrypted_password = aes256_decrypt(encrypted_token)
        except ValueError:
            client_ip = self.client_address[0]
            print(f"[DEV AUTH FAILED - BAD CIPHERTEXT] IP={client_ip}")
            self._send_encrypted_json(
                403,
                {
                    "error": "Dev Server Access Denied.",
                    "reason": "Could not decrypt AES-256 dev password token.",
                },
            )
            return False

        if not hmac.compare_digest(decrypted_password, DEV_ACCESS_PASSWORD):
            client_ip = self.client_address[0]
            print(f"[DEV AUTH FAILED - WRONG PASSWORD] IP={client_ip}")
            self._send_encrypted_json(
                403,
                {
                    "error": "Dev Server Access Denied.",
                    "reason": "Decrypted dev password is incorrect.",
                },
            )
            return False

        return True

    def _apply_html_firewall(self, body: dict) -> tuple[bool, dict]:
        """
        Enforce HTML escaping unless the valid raw-HTML password ('Qwerty123Abc') is supplied.
        """
        supplied_password = (
            self.headers.get("X-Raw-Html-Password")
            or body.get("raw_html_password")
            or ""
        )
        password_valid = hmac.compare_digest(str(supplied_password), RAW_HTML_PASSWORD)

        if contains_raw_html(body):
            if password_valid:
                cleaned = {k: v for k, v in body.items() if k != "raw_html_password"}
                print("[DEV FIREWALL] Raw HTML permitted with valid password.")
                return True, cleaned

            if supplied_password:
                client_ip = self.client_address[0]
                print(f"[DEV FIREWALL - HTML AUTH FAILED] IP={client_ip} Invalid password attempt.")
                self._send_encrypted_json(
                    403,
                    {
                        "error": "Blocked by HTML Escaping Firewall (Dev Server).",
                        "reason": "Invalid password for sending unescaped HTML.",
                    },
                )
                return False, {}

            print("[DEV FIREWALL] Auto-escaped incoming HTML string values.")
            sanitized = escape_payload_strings(body)
            return True, sanitized

        return True, body

    def _read_encrypted_json_body(self) -> dict | None:
        """
        Read an AES-256 encrypted JSON request envelope:
          { "payload": "<base64-aes256-ciphertext>" }
        and decrypt it into a Python dictionary.
        """
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                return {}
            raw_body = self.rfile.read(content_length).decode("utf-8")
            envelope = json.loads(raw_body)
            if not isinstance(envelope, dict) or "payload" not in envelope:
                return None
            decrypted_text = aes256_decrypt(envelope["payload"])
            return json.loads(decrypted_text)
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
        if not self._check_dev_aes256_auth():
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
                    self._send_encrypted_json(200, {"status": "ok", "server": "dev", "matches": matches})
                else:
                    self._send_encrypted_json(200, {"status": "ok", "server": "dev", "data": data})
            except Exception as exc:
                self._send_encrypted_json(500, {"error": f"Failed to read dev records: {exc}"})
            return

        super().do_GET()

    # --- POST Requests ---
    def do_POST(self) -> None:
        if not self._check_bot_firewall():
            return
        if not self._check_dev_aes256_auth():
            return

        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_encrypted_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        raw_body = self._read_encrypted_json_body()
        if raw_body is None or not raw_body.get("student"):
            self._send_encrypted_json(
                400,
                {"error": "Payload must be AES-256 encrypted JSON {'payload': '...'} containing 'student'."},
            )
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
            print(f"[DEV API - POST] Added record for '{new_record['student']}'")
            self._send_encrypted_json(201, {"status": "created", "server": "dev", "record": new_record})
        except Exception as exc:
            self._send_encrypted_json(500, {"error": f"Dev server error on POST: {exc}"})

    # --- PATCH Requests ---
    def do_PATCH(self) -> None:
        if not self._check_bot_firewall():
            return
        if not self._check_dev_aes256_auth():
            return

        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_encrypted_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        raw_body = self._read_encrypted_json_body()
        if raw_body is None or not raw_body.get("student"):
            self._send_encrypted_json(
                400,
                {"error": "Payload must be AES-256 encrypted JSON {'payload': '...'} containing 'student'."},
            )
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
                self._send_encrypted_json(404, {"error": f"Student '{body['student']}' not found in dev manifest."})
                return

            save_data(data)
            print(f"[DEV API - PATCH] Updated record for '{updated_record['student']}'")
            self._send_encrypted_json(200, {"status": "updated", "server": "dev", "record": updated_record})
        except Exception as exc:
            self._send_encrypted_json(500, {"error": f"Dev server error on PATCH: {exc}"})

    # --- DELETE Requests ---
    def do_DELETE(self) -> None:
        if not self._check_bot_firewall():
            return
        if not self._check_dev_aes256_auth():
            return

        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_encrypted_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        query = parse_qs(parsed.query)
        body = self._read_encrypted_json_body() or {}
        target = query.get("student", [body.get("student")])[0]

        if not target:
            self._send_encrypted_json(400, {"error": "Provide 'student' in query (?student=Name) or encrypted JSON body."})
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
                self._send_encrypted_json(404, {"error": f"Student '{target}' not found in dev manifest."})
                return

            save_data(data)
            print(f"[DEV API - DELETE] Removed record for '{target}'")
            self._send_encrypted_json(200, {"status": "deleted", "server": "dev", "student": target})
        except Exception as exc:
            self._send_encrypted_json(500, {"error": f"Dev server error on DELETE: {exc}"})

if __name__ == "__main__":
    ensure_data_dir()
    lan_ip = get_lan_ip()
    sample_auth_token = aes256_encrypt(DEV_ACCESS_PASSWORD)
    server = ThreadingHTTPServer((HOST, PORT), DevLANRequestHandler)

    print("====================================================")
    print(" GrapeGreen Lessons DEV / SANDBOX Server Running!")
    print(f" Local URL   : http://localhost:{PORT}")
    print(f" LAN URL     : http://{lan_ip}:{PORT}")
    print(f" API Route   : http://{lan_ip}:{PORT}/api/records")
    print(f" Data File   : {DATA_FILE} (Isolated Dev Sandbox)")
    print(" Encryption  : AES-256-GCM (Password + All API Data)")
    print(f" Sample Token: {sample_auth_token}")
    print(f" Bot Rule    : Blocks bots unless UA is '{ALLOWED_BOT_NAME}'")
    print(" HTML Rule   : Escapes HTML unless password is provided")
    print("====================================================")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down DevLAN sandbox server...")
    finally:
        server.server_close()


