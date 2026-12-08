# Career Fair Assistant

A local web app that helps Colorado School of Mines students prepare for the career fair. A student uploads a resume (or types in their profile), and the app recommends career fair employers that fit them, explains why, and suggests questions to ask each recruiter.

## What it does

1. **Builds a profile from your resume.** Upload a PDF and the app extracts your major, degree, graduation year, skills, interests, suggested target roles, and short summaries of your experience and projects. Everything is filled into an editable form so you can review it before searching.
2. **Finds matching employers.** It searches the career fair employer list (about 5,300 companies) for employers that hire your major, and ranks them by how well their industry matches your skills and interests.
3. **Prepares you for each booth.** For each employer, an LLM gives a fit level (strong, possible, stretch), a two-sentence **intro** you can say to that recruiter, the **skills to highlight** (only from your own list), reasons that reference your actual experience, any documented skill gaps, and at least two recruiter questions tailored to internship or full-time searches.
4. **Points you to open roles.** Each employer card shows the industry, location, company size and website, plus a "Find open roles" link that searches for current openings at that company.
5. **Prints a cheat sheet.** "Print / Save as PDF" produces a clean printout of your employers, intros and questions to bring to the fair.

## Quick start

Requires **Python 3.10 or newer** and an OpenAI API key.

```bash
pip install -r requirements.txt
echo 'OPENAI_API_KEY=sk-...' > .env      # your key; .env is git-ignored
python app.py
```

Then open **http://127.0.0.1:8000**. If port 8000 is taken, run `PORT=8001 python app.py` and open http://127.0.0.1:8001.

The server only accepts connections from your own computer. Stop it with `Ctrl+C`.

## Using the app

1. **Resume (optional):** choose a PDF (text-based, up to 2 MB and 5 pages). After a few seconds, the form fills in. If the AI is unavailable, the app falls back to a simpler local parser that finds only your major and skills.
2. **Review the form:**
   - **Major:** pick a Mines major from the suggestions or type another.
   - **Skills / Interests:** comma separated.
   - **Target role:** used to tailor results and the "Find open roles" search.
   - **Experience & projects:** one item per line (max 10). The recommendations cite these.
   - **Position type:** Any, Internship or Full-time.
   - **Number of employers:** 1–5.
   - **Only employers at the career fair** (on by default): limits results to employers someone will meet at a booth at Fall 2026 Career Days. Resume-drop-only employers are left out. Turn it off to search all ~5,300 employers.
3. Click **Find employers**. Results take a few seconds; repeating the exact same search (or re-uploading the same resume) is instant because results are cached until the server restarts.
4. Click **Print / Save as PDF** for a printable cheat sheet.

A fictional demo resume with experience and projects is in `tests/demo_resume.pdf`.

## Privacy and safety

- Uploaded PDFs are read in memory and never saved to disk.
- Before resume text is sent to OpenAI, the name line, email addresses, phone numbers, links (LinkedIn, GitHub, websites) and street addresses are removed. Requests are sent with `store=False`.
  - Limitation: the name is assumed to be the first line of the resume. A resume that starts with something else (for example "RESUME") may leak the name.
- All inputs are checked for type, size and blank values, and screened for common prompt-injection phrases. Employer records are screened too.
- LLM output must follow a fixed schema, and any response that invents, drops or duplicates an employer is retried once, then rejected. Highlighted skills are filtered to the ones the student listed.
- Each API call's token usage and estimated cost are logged to `usage_logs/api_usage.csv` (git-ignored).

## How it works

```
resume PDF ──> resume_guardrails.py (validate, extract text, remove contact info)
           ──> llm_handler.build_resume_profile ──> editable profile in the UI

profile ──> validation.py (input checks)
        ──> retrieval_engine.py (employers for the major, ranked by skills/interests)
        ──> llm_handler.generate_recommendations (fit, reasons, gaps, questions)
        ──> validation.py (output checks) ──> results in the UI
```

- **Major mapping:** official Mines majors are mapped to the data's categories. For example, Petroleum Engineering searches Energy Systems, Geological Engineering and Chemical Engineering employers (`MAJOR_ALIASES` in `retrieval_engine.py`).
- **Ranking:** employers whose industry or name contains words from your skills and interests come first, then employers with a known size and website. Remaining ties are mixed per major, so results aren't just the alphabetically first companies.
- **Model:** set in `llm_handler.py` (`model="gpt-6-luna"`).

## Repo layout

```
app.py, index.html      Web UI: local server and main page
fair.html               Career fair attendance page (/fair)
llm_handler.py          LLM calls: resume profile and employer recommendations
retrieval_engine.py     Finds and ranks employers for a student
resume_guardrails.py    Safe PDF reading, major detection, contact-info removal
resume_sort.py          Resume skill extraction (keyword list)
validation.py           Input/output checks and prompt-injection screens
requirements.txt        Python dependencies
data/                   Employer data and career_fair_fall_2026.csv
  by_major/, by_industry/, by_scale/   Employers partitioned for fast lookup
  manifest.json                        Index of partition files and counts
  extracted_companies.json             Companies parsed from the career fair PDF
  companies_with_websites.json         Same, with websites added
scripts/                One-time data pipeline (see below)
evaluation/             Evaluation scripts, test cases and saved results
tests/                  Standalone test scripts and a sample resume
```

