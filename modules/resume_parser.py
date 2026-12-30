"""PDF validation, text extraction (pdfplumber / pypdf), and structured resume parsing."""

from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path

from modules.skill_extractor import extract_skills

try:
    import pdfplumber  # type: ignore
except ImportError:  # pragma: no cover
    pdfplumber = None

try:
    from pypdf import PdfReader  # type: ignore
except ImportError:  # pragma: no cover
    PdfReader = None

try:
    import pymupdf as fitz  # type: ignore
except ImportError:  # pragma: no cover
    fitz = None


EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4}|\+?\d{1,3}[\s.\-]?\d{5}[\s.\-]?\d{5}|\b\d{10}\b)"
)
LINKEDIN_REGEX = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_/%]+", re.IGNORECASE)
GITHUB_REGEX = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+", re.IGNORECASE)

SECTION_HEADERS: dict[str, tuple[str, ...]] = {
    "summary": (
        "summary",
        "professional summary",
        "career summary",
        "objective",
        "career objective",
        "profile",
        "about me",
        "executive summary",
    ),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "key skills",
        "technologies",
        "tech stack",
        "programming languages",
        "tools & technologies",
        "tools and technologies",
    ),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "work history",
        "internships",
        "internship experience",
        "relevant experience",
    ),
    "education": (
        "education",
        "educational qualifications",
        "academic background",
        "academic qualifications",
        "qualifications",
    ),
    "projects": (
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
        "selected projects",
        "technical projects",
    ),
    "certifications": (
        "certifications",
        "certificates",
        "licenses & certifications",
        "licenses and certifications",
        "certifications & courses",
        "courses & certifications",
        "training & certifications",
    ),
    "achievements": (
        "achievements",
        "awards",
        "honors",
        "honors & awards",
        "accomplishments",
        "publications",
    ),
    "languages": (
        "languages",
        "spoken languages",
    ),
}

_HEADER_LOOKUP: dict[str, str] = {
    alias: canonical for canonical, aliases in SECTION_HEADERS.items() for alias in aliases
}

DEGREE_PATTERNS = re.compile(
    r"\b("
    r"Ph\.?\s?D\.?|Doctor of Philosophy|"
    r"M\.?\s?Tech\.?|M\.?\s?E\.?|M\.?\s?S\.?|M\.?\s?Sc\.?|M\.?\s?C\.?\s?A\.?|M\.?\s?B\.?\s?A\.?|"
    r"Master(?:'s)?(?:\s+of\s+[A-Za-z\s&]+)?|"
    r"B\.?\s?Tech\.?|B\.?\s?E\.?|B\.?\s?S\.?|B\.?\s?Sc\.?|B\.?\s?C\.?\s?A\.?|B\.?\s?Com\.?|"
    r"Bachelor(?:'s)?(?:\s+of\s+[A-Za-z\s&]+)?|"
    r"Associate(?:'s)?(?:\s+of\s+[A-Za-z\s&]+)?|"
    r"Diploma(?:\s+in\s+[A-Za-z\s&]+)?"
    r")\b",
    re.IGNORECASE,
)

YEAR_RANGE_REGEX = re.compile(
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(19\d{2}|20\d{2})\s*(?:-|–|—|to)\s*"
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(19\d{2}|20\d{2}|Present|Current|Now|Ongoing)",
    re.IGNORECASE,
)
SINGLE_YEAR_REGEX = re.compile(r"\b(19\d{2}|20\d{2})\b")
GPA_REGEX = re.compile(r"\b(?:CGPA|GPA|Grade|Score|Percentage)?\s*:?\s*(\d{1,2}\.\d{1,2}\s*/\s*(?:4\.0|4|10\.0|10)|\d{2,3}(?:\.\d{1,2})?\s*%|(?<![\d.])(?:[3-9]\.\d{1,2})(?![\d.]))\b", re.IGNORECASE)
TITLE_KEYWORDS = re.compile(
    r"\b(engineer|developer|analyst|scientist|intern|architect|consultant|manager|lead|specialist|administrator|programmer|designer|researcher|associate|trainee)\b",
    re.IGNORECASE,
)
INSTITUTION_KEYWORDS = re.compile(
    r"\b(university|college|institute|school|academy|polytechnic|iit|nit|mit|stanford|vit|bits|coursera)\b",
    re.IGNORECASE,
)
ISSUER_KEYWORDS = re.compile(
    r"\b(aws|amazon|google|microsoft|ibm|meta|oracle|cisco|coursera|udemy|edx|deeplearning\.ai|kaggle|datacamp|nptel|linux foundation|hashicorp|red hat|salesforce|databricks|mongodb|comptia)\b",
    re.IGNORECASE,
)
IGNORE_NAME_WORDS = re.compile(
    r"\b(resume|curriculum|vitae|cv|profile|summary|contact|email|phone|mobile|address|linkedin|github|portfolio|page|objective|experience|education|skills)\b",
    re.IGNORECASE,
)


