"""Local JSON state for contacts and outreach lifecycle."""
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONTACTS_PATH = DATA_DIR / "contacts.json"
OUTREACH_STATE_PATH = DATA_DIR / "outreach_state.json"
QUEUE_ORDER_PATH = DATA_DIR / "queue_order.json"

QUEUE_BUILD_SEGMENTS = [
    ("pm_apm", "PM / APM"),
    ("university_recruiter", "Recruiters"),
    ("columbia_alumni", "Columbia alumni"),
    ("engineer", "Engineers"),
    ("ceo_founder", "CEO / Founder"),
    ("columbia_mem_student", "Columbia MEM"),
    ("rv_connection", "RV connections"),
]

SEGMENT_LABELS = {
    "pm_apm": "PM",
    "columbia_alumni": "Columbia",
    "university_recruiter": "Recruiter",
    "engineer": "Eng",
    "ceo_founder": "CEO",
    "designer": "Designer",
    "columbia_professor": "Columbia",
    "columbia_mem_student": "Columbia",
    "rv_connection": "RV",
}

DASHBOARD_SEGMENTS = [
    ("pm_apm", "PM / APM", "#5B8DEF"),
    ("columbia_alumni", "Columbia alumni", "#9B7EDE"),
    ("university_recruiter", "Recruiters", "#4DB6AC"),
    ("engineer", "Engineers", "#FF9F43"),
    ("ceo_founder", "CEO / Founder", "#F4C430"),
    ("designer", "Designers", "#F48FB1"),
]

FOLLOW_UP_DAYS = int(os.getenv("FOLLOW_UP_DAYS", "7"))


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def _write_json(path: Path, data: Any) -> None:
    ensure_data_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_contacts() -> List[Dict]:
    return _read_json(CONTACTS_PATH, [])


def save_contacts(people: List[Dict]) -> None:
    _write_json(CONTACTS_PATH, people)


def load_outreach_state() -> Dict[str, Dict]:
    return _read_json(OUTREACH_STATE_PATH, {})


def save_outreach_state(state: Dict[str, Dict]) -> None:
    _write_json(OUTREACH_STATE_PATH, state)


def get_outreach_entry(profile_url: str) -> Dict:
    state = load_outreach_state()
    return dict(state.get(profile_url, {}))


def update_outreach_entry(profile_url: str, updates: Dict) -> Dict:
    state = load_outreach_state()
    entry = dict(state.get(profile_url, {}))
    entry.update(updates)
    state[profile_url] = entry
    save_outreach_state(state)
    return entry


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def compute_ui_status(entry: Dict) -> str:
    """Return UI status: not_started | draft_ready | sent | replied | follow_up_due."""
    if entry.get("replied_at"):
        return "replied"
    now = datetime.now(timezone.utc)
    due = _parse_dt(entry.get("follow_up_due_at"))
    if due and now >= due:
        return "follow_up_due"
    if entry.get("sent_at"):
        return "sent"
    if entry.get("notion_page_id") and entry.get("status") == "draft_ready":
        return "draft_ready"
    return "not_started"


def contact_id(contact: Dict) -> str:
    """Stable id from profile URL (not built-in hash, which varies by process)."""
    key = (contact.get("profile_url") or contact.get("name") or "").strip()
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def find_contact_by_id(contacts: List[Dict], cid: str) -> Optional[Dict]:
    for c in contacts:
        if contact_id(c) == cid:
            return c
    return None


def merge_contact(contact: Dict, *, resolve_notion: bool = True) -> Dict:
    url = contact.get("profile_url", "")
    entry = get_outreach_entry(url)
    status = compute_ui_status(entry)
    stored_page_id = entry.get("notion_page_id")
    page_id = stored_page_id
    notion_page_url = None

    if resolve_notion:
        from notion_integration import resolve_outreach_message_for_contact

        notion_page_url, page_id = resolve_outreach_message_for_contact(
            contact, stored_page_id
        )
        if page_id and page_id != stored_page_id:
            update_outreach_entry(url, {"notion_page_id": page_id})
    segments = contact.get("segments", [])
    display_segments = [
        SEGMENT_LABELS.get(s, s.replace("_", " ").title())
        for s in segments
        if not s.startswith("company:")
    ][:4]

    job = contact.get("job_title", "") or ""
    company = contact.get("company", "") or ""
    role = f"{job} · {company}".strip(" · ") if job or company else ""

    name = contact.get("name", "Unknown")
    parts = name.split()
    initials = "".join(p[0].upper() for p in parts[:2]) if parts else "?"

    return {
        "id": contact_id(contact),
        "name": name,
        "role": role,
        "job_title": job,
        "company": company,
        "email": contact.get("email", ""),
        "profile_url": url,
        "headline": contact.get("headline", ""),
        "about": contact.get("about", ""),
        "education": contact.get("education", ""),
        "location": contact.get("location", ""),
        "segments": segments,
        "segment_labels": display_segments,
        "status": status,
        "notion_page_id": page_id,
        "notion_page_url": notion_page_url,
        "outreach_table_url": notion_page_url if not page_id else None,
        "sent_at": entry.get("sent_at"),
        "replied_at": entry.get("replied_at"),
        "follow_up_due_at": entry.get("follow_up_due_at"),
        "in_queue": bool(entry.get("in_queue")),
        "queue_note": entry.get("queue_note") or "",
        "queued_at": entry.get("queued_at"),
        "queue_source": entry.get("queue_source"),
        "source": contact.get("source", "connection"),
        "connected_on": contact.get("connected_on"),
    }


