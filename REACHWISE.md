# ReachWise Web UI

Thin web shell over the existing LinkedIn CSV pipeline.

## Quick start

```bash
# From project root
pip install -r requirements.txt

# Optional: seed contacts from existing CSVs (no browser)
python -c "
from csv_processor import process_csv_files
from segmentation import attach_segments
from web.state import save_contacts
people = attach_segments(process_csv_files('Connections.csv', 'Invitations.csv'))
save_contacts(people)
print(f'Seeded {len(people)} contacts')
"

# Build frontend
cd frontend && npm install && npm run build && cd ..

# Run API + UI (single process)
python -m uvicorn web.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000

## Development

```bash
# Terminal 1 — API
python -m uvicorn web.main:app --reload --port 8000

# Terminal 2 — frontend dev server (proxies /api)
cd frontend && npm run dev
```

## Environment

Uses existing `.env`:

- `NOTION_API_KEY`, `NOTION_DB_OUTREACH_MESSAGES` — required for **Generate outreach** (draft saved as a row in the **Outreach Messages** table)
- `REACHWISE_SECRET` — optional; if set, API requires `Authorization: Bearer <secret>`
- `FOLLOW_UP_DAYS` — default `7` for follow-up due after mark-sent

Share the **Outreach Messages** database with your Notion integration (Can edit).

## Contacts vs outreach queue

- **Contacts** tab — your full imported network (everyone in `data/contacts.json`). Search and segment filters apply here only.
- **Outreach queue** tab — only people you explicitly add via prompt or “Add contact”. Never auto-filled from status.

Restart the server after updates (`./scripts/restart_reachwise.sh`) if behavior looks stale.

## Outreach queue

The queue is **explicit** — contacts are not auto-added by status.

1. **Build queue** — type a prompt (e.g. `3 Columbia PMs at Google`); matching contacts are added (no auto-generate). The prompt is saved as each row’s **queue note** for Generate.
2. **Clear queue** — removes all queued contacts at once.
3. **Add contact** — search and add manually.
4. **Queue note** — per-row note shapes **Generate** copy.
5. **Delete** — removes one contact from queue (`in_queue: false`).

Data:

- `data/outreach_state.json` — `in_queue`, `queue_note`, `queued_at`, `queue_source` per profile URL
- `data/queue_order.json` — display order

## Outreach behavior

- Draft text is stored **only in the Outreach Messages** Notion table, not locally.
- Regenerate updates the same row (matched by LinkedIn URL).
- `data/outreach_state.json` stores: `notion_page_id` (Outreach Messages row), `status`, `sent_at`, `replied_at`, `follow_up_due_at`.
- **View in Outreach Messages** opens that row inside the table (`?p=` peek), not a separate page. One row per contact (regenerate updates it).
- Optional: set `NOTION_OUTREACH_MESSAGES_VIEW_URL` in `.env` to the full URL of your Outreach Messages table (copy from browser) for best deep links.

## CLI

`python csv_workflow.py` still works unchanged.