def validate_pdf_file(filename: str, stream_head: bytes, file_size: int, max_size_bytes: int) -> tuple[bool, str]:
    """Validate uploaded PDF extension, magic bytes, and size limits."""
    if not filename or not filename.lower().endswith(".pdf"):
        return False, "Only PDF (.pdf) resume files are allowed."
    if file_size <= 0:
        return False, "The uploaded file is empty."
    if file_size > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        return False, f"File size exceeds the maximum allowed limit of {max_mb:.0f} MB."
    if not stream_head.startswith(b"%PDF-"):
        return False, "The uploaded file does not appear to be a valid PDF document."
    return True, ""


def extract_text_from_pdf(pdf_path: str | Path) -> tuple[str, int, str]:
    """Extract text and page count from a PDF using pdfplumber, with pypdf/PyMuPDF fallback."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"Resume PDF not found: {path}")

    errors: list[str] = []

    if pdfplumber is not None:
        try:
            pages_text: list[str] = []
            with pdfplumber.open(path) as pdf:
                page_count = len(pdf.pages)
                for page in pdf.pages:
                    extracted = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
                    pages_text.append(extracted)
            combined = "\n".join(pages_text).strip()
            if combined:
                return _normalize_whitespace(combined), max(1, page_count), "pdfplumber"
        except Exception as exc:
            errors.append(f"pdfplumber: {exc}")

    if PdfReader is not None:
        try:
            reader = PdfReader(str(path))
            page_count = len(reader.pages)
            pages_text = [(page.extract_text() or "") for page in reader.pages]
            combined = "\n".join(pages_text).strip()
            if combined:
                return _normalize_whitespace(combined), max(1, page_count), "pypdf"
        except Exception as exc:
            errors.append(f"pypdf: {exc}")

    if fitz is not None:
        try:
            doc = fitz.open(str(path))
            page_count = doc.page_count
            pages_text = [page.get_text("text") for page in doc]
            doc.close()
            combined = "\n".join(pages_text).strip()
            if combined:
                return _normalize_whitespace(combined), max(1, page_count), "pymupdf"
        except Exception as exc:
            errors.append(f"pymupdf: {exc}")

    if errors:
        raise ValueError(f"Could not extract text from PDF. Errors: {'; '.join(errors)}")
    raise ValueError(
        "No readable text was found in this PDF. Please upload a text-based PDF rather than a scanned image."
    )


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _clean_header_candidate(line: str) -> str:
    cleaned = re.sub(r"^[\s•\-–—*#|:]+|[\s•\-–—*#|:]+$", "", line).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).lower()
    return cleaned


def split_into_sections(text: str) -> dict[str, str]:
    """Segment raw resume text into canonical sections based on recognized headings."""
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            sections.setdefault(current_section, []).append("")
            continue

        candidate = _clean_header_candidate(line)
        matched_section = _HEADER_LOOKUP.get(candidate)

        if matched_section is None and len(candidate) <= 40:
            # Handle headings like "TECHNICAL SKILLS:" or "WORK EXPERIENCE |"
            alpha_only = re.sub(r"[^a-z &]", "", candidate).strip()
            if alpha_only in _HEADER_LOOKUP and (line.isupper() or line.endswith(":")):
                matched_section = _HEADER_LOOKUP[alpha_only]

        if matched_section is not None:
            current_section = matched_section
            sections.setdefault(current_section, [])
            continue

        sections.setdefault(current_section, []).append(line)

    return {
        name: "\n".join(lines).strip()
        for name, lines in sections.items()
        if "\n".join(lines).strip()
    }


def extract_contact_info(text: str, header_text: str = "") -> dict[str, str | None]:
    """Extract candidate name, email, phone, LinkedIn, and GitHub links."""
    search_top = header_text if header_text else "\n".join(text.splitlines()[:10])
    email_match = EMAIL_REGEX.search(text)
    phone_match = PHONE_REGEX.search(search_top) or PHONE_REGEX.search(text)
    linkedin_match = LINKEDIN_REGEX.search(text)
    github_match = GITHUB_REGEX.search(text)

    candidate_name = _extract_candidate_name(search_top or text)

    return {
        "name": candidate_name,
        "email": email_match.group(0).strip() if email_match else None,
        "phone": _clean_phone(phone_match.group(0)) if phone_match else None,
        "linkedin_url": _ensure_https(linkedin_match.group(0)) if linkedin_match else None,
        "github_url": _ensure_https(github_match.group(0)) if github_match else None,
    }


def _clean_phone(raw_phone: str) -> str:
    return re.sub(r"\s+", " ", raw_phone).strip()


def _ensure_https(url: str) -> str:
    if not url.lower().startswith(("http://", "https://")):
        return f"https://{url}"
    return url


def _extract_candidate_name(header_text: str) -> str | None:
    lines = [ln.strip() for ln in header_text.splitlines() if ln.strip()]
    for line in lines[:8]:
        if EMAIL_REGEX.search(line) or "@" in line or "http" in line.lower() or "linkedin" in line.lower() or "github" in line.lower():
            continue
        if len(re.findall(r"\d", line)) > 0:
            continue
        if IGNORE_NAME_WORDS.search(line):
            continue
        # Remove trailing pipe/title separators like "Jane Doe | Python Developer"
        candidate = re.split(r"\s*[|•—–\-]\s*", line)[0].strip()
        words = candidate.split()
        if 1 < len(words) <= 4 and all(re.match(r"^[A-Za-z][A-Za-z.'\-]*$", w) for w in words):
            if candidate.isupper():
                return candidate.title()
            return candidate
    return None


def extract_education(text: str, sections: dict[str, str]) -> list[dict]:
    """Parse academic degrees, institutions, graduation years, and GPAs/percentages."""
    edu_text = sections.get("education", "")
    if not edu_text:
        # Fallback scan across entire text for lines containing explicit degree names
        edu_lines = [ln.strip() for ln in text.splitlines() if DEGREE_PATTERNS.search(ln)]
        edu_text = "\n".join(edu_lines)
    if not edu_text:
        return []

    blocks = _group_section_blocks(edu_text, DEGREE_PATTERNS)
    entries: list[dict] = []
    seen: set[str] = set()

    for block in blocks:
        flat = re.sub(r"\s+", " ", block).strip()
        if not flat:
            continue
        degree_match = DEGREE_PATTERNS.search(flat)
        if not degree_match and not INSTITUTION_KEYWORDS.search(flat):
            continue

        degree_str = degree_match.group(1).strip() if degree_match else "Academic Qualification"
        field_of_study = _extract_field_of_study(flat, degree_match.end() if degree_match else 0)
        institution = _extract_institution(block)
        years = SINGLE_YEAR_REGEX.findall(flat)
        grad_year = years[-1] if years else None
        gpa_match = GPA_REGEX.search(flat)
        gpa_str = gpa_match.group(1).strip() if gpa_match else None

        dedupe_key = f"{degree_str.lower()}|{grad_year or ''}|{(institution or '').lower()[:25]}"
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        entries.append(
            {
                "degree": degree_str,
                "field_of_study": field_of_study,
                "institution": institution,
                "graduation_year": grad_year,
                "grade_or_gpa": gpa_str,
                "raw_text": flat[:400],
            }
        )

    return entries[:6]


def _group_section_blocks(section_text: str, boundary_regex: re.Pattern[str]) -> list[str]:
    """Split a resume section into logical entries separated by blank lines or heading cues."""
    raw_paragraphs = [p.strip() for p in re.split(r"\n\s*\n", section_text) if p.strip()]
    if len(raw_paragraphs) > 1:
        return raw_paragraphs

    blocks: list[str] = []
    current: list[str] = []
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        is_bullet = stripped.startswith(("•", "-", "*", "▪", "◦"))
        if current and not is_bullet and boundary_regex.search(stripped):
            blocks.append("\n".join(current))
            current = [stripped]
        else:
            current.append(stripped)
    if current:
        blocks.append("\n".join(current))
    return blocks


def _extract_field_of_study(flat: str, start_idx: int) -> str | None:
    tail = flat[start_idx : start_idx + 80]
    match = re.search(r"^\s*(?:in|of|-|,)?\s*([A-Za-z][A-Za-z &/]+?)(?:\s*(?:,|from|at|\||\(|\b19\d{2}\b|\b20\d{2}\b|CGPA|GPA|$))", tail, re.IGNORECASE)
    if match:
        field = match.group(1).strip(" -,|")
        if 2 <= len(field) <= 60 and not INSTITUTION_KEYWORDS.search(field):
            return field
    return None


def _extract_institution(block: str) -> str | None:
    for line in block.splitlines():
        if INSTITUTION_KEYWORDS.search(line):
            clean = re.sub(r"\b(19\d{2}|20\d{2})\b.*$", "", line).strip(" ,|-•")
            clean = re.sub(r"(?:CGPA|GPA).*$", "", clean, flags=re.IGNORECASE).strip(" ,|-•")
            parts = [p.strip() for p in re.split(r"\s*[|•—–]\s*", clean) if p.strip()]
            for part in parts:
                if INSTITUTION_KEYWORDS.search(part):
                    return part[:180]
            return clean[:180] if clean else None
    return None


def extract_experience(sections: dict[str, str]) -> tuple[list[dict], float]:
    """Parse work experience entries and estimate total years of experience."""
    exp_text = sections.get("experience", "")
    if not exp_text:
        return [], 0.0

    current_year = dt.datetime.now().year
    blocks = _group_section_blocks(exp_text, YEAR_RANGE_REGEX)
    entries: list[dict] = []
    intervals: list[tuple[int, int]] = []

    # Merge stray bullet-only blocks back into the previous entry
    merged_blocks: list[str] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        is_all_bullets = all(ln.startswith(("•", "-", "*", "▪", "◦")) for ln in lines)
        if merged_blocks and is_all_bullets:
            merged_blocks[-1] += "\n" + block
        else:
            merged_blocks.append(block)

    for block in merged_blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        header_line = lines[0]
        # Sometimes date is on line 2
        combined_head = " | ".join(lines[:2])
        yr_match = YEAR_RANGE_REGEX.search(header_line) or YEAR_RANGE_REGEX.search(combined_head)

        duration_text = None
        start_year = None
        end_year = None
        if yr_match:
            duration_text = yr_match.group(0).strip()
            start_year = int(yr_match.group(1))
            end_token = yr_match.group(2).lower()
            end_year = current_year if end_token in {"present", "current", "now", "ongoing"} else int(end_token)
            if 1980 <= start_year <= current_year and start_year <= end_year <= current_year + 1:
                intervals.append((start_year, max(start_year + 1, end_year) if end_year == start_year else end_year))

        title_line = YEAR_RANGE_REGEX.sub("", header_line).strip(" |,-•—–")
        parts = [p.strip(" |,-•") for p in re.split(r"\s*(?:\||—|–|\bat\b)\s*", title_line) if p.strip()]
        job_title = parts[0][:150] if parts else header_line[:150]
        company = parts[1][:150] if len(parts) >= 2 else None

        # If line 2 looks like company/location without bullet, capture it
        desc_start_idx = 1
        if company is None and len(lines) > 1 and not lines[1].startswith(("•", "-", "*", "▪", "◦")):
            if not TITLE_KEYWORDS.search(lines[1]) or YEAR_RANGE_REGEX.search(lines[1]):
                cand_company = YEAR_RANGE_REGEX.sub("", lines[1]).strip(" |,-•—–")
                if cand_company:
                    company = cand_company[:150]
                    desc_start_idx = 2

        description_lines = [ln.lstrip("•-*▪◦ ").strip() for ln in lines[desc_start_idx:] if ln.strip()]
        description = " ".join(description_lines).strip()

        if not TITLE_KEYWORDS.search(job_title) and not yr_match and not company:
            continue

        entries.append(
            {
                "job_title": job_title or "Software Role",
                "company": company,
                "duration_text": duration_text,
                "start_year": start_year,
                "end_year": end_year,
                "description": description[:1000] if description else None,
            }
        )

    total_years = _merge_interval_years(intervals)
    if total_years == 0.0 and entries:
        # Check explicit mentions like "3+ years of experience"
        exp_mentions = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", exp_text, re.IGNORECASE)
        if exp_mentions:
            total_years = min(30.0, max(float(v) for v in exp_mentions))
        else:
            total_years = round(0.5 * len(entries), 1)

    return entries[:8], round(total_years, 1)


def _merge_interval_years(intervals: list[tuple[int, int]]) -> float:
    if not intervals:
        return 0.0
    intervals.sort()
    merged = [intervals[0]]
    for start, end in intervals[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return float(sum(end - start for start, end in merged))


def extract_certifications(sections: dict[str, str]) -> list[dict]:
    """Parse certifications, issuers, and years from the certifications section."""
    cert_text = sections.get("certifications", "")
    if not cert_text:
        return []

    entries: list[dict] = []
    for raw_line in cert_text.splitlines():
        line = raw_line.strip().lstrip("•-*▪◦ ").strip()
        if len(line) < 4:
            continue
        year_match = SINGLE_YEAR_REGEX.search(line)
        issue_year = year_match.group(1) if year_match else None

        issuer_match = ISSUER_KEYWORDS.search(line)
        issuer = issuer_match.group(1) if issuer_match else None

        # Prefer splitting on separator for clean title / issuer
        parts = [p.strip(" |,-–—()") for p in re.split(r"\s*(?:\||—|–|\s-\s)\s*", line) if p.strip()]
        cert_name = parts[0][:200] if parts else line[:200]
        if not issuer and len(parts) >= 2:
            candidate_issuer = SINGLE_YEAR_REGEX.sub("", parts[1]).strip(" |,-()")
            if candidate_issuer:
                issuer = candidate_issuer[:120]

        entries.append(
            {
                "certification_name": cert_name,
                "issuer": issuer.title() if issuer and issuer.islower() else issuer,
                "issue_year": issue_year,
                "raw_text": line[:350],
            }
        )

    return entries[:10]


def extract_projects(sections: dict[str, str]) -> list[dict]:
    """Parse projects with titles, detected technologies, and concise descriptions."""
    proj_text = sections.get("projects", "")
    if not proj_text:
        return []

    blocks: list[str] = []
    current: list[str] = []
    for raw_line in proj_text.splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                blocks.append("\n".join(current))
                current = []
            continue
        is_bullet = line.startswith(("•", "-", "*", "▪", "◦"))
        if current and not is_bullet and len(line) <= 95 and not line.endswith("."):
            # Likely the start of a new project heading
            blocks.append("\n".join(current))
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append("\n".join(current))

    projects: list[dict] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        title = lines[0].lstrip("•-*▪◦ ").strip()
        title = re.sub(r"\s*\([^)]*\)\s*$", "", title) if len(title) > 90 else title
        description = " ".join(ln.lstrip("•-*▪◦ ").strip() for ln in lines[1:]).strip()
        if not description and ":" in title:
            title, description = [part.strip() for part in title.split(":", 1)]

        tech_skills = [s["skill_name"] for s in extract_skills(block)]
        projects.append(
            {
                "title": title[:160],
                "technologies": tech_skills[:10],
                "description": description[:600] if description else title[:300],
            }
        )

    return projects[:8]


def parse_resume(pdf_path: str | Path) -> dict:
    """Run complete PDF text extraction and structured field parsing."""
    raw_text, page_count, extractor_used = extract_text_from_pdf(pdf_path)
    sections = split_into_sections(raw_text)
    contact = extract_contact_info(raw_text, sections.get("header", ""))
    education = extract_education(raw_text, sections)
    experiences, experience_years = extract_experience(sections)
    certifications = extract_certifications(sections)
    projects = extract_projects(sections)

    summary_snippet = sections.get("summary", "")
    if not summary_snippet:
        non_empty = [ln.strip() for ln in sections.get("header", "").splitlines() if len(ln.strip()) > 35]
        summary_snippet = " ".join(non_empty[:2])
    summary_snippet = summary_snippet[:500] if summary_snippet else None

    return {
        "raw_text": raw_text,
        "page_count": page_count,
        "extractor_used": extractor_used,
        "sections": sections,
        "candidate_name": contact["name"],
        "candidate_email": contact["email"],
        "candidate_phone": contact["phone"],
        "linkedin_url": contact["linkedin_url"],
        "github_url": contact["github_url"],
        "summary_snippet": summary_snippet,
        "education": education,
        "experiences": experiences,
        "estimated_experience_years": experience_years,
        "certifications": certifications,
        "projects": projects,
    }
