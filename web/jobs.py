"""Import job status persisted as JSON."""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from web.state import DATA_DIR, ensure_data_dir

IMPORT_JOB_PATH = DATA_DIR / "import_job.json"
UPLOADS_DIR = DATA_DIR / "uploads"


def read_import_job() -> Dict[str, Any]:
    ensure_data_dir()
    if not IMPORT_JOB_PATH.exists():
        return {"status": "idle"}
    try:
        with open(IMPORT_JOB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"status": "idle"}


def write_import_job(data: Dict[str, Any]) -> None:
    ensure_data_dir()
    with open(IMPORT_JOB_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def set_import_job(**kwargs: Any) -> Dict[str, Any]:
    job = read_import_job()
    job.update(kwargs)
    job["updated_at"] = datetime.now(timezone.utc).isoformat()
    write_import_job(job)
    return job