def dashboard_stats() -> Dict:
    contacts = load_contacts()
    state = load_outreach_state()
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    drafts_ready = 0
    replies = 0
    replies_week = 0
    follow_ups_due = 0

    for url, entry in state.items():
        status = compute_ui_status(entry)
        if status == "draft_ready":
            drafts_ready += 1
        if entry.get("replied_at"):
            replies += 1
            rd = _parse_dt(entry.get("replied_at"))
            if rd and rd >= week_ago:
                replies_week += 1
        if status == "follow_up_due":
            follow_ups_due += 1

    segment_counts = {key: 0 for key, _, _ in DASHBOARD_SEGMENTS}
    for c in contacts:
        for seg in c.get("segments", []):
            if seg in segment_counts:
                segment_counts[seg] += 1

    segments = [
        {
            "key": key,
            "label": label,
            "count": segment_counts.get(key, 0),
            "color": color,
        }
        for key, label, color in DASHBOARD_SEGMENTS
    ]

    last_synced = None
    if CONTACTS_PATH.exists():
        last_synced = datetime.fromtimestamp(
            CONTACTS_PATH.stat().st_mtime, tz=timezone.utc
        ).isoformat()

    in_queue = sum(1 for e in state.values() if e.get("in_queue"))

    return {
        "total_contacts": len(contacts),
        "contacts_added_this_week": 0,
        "drafts_ready": drafts_ready,
        "replies_received": replies,
        "replies_this_week": replies_week,
        "follow_ups_due": follow_ups_due,
        "in_queue": in_queue,
        "last_synced_at": last_synced,
        "segments": segments,
    }


def load_queue_order() -> List[str]:
    return _read_json(QUEUE_ORDER_PATH, [])


def save_queue_order(urls: List[str]) -> None:
    _write_json(QUEUE_ORDER_PATH, urls)


def add_to_queue(
    contact: Dict,
    source: str = "manual",
    note: Optional[str] = None,
) -> Dict:
    """Add contact to explicit outreach queue."""
    url = contact.get("profile_url", "")
    if not url:
        raise ValueError("Contact has no profile URL")

    now = datetime.now(timezone.utc).isoformat()
    updates: Dict[str, Any] = {
        "in_queue": True,
        "queued_at": now,
        "queue_source": source,
    }
    if note is not None:
        updates["queue_note"] = note

    update_outreach_entry(url, updates)

    order = load_queue_order()
    if url not in order:
        order.append(url)
        save_queue_order(order)

    return merge_contact(contact)


def clear_queue() -> int:
    """Remove all contacts from the outreach queue."""
    state = load_outreach_state()
    cleared = 0
    for url, entry in list(state.items()):
        if entry.get("in_queue"):
            entry["in_queue"] = False
            state[url] = entry
            cleared += 1
    save_outreach_state(state)
    save_queue_order([])
    return cleared


def remove_from_queue(profile_url: str) -> None:
    state = load_outreach_state()
    entry = state.get(profile_url, {})
    if entry:
        entry["in_queue"] = False
        state[profile_url] = entry
        save_outreach_state(state)

    order = [u for u in load_queue_order() if u != profile_url]
    save_queue_order(order)


def pick_contacts_for_prompt(prompt: str) -> List[Dict]:
    """Pick contacts matching a natural-language build prompt (LLM or local matcher)."""
    from web.queue_agent import pick_contacts_for_prompt as _pick

    contacts = load_contacts()

    def is_in_queue(url: str) -> bool:
        return bool(get_outreach_entry(url).get("in_queue"))

    def get_status(url: str) -> str:
        return compute_ui_status(get_outreach_entry(url))

    return _pick(
        prompt,
        contacts,
        is_in_queue=is_in_queue,
        get_status=get_status,
    )


def build_queue() -> Dict:
    """Return only explicitly queued contacts (separate from full Contacts list)."""
    contacts = load_contacts()
    by_url = {c.get("profile_url"): c for c in contacts if c.get("profile_url")}
    order = load_queue_order()
    items = []
    seen_urls: set = set()

    def _append(c: Dict, url: str) -> None:
        if url in seen_urls:
            return
        entry = get_outreach_entry(url)
        if not entry.get("in_queue"):
            return
        merged = merge_contact(c, resolve_notion=False)
        st = merged["status"]
        primary_action = "generate"
        if st == "draft_ready":
            primary_action = "review"
        elif st == "follow_up_due":
            primary_action = "follow_up"
        items.append({**merged, "primary_action": primary_action})
        seen_urls.add(url)

    for url in order:
        c = by_url.get(url)
        if c:
            _append(c, url)

    # Repair: in_queue but missing from order file
    repaired_order = list(order)
    for url, c in by_url.items():
        if url in seen_urls:
            continue
        if get_outreach_entry(url).get("in_queue"):
            _append(c, url)
            repaired_order.append(url)
    if repaired_order != order:
        save_queue_order(repaired_order)

    return {"items": items, "total": len(items)}


def queue_summary() -> Dict:
    q = build_queue()
    return {"in_queue": q["total"]}
