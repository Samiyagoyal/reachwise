"""ReachWise API routes."""
import os
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from csv_workflow import main_workflow
from notion_integration import (
    get_notion_client,
    create_page_in_db,
    find_main_network_page_by_linkedin_url,
    resolve_outreach_message_for_contact,
    save_outreach_draft_for_contact,
    MAIN_NETWORK_DB_ID,
)
from outreach_generator import generate_outreach_message, load_guidelines
from profile_loader import load_profile_from_file
from web import jobs, state

router = APIRouter(prefix="/api")

ROOT = Path(__file__).resolve().parent.parent
PROFILE_PATH = ROOT / "my_profile.txt"
GUIDELINES_PATH = ROOT / "outreach_guidelines.txt"


def _load_my_profile() -> dict:
    if PROFILE_PATH.exists():
        return load_profile_from_file(str(PROFILE_PATH)) or {}
    return {}


@router.get("/dashboard")
def get_dashboard():
    return state.dashboard_stats()


@router.get("/contacts")
def list_contacts(
    q: Optional[str] = None,
    segment: Optional[str] = None,
    status: Optional[str] = None,
):
    contacts = state.load_contacts()
    # Full network for Contacts tab — never filter by queue; skip per-row Notion lookups.
    merged = [state.merge_contact(c, resolve_notion=False) for c in contacts]

    if q:
        ql = q.lower()
        merged = [
            m
            for m in merged
            if ql in m["name"].lower()
            or ql in m["role"].lower()
            or ql in (m.get("company") or "").lower()
        ]
    if segment:
        merged = [m for m in merged if segment in m.get("segments", [])]
    if status:
        merged = [m for m in merged if m["status"] == status]

    return {"contacts": merged, "total": len(merged)}


@router.get("/contacts/{contact_id}")
def get_contact(contact_id: str):
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")
    return state.merge_contact(contact)


@router.post("/contacts/{contact_id}/outreach/generate")
def generate_outreach(contact_id: str):
    return _generate_outreach(contact_id)


@router.post("/contacts/{contact_id}/outreach/regenerate")
def regenerate_outreach(contact_id: str):
    return _generate_outreach(contact_id)


def _generate_outreach(contact_id: str):
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")

    merged = state.merge_contact(contact)
    outreach_contact = {**contact, "queue_note": merged.get("queue_note") or ""}

    guidelines = None
    if GUIDELINES_PATH.exists():
        guidelines = load_guidelines(str(GUIDELINES_PATH))

    message = generate_outreach_message(
        _load_my_profile(), outreach_contact, guidelines
    )
    page_id, err = save_outreach_draft_for_contact(contact, message)
    if not page_id:
        raise HTTPException(502, err or "Could not save draft to Notion.")

    profile_url = contact.get("profile_url", "")
    state.update_outreach_entry(
        profile_url,
        {
            "notion_page_id": page_id,
            "status": "draft_ready",
        },
    )
    return state.merge_contact(contact)


@router.post("/contacts/{contact_id}/outreach/mark-sent")
def mark_sent(contact_id: str):
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")

    now = datetime.now(timezone.utc)
    due = now + timedelta(days=state.FOLLOW_UP_DAYS)
    url = contact.get("profile_url", "")
    state.update_outreach_entry(
        url,
        {
            "status": "sent",
            "sent_at": now.isoformat(),
            "follow_up_due_at": due.isoformat(),
        },
    )
    return state.merge_contact(contact)


@router.post("/contacts/{contact_id}/outreach/mark-follow-up")
def mark_follow_up(contact_id: str):
    """Flag contact for follow-up now (shows in outreach queue immediately)."""
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")

    now = datetime.now(timezone.utc)
    url = contact.get("profile_url", "")
    existing = state.get_outreach_entry(url)
    follow_up_count = int(existing.get("follow_up_count") or 0) + 1
    updates = {
        "status": "sent",
        "follow_up_due_at": now.isoformat(),
        "follow_up_count": follow_up_count,
    }
    if not existing.get("sent_at"):
        updates["sent_at"] = now.isoformat()
    state.update_outreach_entry(url, updates)
    return state.merge_contact(contact)


@router.post("/contacts/{contact_id}/outreach/mark-replied")
def mark_replied(contact_id: str):
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")

    now = datetime.now(timezone.utc)
    url = contact.get("profile_url", "")
    state.update_outreach_entry(
        url,
        {
            "status": "replied",
            "replied_at": now.isoformat(),
        },
    )
    return state.merge_contact(contact)


@router.post("/contacts/batch/generate-outreach")
def batch_generate(body: dict):
    ids = body.get("contact_ids", [])
    results = []
    errors = []
    for cid in ids:
        try:
            r = _generate_outreach(cid)
            results.append({"id": cid, **r})
        except HTTPException as e:
            errors.append({"id": cid, "detail": e.detail})
    return {"results": results, "errors": errors}


@router.post("/contacts/batch/push-notion")
def batch_push_notion(body: dict):
    client = get_notion_client()
    if not client or not MAIN_NETWORK_DB_ID:
        raise HTTPException(502, "Notion not configured")

    ids = body.get("contact_ids", [])
    contacts = state.load_contacts()
    pushed = 0
    for cid in ids:
        contact = state.find_contact_by_id(contacts, cid)
        if not contact:
            continue
        page_id = create_page_in_db(client, MAIN_NETWORK_DB_ID, contact)
        if page_id:
            pushed += 1
            url = contact.get("profile_url", "")
            existing = state.get_outreach_entry(url)
            if not existing.get("notion_page_id"):
                state.update_outreach_entry(url, {"notion_page_id": page_id})
    return {"pushed": pushed}


