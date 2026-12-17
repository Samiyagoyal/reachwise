import re
from typing import Dict, List, Set

# Segmentation helpers for role, Columbia affiliation, and company buckets.
# Pure functions so they can be reused from scraping or export workflows.


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _combined_text(person: Dict) -> str:
    """Create a searchable blob from available person fields."""
    fields = []
    for key in ("name", "job_title", "headline", "company", "about", "education"):
        value = person.get(key)
        if isinstance(value, list):
            fields.extend(value)
        elif value:
            fields.append(str(value))
    # Also include location if available (might have school info)
    if person.get("location"):
        fields.append(str(person.get("location")))
    return _normalize(" ".join(fields))


ROLE_KEYWORDS = {
    "ceo_founder": [
        "founder",
        "co-founder",
        "co founder",
        "ceo",
        "chief executive",
        "coo",
        "chief operating officer",
        "cto",
        "chief technology officer",
    ],
    "pm_apm": [
        "product manager",
        "product management",
        "apm",
        "associate product manager",
        "product owner",
        "technical product manager",
        "program manager",
        "product lead",
        "senior product manager",
        "principal product manager",
        "group product manager",
        "gpm",
        "pm ",  # trailing space to avoid matching 'pmo'
        "product analyst",
        "product intern",
    ],
    "university_recruiter": [
        "university recruiter",
        "campus recruiter",
        "early talent",
        "early careers",
        "university relations",
        "campus talent",
        "talent partner - university",
    ],
    "engineer": [
        "software engineer",
        "senior engineer",
        "backend engineer",
        "frontend engineer",
        "full stack engineer",
        "data engineer",
        "machine learning engineer",
        "engineering manager",
    ],
    "designer": [
        "designer",
        "product designer",
        "ux designer",
        "ui designer",
        "ux/ui",
        "design lead",
    ],
}


def derive_role_segments(person: Dict) -> Set[str]:
    """Assign role-based segments from job title/headline/company text."""
    text = _combined_text(person)
    segments: Set[str] = set()
    
    # Special handling for PM to avoid PMP (Project Management Professional)
    pm_keywords = ROLE_KEYWORDS["pm_apm"]
    pm_text = text
    
    # Check for PM keywords
    for kw in pm_keywords:
        pattern = r"\b" + re.escape(kw.strip()) + r"\b"
        if re.search(pattern, pm_text, re.IGNORECASE):
            # Exclude if it's "PMP" (Project Management Professional) when checking for "pm "
            if kw.strip().lower() == "pm " and re.search(r"\bpmp\b", pm_text, re.IGNORECASE):
                continue  # Skip PMP
            segments.add("pm_apm")
            break
    
    # Check other role segments
    for segment, keywords in ROLE_KEYWORDS.items():
        if segment == "pm_apm":  # Already handled above
            continue
        for kw in keywords:
            pattern = r"\b" + re.escape(kw.strip()) + r"\b"
            if re.search(pattern, text, re.IGNORECASE):
                segments.add(segment)
                break
    
    return segments


COLUMBIA_KEYWORDS = {
    "columbia_alumni": [
        "columbia university",
        "columbia business school",
        "columbia university in the city of new york",
        "school of professional studies columbia",
        "columbia engineering",
        "columbia school of engineering",
        "columbia gs",
        "columbia seas",
        "columbia fu foundation",
    ],
    "columbia_professor": [
        "professor",
        "lecturer",
        "adjunct",
        "instructor",
    ],
    "columbia_mem_student": [
        "master of engineering management",
        "mem",
    ],
}

RV_KEYWORDS = {
    "rv_connection": [
        "rv college of engineering",
        "rv college",
        "rvce",
        "r.v. college",
        "r v college",
        "r.v. college of engineering",
        "rv college of engineering bangalore",
        "rvce bangalore",
    ],
}


