"""Privacy-safe user activity and application error logging."""
from pathlib import Path
from typing import Any
from config import DB
from database import platform_repo as repo

SENSITIVE_KEYS = {'password', 'password_hash', 'token', 'token_hash', 'secret', 'resume_text', 'raw_text'}


def _sanitize_meta(meta: dict[str, Any] | None) -> dict[str, Any]:
    if not meta:
        return {}
    clean = {}
    for k, v in meta.items():
        if any(s in str(k).casefold() for s in SENSITIVE_KEYS):
            continue
        if isinstance(v, (str, int, float, bool)) or v is None:
            clean[str(k)] = v[:200] if isinstance(v, str) else v
        elif isinstance(v, (list, tuple, set)):
            clean[str(k)] = [str(x)[:80] for x in list(v)[:20]]
        else:
            clean[str(k)] = str(v)[:200]
    return clean


def log_activity(user_id: int | None, event_type: str, feature_name: str,
                 metadata: dict[str, Any] | None = None, path: Path = DB) -> None:
    try:
        repo.insert_activity_log(user_id, event_type, feature_name, _sanitize_meta(metadata), path=path)
    except Exception:
        # Logging must never break user-facing flows.
        pass


def log_error(user_id: int | None, page_name: str, exc: BaseException, path: Path = DB) -> None:
    try:
        msg = f'{exc}'
        for sensitive in ('password', 'token_hash', 'secret'):
            if sensitive in msg.casefold():
                msg = 'Internal error (message redacted).'
                break
        repo.insert_error_log(user_id, page_name, type(exc).__name__, msg, path=path)
    except Exception:
        pass
