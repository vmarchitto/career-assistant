"""Local web UI for the career assistant. Run: python app.py, then open http://127.0.0.1:8000"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from resume_guardrails import MAX_FILE_SIZE, MINES_MAJORS, extract_safe_resume_profile
from retrieval_engine import CareerAssistantRetriever

HOST, PORT = "127.0.0.1", int(os.environ.get("PORT", 8000))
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
                if not isinstance(data, dict):
                    raise ValueError("Request must be a JSON object.")
                major, skills, interests = data.get("major"), data.get("skills"), data.get("interests")
                limit = data.get("limit", 3)
                result = generate_recommendations(
                    student_major=major, skills=skills, interests=interests, limit=limit
                ).model_dump()

                # Re-run the same (validated, deterministic) lookup to attach
                # employer details the LLM output doesn't carry
                companies = CareerAssistantRetriever().search_companies(
                    student_major=major, limit=limit, keywords=skills + interests
                )
                details = {c.get("company_name"): c for c in companies}
                for rec in result["recommendations"]:
                    company = details.get(rec["company_name"], {})
                    for field in ("industry", "location", "company_type_size", "website"):
                        rec[field] = company.get(field)
                return self._send(200, result)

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