def derive_columbia_segments(person: Dict) -> Set[str]:
    """Enhanced Columbia segmentation with better education parsing."""
    segments: Set[str] = set()
    
    # Get all text fields
    job_title = _normalize(person.get("job_title", ""))
    headline = _normalize(person.get("headline", ""))
    about = _normalize(person.get("about", ""))
    company = _normalize(person.get("company", ""))
    
    # Parse education field properly
    education = person.get("education", "")
    education_text = ""
    if isinstance(education, list):
        education_text = " ".join(education).lower()
    elif education:
        education_text = str(education).lower()
    
    # Combine all text for searching
    all_text = " ".join([job_title, headline, about, company, education_text])
    all_text_normalized = _normalize(all_text)
    
    # Check for Columbia mentions with multiple signals
    columbia_signals = []
    
    # Signal 1: Explicit Columbia keywords in any field
    for kw in COLUMBIA_KEYWORDS["columbia_alumni"]:
        if re.search(r"\b" + re.escape(kw) + r"\b", all_text_normalized, re.IGNORECASE):
            columbia_signals.append(("keyword", kw))
            break
    
    # Signal 2: Columbia in education (strongest signal)
    if education_text and "columbia" in education_text:
        columbia_signals.append(("education", True))
    
    # Signal 3: MS&E or Management Science (indicates Columbia Engineering)
    if "ms&e" in education_text or "management science" in education_text or "ms&e" in all_text_normalized:
        columbia_signals.append(("ms&e", True))
    
    # If we have any Columbia signal, mark as alumni
    if columbia_signals:
        segments.add("columbia_alumni")
    
    # Professor detection (requires Columbia + professor keyword)
    professor_keywords = ["professor", "lecturer", "adjunct", "instructor", "faculty"]
    if columbia_signals and any(re.search(r"\b" + re.escape(kw) + r"\b", job_title + " " + headline, re.IGNORECASE) for kw in professor_keywords):
        segments.add("columbia_professor")
    
    # MEM student detection
    mem_keywords = ["mem", "master of engineering management", "ms&e", "management science and engineering"]
    mem_signals = []
    
    for kw in mem_keywords:
        if re.search(r"\b" + re.escape(kw) + r"\b", all_text_normalized, re.IGNORECASE):
            mem_signals.append(True)
            break
    
    # If MEM mentioned and Columbia detected, likely MEM student
    if mem_signals and columbia_signals:
        segments.add("columbia_mem_student")
    # Also check if MEM is in education with Columbia context
    elif mem_signals and education_text and ("columbia" in education_text or "ms&e" in education_text):
        segments.add("columbia_mem_student")
    
    return segments


def derive_rv_segments(person: Dict) -> Set[str]:
    """Enhanced RV College segmentation with better detection."""
    segments: Set[str] = set()
    
    # Get all text fields
    job_title = _normalize(person.get("job_title", ""))
    headline = _normalize(person.get("headline", ""))
    about = _normalize(person.get("about", ""))
    company = _normalize(person.get("company", ""))
    
    # Parse education field properly
    education = person.get("education", "")
    education_text = ""
    if isinstance(education, list):
        education_text = " ".join(education).lower()
    elif education:
        education_text = str(education).lower()
    
    # Combine all text
    all_text = " ".join([job_title, headline, about, company, education_text])
    all_text_normalized = _normalize(all_text)
    
    # Check for RV keywords with multiple variations
    rv_signals = []
    
    for kw in RV_KEYWORDS["rv_connection"]:
        if re.search(r"\b" + re.escape(kw) + r"\b", all_text_normalized, re.IGNORECASE):
            rv_signals.append(True)
            break
    
    # Also check for common RVCE patterns
    rv_patterns = [
        r"\br\.?\s*v\.?\s*college",
        r"\brvce\b",
        r"\br\.?\s*v\.?\s*college\s+of\s+engineering",
    ]
    
    for pattern in rv_patterns:
        if re.search(pattern, all_text_normalized, re.IGNORECASE):
            rv_signals.append(True)
            break
    
    # If RV mentioned in education, very strong signal
    if education_text and any(kw in education_text for kw in ["rvce", "rv college", "r.v. college"]):
        rv_signals.append(True)
    
    if rv_signals:
        segments.add("rv_connection")
    
    return segments


def derive_company_segment(person: Dict) -> Set[str]:
    """Attach a normalized company-based segment, if a company is present."""
    company = person.get("company") or ""
    if not company.strip():
        return set()
    normalized = re.sub(r"[^a-z0-9]+", "-", _normalize(company))
    normalized = normalized.strip("-")
    if not normalized:
        return set()
    return {f"company:{normalized}"}


def derive_segments(person: Dict) -> List[str]:
    """Combine role, Columbia, RV, and company segments into a de-duplicated list."""
    segments: Set[str] = set()
    segments.update(derive_role_segments(person))
    segments.update(derive_columbia_segments(person))
    segments.update(derive_rv_segments(person))
    segments.update(derive_company_segment(person))
    return sorted(segments)


def attach_segments(people: List[Dict]) -> List[Dict]:
    """Add a 'segments' list and 'potential_opportunity' to each person dictionary."""
    from opportunity import derive_opportunity_note
    
    enriched = []
    for person in people:
        # Work on a shallow copy to avoid mutating upstream data if reused.
        record = dict(person)
        record["segments"] = derive_segments(record)
        record["potential_opportunity"] = derive_opportunity_note(record, record["segments"])
        enriched.append(record)
    return enriched


__all__ = [
    "derive_role_segments",
    "derive_columbia_segments",
    "derive_rv_segments",
    "derive_company_segment",
    "derive_segments",
    "attach_segments",
]

