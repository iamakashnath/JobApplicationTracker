#!/usr/bin/env python3
"""
Simple HTTP server that:
- Serves compare_excel.html at /
- Exposes GET /api/balances/<entity> which uses ArkmClient from arkm_client.py
- Handles CORS for local development
"""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from arkm_client import ArkmClient

PORT = 8080
client = ArkmClient()


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, path):
        try:
            with open(path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self._send_error(404, "File not found")

    def _send_error(self, code, msg):
        body = json.dumps({"error": msg}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path.startswith("/api/balances/"):
            entity = path.split("/api/balances/")[-1]
            if not entity:
                self._send_error(400, "Missing entity name")
                return
            try:
                data = client.balances(entity)
                # Extract only the "balances" field
                balances = data.get("balances", data)
                self._send_json(balances)
            except Exception as e:
                self._send_error(502, f"Arkham API error: {e}")
            return

        if path == "" or path == "/":
            self._send_html("compare_excel.html")
            return

        self._send_error(404, "Not found")

    def log_message(self, format, *args):
        print(f"[server] {args[0]} {args[1]} {args[2]}")


def main():
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"🚀 Server running at http://localhost:{PORT}")
    print(f"   API:  http://localhost:{PORT}/api/balances/<entity>")
    print(f"   HTML: http://localhost:{PORT}/")
    print("   Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()

