"""
Extracts raw text from PDF/TXT resumes and pulls out a basic
structured skeleton (skills / education / experience) using
lightweight keyword + regex heuristics.

This runs with zero external services, so the app works even
before an LLM API key is configured. The LLM (see matcher.py) is
used later for the *semantic* scoring step, not for this extraction
step, keeping the pipeline cheap and fast.
"""
import re
import pdfplumber

# A small seed skill vocabulary. Extend this list as needed -
# in a real system you'd load this from a maintained skills taxonomy.
SKILL_VOCAB = [
    "python", "java", "javascript", "typescript", "c++", "c#", "sql", "nosql",
    "react", "angular", "vue", "node.js", "express", "fastapi", "django", "flask",
    "spring boot", "docker", "kubernetes", "aws", "azure", "gcp", "git",
    "machine learning", "deep learning", "nlp", "pandas", "numpy", "pytorch",
    "tensorflow", "rest api", "graphql", "mongodb", "postgresql", "mysql",
    "html", "css", "linux", "ci/cd", "microservices", "data structures",
    "algorithms", "communication", "leadership", "agile", "scrum",
]

EDU_KEYWORDS = ["b.tech", "m.tech", "bachelor", "master", "b.e", "m.e", "phd",
                "bsc", "msc", "mba", "diploma", "university", "college", "institute"]

EXP_LINE_PATTERN = re.compile(
    r"(\d+\.?\d*)\s*\+?\s*(years?|yrs?)\s*(of)?\s*experience", re.IGNORECASE
)


def extract_text(file_path: str, filename: str) -> str:
    if filename.lower().endswith(".pdf"):
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text_parts.append(page.extract_text() or "")
        return "\n".join(text_parts)
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()


def extract_skills(text: str):
    text_lower = text.lower()
    found = [s for s in SKILL_VOCAB if s in text_lower]
    return sorted(set(found))


def extract_education(text: str):
    lines = text.split("\n")
    hits = []
    for line in lines:
        low = line.lower()
        if any(k in low for k in EDU_KEYWORDS):
            hits.append(line.strip())
    return hits[:5]


def extract_experience(text: str):
    matches = EXP_LINE_PATTERN.findall(text)
    experience_mentions = [f"{m[0]} years" for m in matches]
    # also grab lines that look like job titles/company with dates
    date_range_pattern = re.compile(
        r"(20\d{2}|19\d{2})\s*[-–to]+\s*(20\d{2}|present|current)", re.IGNORECASE
    )
    lines = text.split("\n")
    role_lines = [l.strip() for l in lines if date_range_pattern.search(l)]
    return list(dict.fromkeys(experience_mentions + role_lines))[:8]


def guess_name(text: str, fallback: str) -> str:
    # Heuristic: first non-empty line that isn't obviously a header/contact line
    for line in text.split("\n"):
        clean = line.strip()
        if not clean:
            continue
        if "@" in clean or any(ch.isdigit() for ch in clean):
            continue
        if len(clean.split()) <= 5:
            return clean
        break
    return fallback


def parse_resume(file_path: str, filename: str) -> dict:
    text = extract_text(file_path, filename)
    return {
        "name": guess_name(text, filename),
        "raw_text": text,
        "skills": extract_skills(text),
        "education": extract_education(text),
        "experience": extract_experience(text),
    }
