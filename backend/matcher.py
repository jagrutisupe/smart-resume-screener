"""
Computes a fit score (1-10) + justification for a resume against a
job description.

Three modes, checked in this order:
  1. Claude (ANTHROPIC_API_KEY set) - paid, no free tier.
  2. Gemini (GEMINI_API_KEY set) - Google AI Studio, free tier,
     no credit card required. Good default for coursework/demos.
  3. Fallback heuristic - zero setup, keyword-overlap scoring.
     Swap in either key any time; no other code changes needed.
"""
import os
import re

LLM_PROMPT_TEMPLATE = """Compare the following resume with this job description and rate fit on 1-10 with justification.

Resume:
{resume_text}

Job Description:
{jd_text}

Respond ONLY in this exact JSON format, nothing else:
{{"score": <integer 1-10>, "justification": "<2-3 sentence explanation>"}}
"""


def _claude_available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _gemini_available() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def _extract_json(text: str) -> dict:
    import json
    text = text.strip()
    text = re.sub(r"^```json|```$", "", text).strip()
    return json.loads(text)


def _score_with_claude(resume_text: str, jd_text: str) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    prompt = LLM_PROMPT_TEMPLATE.format(resume_text=resume_text[:6000], jd_text=jd_text[:3000])
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    data = _extract_json(response.content[0].text)
    return {"score": float(data["score"]), "justification": data["justification"]}


def _score_with_gemini(resume_text: str, jd_text: str) -> dict:
    import google.generativeai as genai

    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    model = genai.GenerativeModel("gemini-flash-latest")
    prompt = LLM_PROMPT_TEMPLATE.format(resume_text=resume_text[:6000], jd_text=jd_text[:3000])
    response = model.generate_content(prompt)
    data = _extract_json(response.text)
    return {"score": float(data["score"]), "justification": data["justification"]}


def _score_with_heuristic(resume_skills: list, jd_text: str) -> dict:
    """
    Fallback: score = fraction of JD keywords (from our skill vocab)
    that also appear in the resume's extracted skills, scaled to 1-10.
    """
    from resume_parser import SKILL_VOCAB

    jd_lower = jd_text.lower()
    jd_skills = [s for s in SKILL_VOCAB if s in jd_lower]
    if not jd_skills:
        return {"score": 5.0, "justification": "No recognizable skill keywords found in the job description to compare against; neutral score assigned."}

    overlap = set(jd_skills) & set(resume_skills)
    ratio = len(overlap) / len(jd_skills)
    score = round(1 + ratio * 9, 1)  # map 0..1 -> 1..10

    if overlap:
        justification = (
            f"Matched {len(overlap)}/{len(jd_skills)} required skills "
            f"({', '.join(sorted(overlap))}). This is a keyword-overlap "
            f"estimate — connect an LLM API key for deeper semantic scoring."
        )
    else:
        justification = (
            "No overlapping skill keywords found between resume and job "
            "description. This is a keyword-overlap estimate — connect an "
            "LLM API key for deeper semantic scoring."
        )
    return {"score": score, "justification": justification}


def score_resume(resume_text: str, resume_skills: list, jd_text: str) -> dict:
    if _claude_available():
        try:
            return _score_with_claude(resume_text, jd_text)
        except Exception as e:
            fallback = _score_with_heuristic(resume_skills, jd_text)
            fallback["justification"] += f" (Claude call failed: {e}; used fallback.)"
            return fallback

    if _gemini_available():
        try:
            return _score_with_gemini(resume_text, jd_text)
        except Exception as e:
            fallback = _score_with_heuristic(resume_skills, jd_text)
            fallback["justification"] += f" (Gemini call failed: {e}; used fallback.)"
            return fallback

    return _score_with_heuristic(resume_skills, jd_text)
