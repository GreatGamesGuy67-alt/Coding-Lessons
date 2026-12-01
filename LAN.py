"""
Zero-dependency Python LAN Web & REST API Server.
Supports GET, POST, PATCH, and DELETE requests over your local network (0.0.0.0),
plus CORS headers for cross-origin browser requests.
"""

import json
import os
import socket
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "0.0.0.0"  # Bind to all network interfaces so LAN devices can connect
PORT = 8000
DATA_FILE = "student_pdfs.json"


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


def load_data() -> dict:
    """Load JSON storage from disk or initialize a default structure."""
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
    active_records = [r for r in data.get("records", []) if r.get("student")]
    data["total_records"] = len(active_records)
    data["last_upload"] = int(time.time() * 1000)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class LANRequestHandler(SimpleHTTPRequestHandler):
    """HTTP handler supporting static files plus GET, POST, PATCH, and DELETE API routes."""

    def _send_cors_headers(self) -> None:
        """Allow requests from other devices/ports on your LAN."""
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _send_json(self, status_code: int, payload: dict) -> None:
        """Helper to send a formatted JSON response."""
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict | None:
        """Safely parse incoming JSON request bodies."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                return {}
            raw_body = self.rfile.read(content_length).decode("utf-8")
            return json.loads(raw_body)
        except (ValueError, json.JSONDecodeError):
            return None

    # --- Preflight CORS Support ---
    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    # --- GET Requests ---
    def do_GET(self) -> None:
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

        # Fall back to serving static HTML/CSS/JS files from the current folder
        super().do_GET()

    # --- POST Requests (Create a new record) ---
    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        body = self._read_json_body()
        if body is None or not body.get("student"):
            self._send_json(400, {"error": "Invalid JSON or missing 'student' field."})
            return

        try:
            data = load_data()
            new_record = {
                "student": body["student"],
                "pdf": body.get("pdf", f"validated_pdf/{body['student']}.pdf"),
                "date_earned": body.get("date_earned", time.strftime("%Y-%m-%d")),
                "type_pdf": body.get("type_pdf", "beginner")
            }

            # Fill the first null placeholder slot if one exists; otherwise append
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

    # --- PATCH Requests (Partially update an existing student record) ---
    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/records":
            self._send_json(404, {"error": "Endpoint not found. Use /api/records"})
            return

        body = self._read_json_body()
        if body is None or not body.get("student"):
            self._send_json(400, {"error": "Invalid JSON or missing 'student' identifier."})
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

    # --- DELETE Requests (Remove a student record) ---
    def do_DELETE(self) -> None:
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


if __name__ == "__main__":
    lan_ip = get_lan_ip()
    server = ThreadingHTTPServer((HOST, PORT), LANRequestHandler)
    print("====================================================")
    print(" GrapeGreen Lessons LAN Server Running!")
    print(f" Local URL : http://localhost:{PORT}")
    print(f" LAN URL   : http://{lan_ip}:{PORT}")
    print(f" API Route : http://{lan_ip}:{PORT}/api/records")
    print(" Methods   : GET, POST, PATCH, DELETE")
    print(" Press Ctrl+C to stop.")
    print("====================================================")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down LAN server...")
        server.server_close()
