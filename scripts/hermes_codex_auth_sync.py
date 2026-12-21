#!/usr/bin/env python3
"""Keep Hermes's Codex OAuth store aligned with the local Codex OAuth store.

The launchd job runs this every minute. It intentionally never prints token
values; logs include only timestamps, account ids, and expiry estimates.
"""

from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HOME = Path.home()
CODEX_AUTH = HOME / ".codex" / "auth.json"
HERMES_AUTH = HOME / ".hermes" / "auth.json"
STATE_PATH = HOME / ".hermes" / "codex_auth_sync_state.json"
LOG_PATH = HOME / ".hermes" / "logs" / "codex_auth_sync.log"


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None = None) -> str:
    return (dt or now()).astimezone().isoformat(timespec="seconds")


def log(message: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    line = f"{iso()} {message}"
    print(line)
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_secure(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp.{os.getpid()}")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)
    path.chmod(0o600)


def jwt_exp(access_token: str) -> int | None:
    try:
        payload = access_token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload.encode("ascii")))
        exp = claims.get("exp")
        return int(exp) if exp else None
    except Exception:
        return None


def token_hours_remaining(access_token: str) -> float | None:
    exp = jwt_exp(access_token)
    if not exp:
        return None
    return round((exp - now().timestamp()) / 3600, 1)


def load_codex_tokens() -> tuple[dict[str, Any], str | None]:
    if not CODEX_AUTH.exists():
        raise RuntimeError(f"missing {CODEX_AUTH}")
    payload = read_json(CODEX_AUTH)
    tokens = payload.get("tokens")
    if not isinstance(tokens, dict):
        raise RuntimeError("Codex auth file has no tokens object")
    if not tokens.get("access_token") or not tokens.get("refresh_token"):
        raise RuntimeError("Codex auth file is missing access_token or refresh_token")
    return dict(tokens), payload.get("last_refresh")


def load_hermes_store() -> dict[str, Any]:
    if not HERMES_AUTH.exists():
        return {"version": 1, "providers": {}}
    payload = read_json(HERMES_AUTH)
    if not isinstance(payload.get("providers"), dict):
        payload["providers"] = {}
    payload["version"] = 1
    return payload


def sync() -> None:
    codex_tokens, codex_last_refresh = load_codex_tokens()
    hermes_store = load_hermes_store()
    providers = hermes_store.setdefault("providers", {})
    current = providers.get("openai-codex") if isinstance(providers, dict) else None
    current_tokens = current.get("tokens") if isinstance(current, dict) else None

    changed = current_tokens != codex_tokens
    hours = token_hours_remaining(str(codex_tokens.get("access_token", "")))
    account_id = codex_tokens.get("account_id", "unknown")

    if changed:
        providers["openai-codex"] = {
            "tokens": codex_tokens,
            "last_refresh": codex_last_refresh or now().isoformat().replace("+00:00", "Z"),
            "auth_mode": "chatgpt",
        }
        hermes_store["active_provider"] = "openai-codex"
        hermes_store["updated_at"] = now().isoformat()
        write_json_secure(HERMES_AUTH, hermes_store)
        log(f"SYNCED account_id={account_id} access_token_remaining={hours}h")
    else:
        log(f"CHECK account_id={account_id} access_token_remaining={hours}h")

    write_json_secure(
        STATE_PATH,
        {
            "checked_at": iso(),
            "last_reason": "synced" if changed else "ok",
            "last_synced": iso() if changed else None,
            "account_id": account_id,
            "access_token_hours_remaining": hours,
            "refreshed": changed,
        },
    )


def main() -> int:
    try:
        sync()
        return 0
    except Exception as exc:
        log(f"ERROR {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
