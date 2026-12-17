"""Select contacts for the outreach queue from a natural-language prompt.

Uses an LLM when OPENAI_API_KEY is set (agent-style reasoning over your network).
Falls back to local keyword/segment matching otherwise.
"""
import json
import os
import re
import urllib.error
import urllib.request
from typing import Callable, Dict, List, Optional

from web.queue_matcher import pick_contacts_for_prompt as _heuristic_pick


def _contact_summaries(contacts: List[Dict], get_status: Callable[[str], str]) -> List[Dict]:
    rows = []
    for c in contacts:
        url = c.get("profile_url", "")
        if not url:
            continue
        rows.append(
            {
                "id": c.get("id") or url,
                "name": c.get("name", ""),
                "job_title": c.get("job_title", ""),
                "company": c.get("company", ""),
                "headline": (c.get("headline") or "")[:200],
                "segments": c.get("segments", []),
                "status": get_status(url),
            }
        )
    return rows


def _parse_llm_ids(content: str) -> List[str]:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    try:
        data = json.loads(content)
        if isinstance(data, dict) and "ids" in data:
            data = data["ids"]
        if isinstance(data, list):
            return [str(x) for x in data]
    except json.JSONDecodeError:
        pass
    # Last resort: quoted id substrings
    return re.findall(r'"([a-f0-9]{16,})"', content)


def _llm_pick_ids(prompt: str, summaries: List[Dict], api_key: str) -> Optional[List[str]]:
    """Ask OpenAI to pick contact ids matching the user's outreach intent."""
    system = (
        "You help pick LinkedIn contacts for a networking outreach queue. "
        "Given the user's request and a JSON list of contacts, return ONLY valid JSON: "
        '{"ids": ["id1", "id2", ...]} using contact id fields from the list. '
        "Prefer people not already sent/replied unless the user asks otherwise. "
        "Respect counts in the prompt (e.g. '3 PMs' → exactly 3 ids). "
        "Never invent ids."
    )
    user = json.dumps(
        {"request": prompt, "contacts": summaries[:400]},
        ensure_ascii=False,
    )
    body = json.dumps(
        {
            "model": os.getenv("OPENAI_QUEUE_MODEL", "gpt-4o-mini"),
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    choices = payload.get("choices") or []
    if not choices:
        return None
    content = choices[0].get("message", {}).get("content") or ""
    ids = _parse_llm_ids(content)
    return ids if ids else None


def pick_contacts_for_prompt(
    prompt: str,
    contacts: List[Dict],
    *,
    is_in_queue: Callable[[str], bool],
    get_status: Callable[[str], str],
) -> List[Dict]:
    """Agent-style or heuristic contact selection for queue build."""
    pool = [c for c in contacts if c.get("profile_url") and not is_in_queue(c["profile_url"])]
    if not pool:
        return []

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key:
        from web.state import contact_id

        for c in pool:
            if not c.get("id"):
                c = {**c, "id": contact_id(c)}

        summaries = _contact_summaries(pool, get_status)
        picked_ids = _llm_pick_ids(prompt, summaries, api_key)
        if picked_ids:
            by_id = {contact_id(c): c for c in pool}
            by_url = {c["profile_url"]: c for c in pool}
            ordered: List[Dict] = []
            seen = set()
            for pid in picked_ids:
                c = by_id.get(pid) or by_url.get(pid)
                if c and c["profile_url"] not in seen:
                    seen.add(c["profile_url"])
                    ordered.append(c)
            if ordered:
                return ordered

    return _heuristic_pick(
        prompt,
        contacts,
        is_in_queue=is_in_queue,
        get_status=get_status,
    )