@router.get("/queue")
def get_queue():
    return state.build_queue()


@router.get("/queue/summary")
def get_queue_summary():
    return state.queue_summary()


def _queue_build_from_prompt(prompt: str):
    picked = state.pick_contacts_for_prompt(prompt)
    added = []
    for c in picked:
        added.append(state.add_to_queue(c, source="prompt", note=prompt))
    return {"added": len(added), "contacts": added, "prompt": prompt}


@router.post("/queue")
def queue_post(body: dict):
    """POST /api/queue — build or clear (works even when nested paths are blocked)."""
    action = (body.get("action") or "").strip().lower()
    if action == "build":
        prompt = (body.get("prompt") or "").strip()
        if not prompt:
            raise HTTPException(400, "prompt is required")
        return _queue_build_from_prompt(prompt)
    if action == "clear":
        cleared = state.clear_queue()
        return {"cleared": cleared, "items": []}
    raise HTTPException(
        400,
        'action must be "build" (with prompt) or "clear"',
    )


@router.post("/queue/clear")
def queue_clear():
    cleared = state.clear_queue()
    return {"cleared": cleared, "items": []}


@router.post("/queue/build")
def queue_build(body: dict):
    prompt = (body.get("prompt") or "").strip()
    if not prompt:
        raise HTTPException(400, "prompt is required")
    return _queue_build_from_prompt(prompt)


@router.post("/queue/add")
def queue_add(body: dict):
    contact_id = body.get("contact_id")
    if not contact_id:
        raise HTTPException(400, "contact_id required")
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")
    note = body.get("note")
    return state.add_to_queue(contact, source="manual", note=note)


@router.delete("/queue/{contact_id}")
def queue_remove(contact_id: str):
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")
    state.remove_from_queue(contact.get("profile_url", ""))
    return {"ok": True}


@router.patch("/queue/{contact_id}/note")
def queue_update_note(contact_id: str, body: dict):
    contacts = state.load_contacts()
    contact = state.find_contact_by_id(contacts, contact_id)
    if not contact:
        raise HTTPException(404, "Contact not found")
    note = body.get("note", "")
    url = contact.get("profile_url", "")
    entry = state.get_outreach_entry(url)
    if not entry.get("in_queue"):
        state.add_to_queue(contact, source="manual")
    state.update_outreach_entry(url, {"queue_note": note})
    return state.merge_contact(contact)


def _run_import(
    connections_path: str,
    invitations_path: str,
    enrich: bool,
    max_enrich: int,
    push_notion: bool,
):
    try:
        jobs.set_import_job(status="running", processed=0, total=0, error=None)
        people = main_workflow(
            connections_path=connections_path,
            invitations_path=invitations_path,
            profile_path=str(PROFILE_PATH),
            guidelines_path=str(GUIDELINES_PATH),
            enrich=enrich,
            max_enrich=max_enrich,
            export_to_notion_flag=push_notion,
            dry_run=False,
        )
        if people:
            state.save_contacts(people)
            if push_notion:
                client = get_notion_client()
                if client:
                    for person in people:
                        url = person.get("profile_url", "")
                        if not url:
                            continue
                        pid = find_main_network_page_by_linkedin_url(client, url)
                        if pid:
                            entry = state.get_outreach_entry(url)
                            if not entry.get("notion_page_id"):
                                state.update_outreach_entry(url, {"notion_page_id": pid})
        jobs.set_import_job(
            status="completed",
            processed=len(people) if people else 0,
            total=len(people) if people else 0,
            error=None,
        )
    except Exception as e:
        jobs.set_import_job(status="failed", error=str(e))


@router.post("/import")
async def start_import(
    background_tasks: BackgroundTasks,
    enrich: bool = Form(False),
    max_enrich: int = Form(100),
    push_notion: bool = Form(False),
    connections: UploadFile = File(...),
    invitations: Optional[UploadFile] = File(None),
):
    if jobs.read_import_job().get("status") == "running":
        raise HTTPException(409, "Import already running")

    state.ensure_data_dir()
    jobs.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    conn_path = jobs.UPLOADS_DIR / "Connections.csv"
    inv_path = jobs.UPLOADS_DIR / "Invitations.csv"

    with open(conn_path, "wb") as f:
        shutil.copyfileobj(connections.file, f)

    if invitations and invitations.filename:
        with open(inv_path, "wb") as f:
            shutil.copyfileobj(invitations.file, f)
    elif (ROOT / "Invitations.csv").exists():
        shutil.copy(ROOT / "Invitations.csv", inv_path)
    else:
        inv_path.touch()

    jobs.set_import_job(status="pending", processed=0, total=0, error=None)
    background_tasks.add_task(
        _run_import,
        str(conn_path),
        str(inv_path),
        enrich,
        max_enrich,
        push_notion,
    )
    return {"ok": True, "status": "pending"}


@router.get("/import/status")
def import_status():
    return jobs.read_import_job()


@router.get("/settings")
def get_settings():
    profile_text = ""
    guidelines_text = ""
    if PROFILE_PATH.exists():
        profile_text = PROFILE_PATH.read_text(encoding="utf-8")
    if GUIDELINES_PATH.exists():
        guidelines_text = GUIDELINES_PATH.read_text(encoding="utf-8")
    return {
        "follow_up_days": state.FOLLOW_UP_DAYS,
        "notion_configured": bool(
            os.getenv("NOTION_API_KEY")
            and os.getenv("NOTION_DB_OUTREACH_MESSAGES")
        ),
        "profile_path": str(PROFILE_PATH),
        "guidelines_path": str(GUIDELINES_PATH),
        "has_profile": PROFILE_PATH.exists(),
        "has_guidelines": GUIDELINES_PATH.exists(),
    }