## Running tests

Run everything **from the repo root** using `python -m`. Running a test file directly (`python tests/test_x.py`) will fail to import the app's modules.

```bash
# All tests
for f in tests/test_*.py; do python -m tests.$(basename $f .py) || echo "FAILED $f"; done

# One test
python -m tests.test_ranking
```

The tests replace the OpenAI client with a mock, so they make no API calls and cost nothing. They cover input validation, prompt injection (from students and from employer data), resume privacy, major detection, unsupported majors, retrieval and ranking.

## Running evaluations

Evaluation scripts read their test cases and write results inside `evaluation/`.

| Command | What it does | Calls the API? |
|---|---|---|
| `python -m evaluation.evaluate` | Unit checks of the validators | No |
| `python -m evaluation.evaluate_guardrails` | Invalid-input and security cases (E04, E05, E15–E20) | No (mocked) |
| `python -m evaluation.baseline` | Retrieval-only baseline without the LLM | No |
| `python -m evaluation.evaluate_app E01` | Mocked invalid-input cases plus one live recommendation case | **Yes** |
| `python -m evaluation.evaluate_batch E08 E09` | Previews a batch of cases; add `--run` to call the LLM | Only with `--run` |
| `python -m evaluation.summarize_evaluation` | Combines results into `evaluation_summary.csv` | No |
| `python -m evaluation.summarize_usage` | Summarizes token use and cost from evaluation runs | No |

Test cases are defined in `evaluation/evaluation_cases.json`.

## Rebuilding the employer data

You only need this if the career fair company list changes. Run from the repo root:

1. `python scripts/company_data.py`: parses the career fair PDF into `data/extracted_companies.json`. The PDF (`LLMProject_CompanyNames3.pdf`) is not in the repo; put it in the repo root first.
2. `python scripts/website.py`: looks up each company's website with DuckDuckGo and writes `data/companies_with_websites.json`. This is slow (one search per company) and needs the `ddgs` package.
3. `python scripts/preprocessing.py`: maps industries to majors and writes the partitions and `manifest.json` into `data/`.

Note: steps 1–3 overwrite the data in `data/`, including the placeholder locations and the fake-company removal described below.

## Career fair attendance (Fall 2026)

`data/career_fair_fall_2026.csv` lists every organization at the Fall 2026 Career Days, one row per organization per day (429 rows: 219 on Day 1, 210 on Day 2).

In the app:
- **Who's at the career fair →** (top of the main page, or http://127.0.0.1:8000/fair) shows the whole list as a searchable table, with filters for day, in-person only, employers only and booths with CS listings.
- Recommended employers that are attending show **"At the fair: Day X · Booth Y"** on their card and on the printed cheat sheet.
- **Only employers at the career fair** on the main form limits recommendations to the 308 attending employers that are in the app's database (in person or roaming). Fair employers not in that database (about a quarter) can't be recommended yet, because the app has no major mapping for them; they still appear on the fair page.

The CSV is built from the spreadsheets in `data/Career Fair Prep/` by `python scripts/build_career_fair_csv.py` (needs `openpyxl`). That folder contains personal research notes, so it is git-ignored and not in the repo; the CSV is committed so the app works without it.

| Column | Meaning |
|---|---|
| `day`, `track` | Day 1 (Earth, Energy, Environment) or Day 2 (EEE + Futures and Frontiers) |
| `booth`, `booth_area` | Booth number(s) and their letter prefix (L, U, LA, UA) |
| `attendance` | In person at a booth, resume drop only (no one there), or roaming recruiter |
| `organization`, `organization_type` | Name, and whether it's an employer, a Mines office or a graduate school |
| `attending_both_days` | Whether the organization is at the fair on both days |
| `on_cs_filtered_list` | Whether the university's Computer Science filter includes it |
| `cs_listings_found`, `cs_internships_found` | CS job listings found in pre-fair research (Sept 10, 2026), and how many are internships/co-ops |
| `top_cs_listing*` | Highest-scored listing for that booth: title, type, score (1-10) and URL |
| `industry`, `website` | From the app's employer database, when the name matches (about 76%) |
| `overview` | The organization's description, shortened |

Job listings were researched for CS roles only and may have closed since; scores reflect fit for one CS student's background.

## Data notes and limitations

- **Locations are placeholders.** The source PDF had no locations, so made-up cities (mostly in Colorado) were assigned, consistently per company. The only real locations are for the few companies where the PDF parser picked them up.
- **Two fake companies** in the source PDF ("Adamantium Industries (Fake)" and "Bogus Burgers") have been removed from the data.
- **No real job postings.** The data contains only company name, industry, size and website. The app can't list specific openings; "Find open roles" runs a web search instead. Because of this, skill gaps are usually empty: the model only reports gaps when employer requirements are documented.
- **Ranking is keyword-based** on industry and company name, the only descriptive fields available.
