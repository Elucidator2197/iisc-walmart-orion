"""Serves this folder on http://127.0.0.1:8765/ (python serve.py [port]). Opening index.html by double-click works too; this is only for a local server."""
import http.server
import os
import socketserver
import sys

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
os.chdir(os.path.dirname(os.path.abspath(__file__)))
handler = http.server.SimpleHTTPRequestHandler
with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
    print(f"Orion Early Warning: http://127.0.0.1:{port}/   (Ctrl-C to stop)", flush=True)
    httpd.serve_forever()
