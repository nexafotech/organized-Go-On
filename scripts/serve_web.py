"""
High-Performance Production Web Gateway Server for Go-On Flutter Web & Backend.
Features:
- In-memory GZIP pre-compression for JS, WASM, CSS, JSON, HTML (70-75% smaller transfer size)
- HTTP ETag and 304 Not Modified cache validation
- High-performance multi-threaded request processing (ThreadingMixIn)
- Intelligent Cache-Control: immutable browser caching for static assets, no-cache for index.html/API
- Reverse proxy to FastAPI backend on port 8000
- Direct streaming download route for Android APK (/download-apk)
"""
import os
import sys
import gzip
import time
import json
import mimetypes
import http.server
import socketserver
import urllib.request
import urllib.error

HOST = "0.0.0.0"
PORT = 3000
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEB_DIR = os.path.join(PROJECT_ROOT, "mobile", "build", "web")
DIST_APK = os.path.join(PROJECT_ROOT, "dist", "go-On-latest.apk")
if not os.path.exists(DIST_APK):
    DIST_APK = os.path.join(PROJECT_ROOT, "release", "app-release.apk")

mimetypes.init()
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/json", ".json")
mimetypes.add_type("image/png", ".png")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("image/jpeg", ".jpg")
mimetypes.add_type("image/jpeg", ".jpeg")
mimetypes.add_type("image/x-icon", ".ico")
mimetypes.add_type("text/html", ".html")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("application/vnd.android.package-archive", ".apk")

# In-memory gzip cache for static assets: (path, mtime) -> (compressed_bytes, etag)
GZIP_CACHE = {}
COMPRESSIBLE_EXTS = {".js", ".wasm", ".html", ".css", ".json", ".svg", ".map", ".xml"}

def get_compressed_asset(file_path):
    try:
        st = os.stat(file_path)
        mtime = st.st_mtime
        cache_key = (file_path, mtime)
        if cache_key in GZIP_CACHE:
            return GZIP_CACHE[cache_key]

        with open(file_path, "rb") as f:
            raw = f.read()

        gz = gzip.compress(raw, compresslevel=6)
        etag = f'"{int(mtime):x}-{st.st_size:x}"'
        entry = (gz, len(raw), etag)
        GZIP_CACHE[cache_key] = entry
        return entry
    except Exception:
        return None

class FastFlutterWebHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _is_proxy_path(self):
        p = self.path.split("?")[0]
        return (
            p.startswith("/api/") or
            p == "/health" or
            p.startswith("/health/") or
            p == "/docs" or
            p.startswith("/docs/") or
            p == "/openapi.json" or
            p == "/admin" or
            p.startswith("/admin/") or
            p.startswith("/static/") or
            p.startswith("/assets/avatars/") or
            p.startswith("/assets/assets/avatars/")
        )

    def _proxy_request(self, method):
        backend_url = f"http://127.0.0.1:8000{self.path}"
        transfer_encoding = self.headers.get("Transfer-Encoding", "").lower()
        if "chunked" in transfer_encoding:
            chunks = []
            while True:
                line = self.rfile.readline()
                if not line:
                    break
                chunk_len_str = line.strip().split(b";")[0]
                if not chunk_len_str:
                    continue
                try:
                    chunk_len = int(chunk_len_str, 16)
                except ValueError:
                    break
                if chunk_len == 0:
                    self.rfile.readline()
                    break
                chunks.append(self.rfile.read(chunk_len))
                self.rfile.readline()
            body = b"".join(chunks)
        else:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length) if content_length > 0 else None

        headers = {}
        for k, v in self.headers.items():
            if k.lower() not in ("host", "content-length", "connection", "accept-encoding"):
                headers[k] = v
        headers["Host"] = "127.0.0.1:8000"
        headers["Connection"] = "close"

        try:
            req = urllib.request.Request(backend_url, data=body, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=120) as resp:
                resp_status = resp.status
                resp_headers = resp.headers
                resp_body = resp.read()
        except urllib.error.HTTPError as e:
            resp_status = e.code
            resp_headers = e.headers
            resp_body = e.read()
        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                self.wfile.write(json.dumps({"detail": f"Backend Gateway Error: {str(e)}"}).encode())
                self.wfile.flush()
            except Exception:
                pass
            return

        self.send_response(resp_status)
        has_cors_origin = False
        for k, v in resp_headers.items():
            if k.lower() == "access-control-allow-origin":
                has_cors_origin = True
            if k.lower() not in ("content-length", "transfer-encoding", "connection"):
                self.send_header(k, v)
        if not has_cors_origin:
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(resp_body)))
        self.end_headers()
        if method != "HEAD":
            try:
                self.wfile.write(resp_body)
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def _serve_apk(self):
        """Direct streaming download of the release APK."""
        if not os.path.exists(DIST_APK):
            self.send_error(404, "Release APK file not found on server.")
            return

        file_size = os.path.getsize(DIST_APK)
        filename = "go-On-latest.apk"
        range_header = self.headers.get("Range")

        start = 0
        end = file_size - 1
        status_code = 200

        if range_header and range_header.startswith("bytes="):
            try:
                ranges = range_header.replace("bytes=", "").split("-")
                start = int(ranges[0]) if ranges[0] else 0
                if len(ranges) > 1 and ranges[1]:
                    end = int(ranges[1])
                status_code = 206
            except ValueError:
                pass

        content_len = end - start + 1
        self.send_response(status_code)
        self.send_header("Content-Type", "application/vnd.android.package-archive")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        if status_code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
        self.send_header("Content-Length", str(content_len))
        self.end_headers()

        if self.command == "HEAD":
            return

        try:
            with open(DIST_APK, "rb") as f:
                f.seek(start)
                remaining = content_len
                while remaining > 0:
                    chunk_size = min(remaining, 65536)
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _serve_static_file(self, req_path):
        clean_path = req_path.split("?")[0].lstrip("/")
        if not clean_path or clean_path == "/":
            clean_path = "index.html"

        file_path = os.path.normpath(os.path.join(WEB_DIR, clean_path))
        if not file_path.startswith(WEB_DIR):
            self.send_error(403, "Access Denied")
            return

        if not os.path.exists(file_path) or os.path.isdir(file_path):
            # SPA Fallback for client routing
            file_path = os.path.join(WEB_DIR, "index.html")

        if not os.path.exists(file_path):
            self.send_error(404, "File Not Found")
            return

        ext = os.path.splitext(file_path)[1].lower()
        mime_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        st = os.stat(file_path)
        etag = f'"{int(st.st_mtime):x}-{st.st_size:x}"'

        # Check If-None-Match for instantaneous 304 Not Modified
        client_etag = self.headers.get("If-None-Match")
        if client_etag:
            c_tag = client_etag.strip().removeprefix("W/").strip('"')
            s_tag = etag.strip().removeprefix("W/").strip('"')
            if c_tag == s_tag or client_etag.strip() == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Access-Control-Allow-Origin", "*")
                if ext in (".js", ".wasm", ".png", ".jpg", ".jpeg", ".webp", ".woff2", ".ttf"):
                    self.send_header("Cache-Control", "public, max-age=604800, immutable")
                else:
                    self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                return

        accept_encoding = self.headers.get("Accept-Encoding", "").lower()
        can_gzip = ("gzip" in accept_encoding) and (ext in COMPRESSIBLE_EXTS)

        if can_gzip:
            asset = get_compressed_asset(file_path)
            if asset:
                gz_bytes, raw_len, _ = asset
                self.send_response(200)
                self.send_header("Content-Type", mime_type)
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
                self.send_header("ETag", etag)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
                if ext in (".js", ".wasm", ".css", ".png", ".jpg", ".woff2", ".ttf"):
                    self.send_header("Cache-Control", "public, max-age=604800, immutable")
                else:
                    self.send_header("Cache-Control", "no-cache, must-revalidate")
                self.send_header("Content-Length", str(len(gz_bytes)))
                self.end_headers()
                if self.command != "HEAD":
                    try:
                        self.wfile.write(gz_bytes)
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        pass
                return

        # Raw uncompressed serving
        self.send_response(200)
        self.send_header("Content-Type", mime_type)
        self.send_header("ETag", etag)
        self.send_header("Access-Control-Allow-Origin", "*")
        if ext in (".png", ".jpg", ".jpeg", ".webp", ".woff2", ".ttf", ".wasm", ".js"):
            self.send_header("Cache-Control", "public, max-age=604800, immutable")
        else:
            self.send_header("Cache-Control", "no-cache, must-revalidate")
        self.send_header("Content-Length", str(st.st_size))
        self.end_headers()

        if self.command != "HEAD":
            try:
                with open(file_path, "rb") as f:
                    while chunk := f.read(65536):
                        self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_HEAD(self):
        if self._is_proxy_path():
            return self._proxy_request("HEAD")
        if self.path in ("/download-apk", "/download", "/app.apk", "/go-on.apk"):
            return self._serve_apk()
        return self._serve_static_file(self.path)

    def do_GET(self):
        if self.path in ("/download-apk", "/download", "/app.apk", "/go-on.apk"):
            return self._serve_apk()
        if self._is_proxy_path():
            return self._proxy_request("GET")
        return self._serve_static_file(self.path)

    def do_POST(self):
        if self._is_proxy_path():
            return self._proxy_request("POST")
        self.send_error(404, "Not Found")

    def do_PUT(self):
        if self._is_proxy_path():
            return self._proxy_request("PUT")
        self.send_error(404, "Not Found")

    def do_DELETE(self):
        if self._is_proxy_path():
            return self._proxy_request("DELETE")
        self.send_error(404, "Not Found")

    def do_PATCH(self):
        if self._is_proxy_path():
            return self._proxy_request("PATCH")
        self.send_error(404, "Not Found")

    def log_message(self, format, *args):
        # Concise logging
        try:
            sys.stdout.write(f"[Web 3000] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()
        except Exception:
            pass

class FastThreadingServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

def prewarm_cache():
    """Pre-compress primary Flutter assets on startup into RAM."""
    print("Pre-warming in-memory GZIP asset cache...")
    count = 0
    total_saved = 0
    for root, _, files in os.walk(WEB_DIR):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in COMPRESSIBLE_EXTS:
                full_p = os.path.join(root, f)
                res = get_compressed_asset(full_p)
                if res:
                    gz_bytes, raw_len, _ = res
                    count += 1
                    total_saved += (raw_len - len(gz_bytes))
    print(f"Cached {count} static files in RAM. Saved {total_saved / (1024 * 1024):.2f} MB of transfer bandwidth!")

def run():
    print("=" * 60)
    print("  Go-On High-Performance Web Gateway Server (Port 3000)")
    print(f"  Serving: {WEB_DIR}")
    print(f"  URL:  http://localhost:{PORT} and http://127.0.0.1:{PORT}")
    print("=" * 60)
    prewarm_cache()
    sys.stdout.flush()

    with FastThreadingServer((HOST, PORT), FastFlutterWebHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down web server...")
            httpd.shutdown()

if __name__ == "__main__":
    run()
