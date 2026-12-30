"""NLP preprocessing, tokenization, stop-word removal, keyword extraction, and resume scoring."""

from __future__ import annotations

import re
from collections import Counter

from modules.skill_extractor import extract_skills, summarize_skills

try:
    import nltk  # type: ignore
    from nltk.corpus import stopwords as nltk_stopwords  # type: ignore
    from nltk.stem import WordNetLemmatizer  # type: ignore
    from nltk.tokenize import word_tokenize  # type: ignore

    _NLTK_AVAILABLE = True
except ImportError:  # pragma: no cover
    _NLTK_AVAILABLE = False

_FALLBACK_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can", "could", "did",
        "do", "does", "for", "from", "had", "has", "have", "he", "her", "him", "his", "how", "i",
        "if", "in", "into", "is", "it", "its", "may", "me", "more", "most", "my", "no", "not",
        "of", "on", "or", "our", "out", "over", "she", "should", "so", "some", "such", "than",
        "that", "the", "their", "them", "then", "there", "these", "they", "this", "to", "too",
        "up", "use", "used", "using", "very", "was", "we", "were", "what", "when", "where",
        "which", "while", "who", "will", "with", "would", "you", "your", "also", "across",
        "about", "after", "before", "between", "both", "during", "each", "including", "through",
        "well", "within", "without", "work", "worked", "working", "team", "teams", "resume",
        "curriculum", "vitae", "references", "available", "upon", "request", "responsible",
        "experience", "experienced", "strong", "skills", "skill", "project", "projects", "built",
        "developed", "created", "managed", "helped", "assisted", "email", "phone", "address",
        "present", "current", "year", "years", "month", "months",
    }
)

_RESUME_EXTRA_STOPWORDS = frozenset(
    {
        "resume", "curriculum", "vitae", "references", "available", "upon", "request",
        "page", "tel", "mobile", "phone", "email", "linkedin", "github", "https", "http",
        "www", "com", "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "sept",
        "oct", "nov", "dec", "present", "current", "ongoing", "worked", "including", "across",
        "using", "used", "strong", "good", "highly", "various", "multiple", "etc",
    }
)

_TECH_TOKEN_REGEX = re.compile(r"[a-zA-Z0-9]+(?:[+#][+#]?|[.\-/][a-zA-Z0-9]+)*")


def _load_nltk_resources() -> tuple[set[str], WordNetLemmatizer | None, bool]:
    if not _NLTK_AVAILABLE:
        return set(_FALLBACK_STOPWORDS), None, False
    try:
        sw = set(nltk_stopwords.words("english")) | _RESUME_EXTRA_STOPWORDS
        lemmatizer = WordNetLemmatizer()
        # Verify wordnet & punkt availability quickly
        lemmatizer.lemmatize("models")
        word_tokenize("Python NLP test.")
        return sw, lemmatizer, True
    except LookupError:
        return set(_FALLBACK_STOPWORDS), None, False


