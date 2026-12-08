"""Local web UI for the career assistant. Run: python app.py, then open http://127.0.0.1:8000"""

import csv
import hashlib
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from resume_guardrails import MAX_FILE_SIZE, MINES_MAJORS, extract_safe_resume_profile
from retrieval_engine import CareerAssistantRetriever
from scripts.build_career_fair_csv import OUTPUT as FAIR_CSV, org_key

HOST, PORT = "127.0.0.1", int(os.environ.get("PORT", 8000))
ROOT = Path(__file__).parent
PAGE = (ROOT / "index.html").read_bytes()
FAIR_PAGE = (ROOT / "fair.html").read_bytes()

# Who is at the Fall 2026 career fair (built by scripts/build_career_fair_csv.py)
FAIR_FILE = ROOT / FAIR_CSV
FAIR = list(csv.DictReader(FAIR_FILE.open(encoding="utf-8-sig"))) if FAIR_FILE.exists() else []
FAIR_BY_ORG = {}
for row in FAIR:
    FAIR_BY_ORG.setdefault(org_key(row["organization"]), []).append(
        {k: row[k] for k in ("day", "booth", "attendance")}
    )

# Database employers someone will meet at the fair (in person or roaming, not resume drop only)
FAIR_IN_PERSON = {org_key(r["organization"]) for r in FAIR if not r["attendance"].startswith("Resume drop")}
FAIR_COMPANIES = {
    c["company_name"]
    for c in json.loads((ROOT / "data/companies_with_websites.json").read_text(encoding="utf-8"))
    if org_key(c["company_name"]) in FAIR_IN_PERSON
}

# Identical requests return instantly and cost nothing (handy for demos).
# ponytail: in-memory, cleared at 200 entries; lost on restart
CACHE = {}


def cached(key, compute):
    if key not in CACHE:
        if len(CACHE) >= 200:
            CACHE.clear()
        CACHE[key] = compute()
    return CACHE[key]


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
        elif self.path == "/fair":
            self._send(200, FAIR_PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/fair":
            self._send(200, FAIR)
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
                try:
                    from llm_handler import build_resume_profile

                    key = "resume:" + hashlib.sha256(body).hexdigest()
                    return self._send(200, cached(key, lambda: build_resume_profile(body)))
                except ValueError:
                    raise  # bad PDF: tell the student
                except Exception as error:
                    # AI unavailable: fall back to local keyword extraction
                    self.log_error("Resume AI failed, using local parser: %r", error)
                    local = extract_safe_resume_profile(body)
                    return self._send(200, {
                        "major": local["suggested_major"], "degree": None,
                        "graduation_year": None, "skills": local["detected_skills"],
                        "interests": [], "target_roles": [], "background": [],
                    })

            if self.path == "/api/recommend":
                # Imported lazily so the page still loads without an API key configured
                from llm_handler import generate_recommendations

                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError("Request must be a JSON object.")
                major, skills, interests = data.get("major"), data.get("skills"), data.get("interests")
                limit = data.get("limit", 3)
                background, job_type = data.get("background"), data.get("job_type")
                fair_only = data.get("fair_only", False)
                if not isinstance(fair_only, bool):
                    raise ValueError("fair_only must be true or false.")
                only = FAIR_COMPANIES if fair_only else None
                key = "recommend:" + json.dumps([major, skills, interests, limit, background, job_type, fair_only])
                result = cached(key, lambda: generate_recommendations(
                    student_major=major, skills=skills, interests=interests, limit=limit,
                    background=background, job_type=job_type, only_companies=only,
                ).model_dump())
                result = json.loads(json.dumps(result))  # copy: details are added below

                # Re-run the same (validated, deterministic) lookup to attach
                # employer details the LLM output doesn't carry
                companies = CareerAssistantRetriever().search_companies(
                    student_major=major, limit=limit, keywords=skills + interests,
                    only_companies=only,
                )
                details = {c.get("company_name"): c for c in companies}
                for rec in result["recommendations"]:
                    company = details.get(rec["company_name"], {})
                    for field in ("industry", "location", "company_type_size", "website"):
                        rec[field] = company.get(field)
                    rec["fair"] = FAIR_BY_ORG.get(org_key(rec["company_name"]), [])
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
