"""Local web UI for the career assistant. Run: python app.py, then open http://127.0.0.1:8000"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from resume_guardrails import MAX_FILE_SIZE, MINES_MAJORS, extract_safe_resume_profile

HOST, PORT = "127.0.0.1", 8000
PAGE = (Path(__file__).parent / "index.html").read_bytes()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/majors":
            self._send(200, MINES_MAJORS)
        else:
            self._send(404, {"error": "Not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_FILE_SIZE:
            return self._send(413, {"error": "Request exceeds the 2 MB limit."})
        body = self.rfile.read(length)

        try:
            if self.path == "/api/resume":
                # PDF bytes are parsed in memory only; never written to disk
                return self._send(200, extract_safe_resume_profile(body))

            if self.path == "/api/recommend":
                # Imported lazily so the page still loads without an API key configured
                from llm_handler import generate_recommendations

                data = json.loads(body)
                result = generate_recommendations(
                    student_major=data.get("major"),
                    skills=data.get("skills"),
                    interests=data.get("interests"),
                    limit=data.get("limit", 3),
                )
                return self._send(200, result.model_dump())

            self._send(404, {"error": "Not found"})
        except (ValueError, json.JSONDecodeError) as error:
            self._send(400, {"error": str(error)})
        except RuntimeError as error:  # our own messages, e.g. missing API key
            self._send(500, {"error": str(error)})
        except Exception as error:
            self.log_error("Request failed: %r", error)
            self._send(500, {"error": "Something went wrong generating recommendations. Please try again."})


if __name__ == "__main__":
    print(f"Career assistant running at http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