def _clean_for_tokens(text: str) -> str:
    # Remove URLs and emails so they don't pollute NLP keywords
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text)
    cleaned = re.sub(r"\S+@\S+\.\S+", " ", cleaned)
    cleaned = re.sub(r"[^a-zA-Z0-9+#./\-\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def preprocess_text(text: str) -> dict:
    """Run lowercasing, tokenization, stop-word removal, and lemmatization."""
    stop_words, lemmatizer, nltk_active = _load_nltk_resources()
    cleaned_raw = _clean_for_tokens(text).lower()

    if nltk_active:
        try:
            raw_tokens = word_tokenize(cleaned_raw)
        except LookupError:
            raw_tokens = _TECH_TOKEN_REGEX.findall(cleaned_raw)
            nltk_active = False
    else:
        raw_tokens = _TECH_TOKEN_REGEX.findall(cleaned_raw)

    alpha_tokens = [
        tok.strip(".-/") for tok in raw_tokens if len(tok.strip(".-/")) >= 2 and not tok.isdigit()
    ]
    alpha_tokens = [tok for tok in alpha_tokens if re.search(r"[a-z]", tok)]

    filtered_tokens: list[str] = []
    removed_count = 0
    for token in alpha_tokens:
        if token in stop_words:
            removed_count += 1
            continue
        lemma = token
        if lemmatizer is not None and not re.search(r"[+#./]", token) and len(token) > 3:
            try:
                lemma = lemmatizer.lemmatize(token)
            except Exception:
                lemma = token
        if lemma in stop_words or len(lemma) < 2:
            removed_count += 1
            continue
        filtered_tokens.append(lemma)

    return {
        "cleaned_text": " ".join(filtered_tokens),
        "raw_tokens": alpha_tokens,
        "filtered_tokens": filtered_tokens,
        "stopwords_removed": removed_count,
        "unique_lemmas": len(set(filtered_tokens)),
        "nltk_enabled": nltk_active,
    }


def extract_keywords(filtered_tokens: list[str], skills: list[dict], top_k: int = 22) -> list[dict]:
    """Extract highest-signal unigrams and bigrams enriched with identified skill weights."""
    skill_lower = {s["skill_name"].lower() for s in skills}
    unigram_counts = Counter(filtered_tokens)

    bigram_counts: Counter[str] = Counter()
    for a, b in zip(filtered_tokens, filtered_tokens[1:]):
        if a != b and len(a) >= 2 and len(b) >= 2:
            bigram_counts[f"{a} {b}"] += 1

    scored: dict[str, tuple[float, int, str]] = {}
    for term, count in unigram_counts.items():
        if len(term) < 2:
            continue
        boost = 2.0 if term in skill_lower else 1.0
        scored[term] = (count * boost, count, "skill" if term in skill_lower else "keyword")

    for phrase, count in bigram_counts.items():
        if count >= 2 or phrase in skill_lower:
            boost = 2.4 if phrase in skill_lower else 1.35
            scored[phrase] = (count * boost, count, "skill" if phrase in skill_lower else "phrase")

    ranked = sorted(scored.items(), key=lambda kv: (-kv[1][0], -kv[1][1], kv[0]))[:top_k]
    return [
        {"keyword": term, "count": meta[1], "type": meta[2], "weight": round(meta[0], 2)}
        for term, meta in ranked
    ]


def compute_resume_score(parsed: dict, skills: list[dict], total_words: int) -> tuple[float, dict, list[str]]:
    """Calculate a transparent 0-100 resume quality score and actionable improvement tips."""
    tips: list[str] = []
    sections = parsed.get("sections", {})

    # 1. Contact Info (15 pts)
    contact_pts = 0.0
    if parsed.get("candidate_name"):
        contact_pts += 4.0
    else:
        tips.append("Place your full name clearly at the top of the first page.")
    if parsed.get("candidate_email"):
        contact_pts += 4.0
    else:
        tips.append("Include a professional email address in the header.")
    if parsed.get("candidate_phone"):
        contact_pts += 3.0
    else:
        tips.append("Add a reachable phone number for recruiter follow-up.")
    if parsed.get("linkedin_url") or parsed.get("github_url"):
        contact_pts += 4.0
    else:
        tips.append("Add LinkedIn and GitHub/portfolio URLs to boost recruiter confidence.")

    # 2. Section Completeness (15 pts)
    core_sections = ["summary", "skills", "experience", "education", "projects", "certifications"]
    present_core = [s for s in core_sections if sections.get(s)]
    section_pts = round((len(present_core) / len(core_sections)) * 15.0, 1)
    if "summary" not in sections:
        tips.append("Add a concise 2-3 sentence Professional Summary aligned to your target role.")
    if "certifications" not in sections:
        tips.append("Include relevant certifications or completed technical courses if available.")

    # 3. Technical Skills Breadth (25 pts)
    skill_count = len(skills)
    categories = {s["category"] for s in skills}
    skill_pts = min(18.0, skill_count * 1.5) + min(7.0, len(categories) * 1.4)
    skill_pts = round(min(25.0, skill_pts), 1)
    if skill_count < 8:
        tips.append("Expand your Technical Skills section with frameworks, databases, and tools you have used.")

    # 4. Experience Depth (20 pts)
    experiences = parsed.get("experiences", [])
    exp_years = float(parsed.get("estimated_experience_years", 0.0) or 0.0)
    if experiences:
        exp_pts = min(14.0, 6.0 + len(experiences) * 3.0) + min(6.0, exp_years * 1.5)
    else:
        exp_pts = 2.0
        tips.append("Add internships, freelance engagements, or work experience with clear action verbs and dates.")
    exp_pts = round(min(20.0, exp_pts), 1)

    # 5. Education & Certifications (15 pts)
    education = parsed.get("education", [])
    certifications = parsed.get("certifications", [])
    edu_pts = (10.0 if education else 0.0) + min(5.0, len(certifications) * 2.5)
    edu_pts = round(min(15.0, edu_pts), 1)
    if not education:
        tips.append("Ensure your Education section lists degree, institution, and graduation year.")

    # 6. Projects & Quantified Impact (10 pts)
    projects = parsed.get("projects", [])
    raw_text = parsed.get("raw_text", "")
    has_metrics = bool(re.search(r"\b\d+\s*%|\$\s*\d+|\b\d+\+?\s*(?:users|clients|requests|records|models|projects|ms|x)\b", raw_text, re.IGNORECASE))
    proj_pts = min(6.0, len(projects) * 2.5) + (4.0 if has_metrics else 0.0)
    proj_pts = round(min(10.0, proj_pts), 1)
    if not projects:
        tips.append("Showcase 2-3 technical projects mentioning the tech stack and outcomes.")
    if not has_metrics:
        tips.append("Quantify impact with numbers (e.g., 'reduced query time by 35%' or '94% model accuracy').")

    if total_words < 180:
        tips.append("Your resume appears brief; elaborate on key project contributions and responsibilities.")
    elif total_words > 1200:
        tips.append("Consider tightening descriptions to keep your resume scannable (1-2 pages).")

    total_score = round(min(100.0, contact_pts + section_pts + skill_pts + exp_pts + edu_pts + proj_pts), 1)
    breakdown = {
        "Contact Information": {"score": round(contact_pts, 1), "max": 15},
        "Sections Completeness": {"score": section_pts, "max": 15},
        "Technical Skills": {"score": skill_pts, "max": 25},
        "Work Experience": {"score": exp_pts, "max": 20},
        "Education & Certs": {"score": edu_pts, "max": 15},
        "Projects & Impact": {"score": proj_pts, "max": 10},
    }
    return total_score, breakdown, tips[:6]


def analyze_resume(parsed: dict) -> dict:
    """Execute full NLP analysis, skill extraction, keyword extraction, and scoring."""
    raw_text = parsed.get("raw_text", "")
    sections = parsed.get("sections", {})

    nlp = preprocess_text(raw_text)
    skills = extract_skills(raw_text, sections)
    skill_summary = summarize_skills(skills)
    keywords = extract_keywords(nlp["filtered_tokens"], skills, top_k=22)

    total_words = len(raw_text.split())
    resume_score, score_breakdown, improvement_tips = compute_resume_score(parsed, skills, total_words)

    section_names = [k for k in sections.keys() if k != "header"]
    expected_sections = ["summary", "skills", "experience", "education", "projects", "certifications"]
    section_status = {sec: bool(sections.get(sec)) for sec in expected_sections}

    return {
        "cleaned_text": nlp["cleaned_text"],
        "skills": skills,
        "skill_summary": skill_summary,
        "keywords": keywords,
        "total_words": total_words,
        "resume_score": resume_score,
        "meta": {
            "extractor_used": parsed.get("extractor_used", "pdfplumber"),
            "nltk_enabled": nlp["nltk_enabled"],
            "raw_token_count": len(nlp["raw_tokens"]),
            "filtered_token_count": len(nlp["filtered_tokens"]),
            "stopwords_removed": nlp["stopwords_removed"],
            "unique_lemmas": nlp["unique_lemmas"],
            "detected_sections": section_names,
            "section_status": section_status,
            "score_breakdown": score_breakdown,
            "improvement_tips": improvement_tips,
            "estimated_experience_years": parsed.get("estimated_experience_years", 0.0),
            "linkedin_url": parsed.get("linkedin_url"),
            "github_url": parsed.get("github_url"),
        },
    }
