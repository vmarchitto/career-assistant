
from resume_guardrails import MINES_MAJORS, detect_mines_major

passed = 0
failed = 0


def check(name, resume_text, expected):
    global passed, failed

    actual = detect_mines_major(resume_text)

    if actual == expected:
        print(f"PASS: {name}")
        passed += 1
    else:
        print(f"FAIL: {name}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")
        failed += 1


# TEST 1: All 21 Mines majors
assert len(MINES_MAJORS) == 21

for major in MINES_MAJORS:
    resume = (
        "Education\n"
        f"Bachelor of Science in {major}\n"
        "Skills: Python, Data Analysis"
    )

    check(major, resume, major)


# TEST 2: Ambiguous double major
check(
    "Two majors",
    "Education\nDouble major in Chemistry and Biochemistry",
    None
)


# TEST 3: Missing major
check(
    "No identifiable major",
    "Education\nBachelor of Science\nSkills: Python",
    None
)


# TEST 4: QBE abbreviation
check(
    "QBE abbreviation",
    "Education\nB.S. in QBE",
    "Quantitative Biosciences and Engineering"
)


# TEST 5: Unrelated technical experience
check(
    "Software experience is not a CS degree",
    "Education\nB.S. Mechanical Engineering\n"
    "Experience: Software development",
    "Mechanical Engineering"
)


# TEST 6: Misleading skills section
check(
    "Computer Science mentioned only as a skill",
    "Education\nB.S. Mechanical Engineering\n"
    "Skills: Computer Science, Python",
    "Mechanical Engineering"
)


# TEST 7: Recognized major from another university
check(
    "Student from another university",
    "Education\nUniversity of Colorado Boulder\n"
    "B.S. Mechanical Engineering\nSkills\nPython",
    "Mechanical Engineering"
)

# TEST 8: Unsupported major
check(
    "Unsupported academic major",
    "Education\nB.S. Philosophy\nSkills\nWriting",
    None
)

# TEST 9: Multiple separate degrees
check(
    "Two different degrees",
    "Education\nB.S. Chemistry\nB.S. Biochemistry\n"
    "Skills\nLaboratory research",
    None
)

# TEST 10: University mentioned in work experience
check(
    "University in work experience",
    "Education\nB.S. Mechanical Engineering\n"
    "Experience\nComputer Science tutor at State University",
    "Mechanical Engineering"
)

print(f"\nTOTAL: {passed} passed, {failed} failed")

if failed:
    raise AssertionError(f"{failed} major-detection tests failed")



