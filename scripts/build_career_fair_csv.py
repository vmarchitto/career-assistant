"""
Build data/career_fair_fall_2026.csv from the spreadsheets in data/Career Fair Prep/.

One row per organization per day: booth, whether they're there in person,
what kind of organization it is, CS job listings found for that booth,
and industry/website from the app's employer database when the name matches.

Run from the repo root: python scripts/build_career_fair_csv.py  (needs openpyxl)
"""

import csv
import json
import re
from pathlib import Path

PREP = Path("data/Career Fair Prep")
OUTPUT = Path("data/career_fair_fall_2026.csv")

DAYS = {
    1: {
        "employers": "Day 1/Fall 2026 Career Days Day 1 - Earth, Energy, Environment (EEE) - All Employers.xlsx",
        "cs_filtered": "Day 1/Fall 2026 Career Days Day 1 Computer Science Filtered.xlsx",
        "listings": "Day 1/Career Fair Day 1 - CS Job Listings with Scores.xlsx",
    },
    2: {
        "employers": "Day 2/Fall 2026 Career Days Day 2 - Earth, Energy, Environment (EEE) + Futures and Frontiers - All Employers.xlsx",
        "cs_filtered": "Day 2/Fall 2026 Career Days Day 2 - Computer Science Filtered.xlsx",
        "listings": "Day 2/Career Fair Day 2 - CS Job Listings with Scores.xlsx",
    },
}
TRACKS = {1: "Earth, Energy, Environment (EEE)", 2: "EEE + Futures and Frontiers"}


def rows(path, sheet=0):
    import openpyxl  # here so the app can import org_key without openpyxl

    workbook = openpyxl.load_workbook(PREP / path, read_only=True, data_only=True)
    ws = workbook.worksheets[sheet]
    data = [r for r in ws.iter_rows(values_only=True) if any(c not in (None, "") for c in r)]
    header = [str(h).strip() for h in data[0]]
    return [dict(zip(header, r)) for r in data[1:]]


def clean(value):
    return " ".join(str(value or "").split())


def norm_name(name):
    name = re.sub(r"[^a-z0-9 ]", " ", str(name).lower())
    name = re.sub(r"\b(inc|llc|ltd|co|corp|corporation|company|the|lp|pllc|pc)\b", " ", name)
    return " ".join(name.split())


def org_key(name):
    """Company identity across days: "Chevron - IT" and "Chevron" are the same company."""
    return norm_name(str(name).split(" - ")[0])


def booth_key(booth):
    return frozenset(b.strip() for b in str(booth).split(","))


def attendance(booth):
    if booth.startswith("Resume Drop"):
        return "Resume drop only (no one at a booth)"
    if booth.startswith("Roaming Recruiter"):
        return "Roaming recruiter (no fixed booth)"
    return "In person at booth"


def booth_area(booth):
    match = re.match(r"^([A-Z]+)\d", booth)
    return match.group(1) if match else ""


def org_type(name):
    if re.search(r"admissions|teach@mines", name, re.IGNORECASE):
        return "Mines office (not an employer)"
    if re.search(r"universit|pratt school", name, re.IGNORECASE):
        return "Graduate school recruiting"
    return "Employer"


def booth_sort(row):
    booth = row["booth"]
    number = re.search(r"\d+", booth)
    group = 0 if row["attendance"].startswith("In person") else 1
    return (row["day"], group, booth_area(booth), int(number.group()) if number else 0, booth)


def build():
    database = {
        norm_name(c["company_name"]): c
        for c in json.loads(Path("data/companies_with_websites.json").read_text(encoding="utf-8"))
    }
    names_by_day = {
        day: {org_key(r["Name"]) for r in rows(files["employers"])} for day, files in DAYS.items()
    }

    output = []
    for day, files in DAYS.items():
        cs_booths = {booth_key(r["Booth"]) for r in rows(files["cs_filtered"])}

        listings = {}
        for listing in rows(files["listings"]):
            if str(listing["Score (1-10)"]).strip().isdigit():  # "N/A" rows are "no openings" notes
                listings.setdefault(booth_key(listing["Booth"]), []).append(listing)

        for employer in rows(files["employers"]):
            booth, name = clean(employer["Booth"]), clean(employer["Name"])
            found = listings.get(booth_key(booth), [])
            best = max(found, key=lambda l: int(l["Score (1-10)"]), default=None)
            match = database.get(norm_name(name), {})
            other_day = 2 if day == 1 else 1

            output.append({
                "day": day,
                "track": TRACKS[day],
                "booth": booth,
                "booth_area": booth_area(booth),
                "attendance": attendance(booth),
                "organization": name,
                "organization_type": org_type(name),
                "attending_both_days": "Yes" if org_key(name) in names_by_day[other_day] else "No",
                "on_cs_filtered_list": "Yes" if booth_key(booth) in cs_booths else "No",
                "cs_listings_found": len(found),
                "cs_internships_found": sum("intern" in clean(l["Job Type"]).lower() for l in found),
                "top_cs_listing": clean(best["Job Title"]) if best else "",
                "top_cs_listing_type": clean(best["Job Type"]) if best else "",
                "top_cs_listing_score": best["Score (1-10)"] if best else "",
                "top_cs_listing_url": clean(best["Listing URL"]) if best else "",
                "industry": "" if match.get("industry") == "Unknown" else match.get("industry", ""),
                "website": match.get("website") or "",
                "overview": clean(employer["Overview"])[:300],
            })

    output.sort(key=booth_sort)
    with OUTPUT.open("w", newline="", encoding="utf-8-sig") as file:  # -sig: accents show in Excel
        writer = csv.DictWriter(file, fieldnames=output[0].keys())
        writer.writeheader()
        writer.writerows(output)
    return output


if __name__ == "__main__":
    result = build()
    print(f"Wrote {len(result)} rows to {OUTPUT}")
