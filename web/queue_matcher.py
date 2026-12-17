"""Match contacts to a natural-language queue build prompt."""
import re
from typing import Callable, Dict, List, Optional, Set, Tuple

from segmentation import _combined_text

# Segment keys and phrases users might type
SEGMENT_HINTS: List[Tuple[str, str]] = [
    ("pm_apm", r"\b(pm|apm|product\s+manager|product\s+management)\b"),
    ("university_recruiter", r"\b(recruiter|recruiters|campus|university\s+recruiter)\b"),
    ("columbia_alumni", r"\b(columbia\s+alumni|alumni|columbia\s+grad)\b"),
    ("columbia_mem_student", r"\b(mem|masters?\s+in\s+engineering)\b"),
    ("columbia_professor", r"\b(professor|faculty)\b"),
    ("engineer", r"\b(engineer|engineering|swe|software\s+dev)\b"),
    ("ceo_founder", r"\b(ceo|founder|co-?founder|startup)\b"),
    ("designer", r"\b(designer|ux|ui)\b"),
    ("rv_connection", r"\b(rv\b|venture)"),
]

WORD_NUMBERS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
}


def parse_count(prompt: str, default: int = 5) -> int:
    """Extract how many contacts to add (e.g. 'add 3 PMs')."""
    lower = prompt.lower()
    m = re.search(r"\b(\d{1,3})\b", lower)
    if m:
        n = int(m.group(1))
        return max(1, min(n, 50))
    for word, n in WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", lower):
            return max(1, min(n, 50))
    return default


def infer_segments(prompt: str) -> Set[str]:
    lower = prompt.lower()
    found: Set[str] = set()
    for key, pattern in SEGMENT_HINTS:
        if re.search(pattern, lower):
            found.add(key)
    return found


def _prompt_tokens(prompt: str) -> List[str]:
    lower = prompt.lower()
    words = re.findall(r"[a-z0-9][a-z0-9\-+]{2,}", lower)
    stop = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "add",
        "queue",
        "outreach",
        "people",
        "contacts",
        "who",
        "are",
        "have",
        "not",
        "yet",
        "any",
        "some",
        "about",
        "into",
        "my",
    }
    return [w for w in words if w not in stop and len(w) > 2]


def score_contact(
    contact: Dict,
    prompt: str,
    tokens: List[str],
    segment_keys: Set[str],
    ui_status: str,
) -> float:
    text = _combined_text(contact)
    score = 0.0

    for seg in segment_keys:
        if seg in contact.get("segments", []):
            score += 8.0

    for token in tokens:
        if token in text:
            score += 2.0

    # Whole-phrase overlap (e.g. "google", "consulting")
    pl = prompt.lower()
    for field in ("company", "job_title", "headline"):
        val = (contact.get(field) or "").lower()
        if val and len(val) > 3 and val in pl:
            score += 5.0

    if ui_status == "not_started":
        score += 2.0
    elif ui_status == "follow_up_due":
        score += 1.0
    elif ui_status in ("sent", "replied"):
        score -= 4.0

    return score


def pick_contacts_for_prompt(
    prompt: str,
    contacts: List[Dict],
    *,
    is_in_queue: Callable[[str], bool],
    get_status: Callable[[str], str],
) -> List[Dict]:
    """Return top N contacts matching the prompt, excluding those already queued."""
    count = parse_count(prompt)
    segment_keys = infer_segments(prompt)
    tokens = _prompt_tokens(prompt)

    candidates: List[Tuple[float, Dict]] = []
    for c in contacts:
        url = c.get("profile_url", "")
        if not url or is_in_queue(url):
            continue
        status = get_status(url)
        s = score_contact(c, prompt, tokens, segment_keys, status)
        if segment_keys and not any(seg in c.get("segments", []) for seg in segment_keys):
            # No segment match — keep only if text match is strong
            if s < 4.0:
                continue
        if s <= 0 and not segment_keys:
            continue
        candidates.append((s, c))

    candidates.sort(key=lambda x: (-x[0], x[1].get("name", "")))
    if not candidates and segment_keys:
        # Relax: any contact in requested segments
        for c in contacts:
            url = c.get("profile_url", "")
            if not url or is_in_queue(url):
                continue
            if any(seg in c.get("segments", []) for seg in segment_keys):
                candidates.append((1.0, c))
        candidates.sort(key=lambda x: (-x[0], x[1].get("name", "")))

    return [c for _, c in candidates[:count]]
