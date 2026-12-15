#!/usr/bin/env python3
"""Read-only GitHub queue observer for Ashraf AI Bridge.

This bootstrap intentionally does NOT launch OpenCode or execute task content.
It validates queued task envelopes and records task IDs locally for review.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

API = "https://api.github.com"
EXPECTED_OWNER = "ashrafmageed-lab"
EXPECTED_REPO = "Ashraf-AI-Bridge"
QUEUE_LABEL = "bridge:queued"
SUPPORTED_VERSION = "1"
SUPPORTED_TASK_TYPES = {"inspect_workspace"}
MAX_BODY = 64 * 1024


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_utc(value: object) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("timestamp must be UTC ISO-8601 ending in Z")
    parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    if parsed.utcoffset() is None:
        raise ValueError("timestamp must include UTC timezone")
    return parsed


def api_get(path: str, token: str) -> object:
    request = urllib.request.Request(
        API + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Ashraf-AI-Bridge-Worker/0.1",
        },
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError("GitHub response exceeded size limit")
    return json.loads(raw.decode("utf-8"))


def extract_payload(body: str) -> dict:
    if len(body.encode("utf-8")) > MAX_BODY:
        raise ValueError("issue body exceeds size limit")
    matches = re.findall(r"```json\s*(\{.*?\})\s*```", body, flags=re.I | re.S)
    if len(matches) != 1:
        raise ValueError("expected exactly one fenced JSON task object")
    payload = json.loads(matches[0])
    if not isinstance(payload, dict):
        raise ValueError("task payload must be a JSON object")
    return payload


def validate_task(issue: dict, payload: dict, workspace_aliases: set[str]) -> str:
    required = {
        "protocol_version", "task_id", "task_type", "created_at",
        "expires_at", "workspace_id", "inputs", "requested_outputs", "approval",
    }
    if set(payload) != required:
        raise ValueError("task has missing or unknown top-level fields")
    if payload["protocol_version"] != SUPPORTED_VERSION:
        raise ValueError("unsupported protocol version")
    task_id = str(UUID(str(payload["task_id"])))
    if payload["task_type"] not in SUPPORTED_TASK_TYPES:
        raise ValueError("unsupported task type")
    if not isinstance(payload["inputs"], dict) or payload["inputs"]:
        raise ValueError("initial inspect_workspace inputs must be an empty object")
    if payload["workspace_id"] not in workspace_aliases:
        raise ValueError("workspace_id is not locally allowlisted")
    if not isinstance(payload["requested_outputs"], list) or not all(
        item in {"summary", "evidence"} for item in payload["requested_outputs"]
    ):
        raise ValueError("unsupported requested_outputs")
    approval = payload["approval"]
    if not isinstance(approval, dict) or set(approval) != {"required", "approval_reference"}:
        raise ValueError("invalid approval object")
    if approval["required"] is not True or approval["approval_reference"] is not None:
        raise ValueError("initial worker accepts review-only tasks; approval is not implemented")
    created = parse_utc(payload["created_at"])
    expires = parse_utc(payload["expires_at"])
    now = utc_now()
    if created > now or expires <= now or expires <= created:
        raise ValueError("task timestamps are invalid, future-dated, or expired")
    if issue.get("state") != "open":
        raise ValueError("issue is not open")
    labels = {item.get("name") for item in issue.get("labels", [])}
    if QUEUE_LABEL not in labels:
        raise ValueError("issue is not queued")
    if issue.get("pull_request"):
        raise ValueError("pull requests are not tasks")
    if task_id not in issue.get("body", ""):
        raise ValueError("task ID is not present in issue body")
    return task_id


def init_db(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("""
        CREATE TABLE IF NOT EXISTS observed_tasks (
            task_id TEXT PRIMARY KEY,
            issue_number INTEGER NOT NULL,
            first_seen_utc TEXT NOT NULL,
            validation TEXT NOT NULL
        )
    """)
    db.commit()
    return db


def run_once(config: dict, token: str, db: sqlite3.Connection) -> int:
    owner = config.get("owner")
    repo = config.get("repository")
    if owner != EXPECTED_OWNER or repo != EXPECTED_REPO:
        raise ValueError("configuration repository identity does not match the pinned repository")
    aliases = config.get("workspace_aliases")
    if not isinstance(aliases, list) or not aliases or not all(isinstance(x, str) and x for x in aliases):
        raise ValueError("configure at least one non-empty workspace alias")
    issues = api_get(f"/repos/{EXPECTED_OWNER}/{EXPECTED_REPO}/issues?state=open&labels={QUEUE_LABEL}&per_page=30", token)
    if not isinstance(issues, list):
        raise ValueError("unexpected GitHub issues response")
    observed = 0
    for issue in issues:
        try:
            payload = extract_payload(issue.get("body") or "")
            task_id = validate_task(issue, payload, set(aliases))
            existing = db.execute("SELECT 1 FROM observed_tasks WHERE task_id=?", (task_id,)).fetchone()
            if existing:
                print(f"ALREADY_OBSERVED issue=#{issue.get('number')} task_id={task_id}")
                continue
            db.execute(
                "INSERT INTO observed_tasks(task_id, issue_number, first_seen_utc, validation) VALUES(?,?,?,?)",
                (task_id, int(issue["number"]), utc_now().isoformat(), "validated_review_only"),
            )
            db.commit()
            observed += 1
            print(f"VALIDATED_REVIEW_ONLY issue=#{issue.get('number')} task_id={task_id}")
        except Exception as exc:
            print(f"REJECTED_OR_NEEDS_REVIEW issue=#{issue.get('number')} reason={type(exc).__name__}: {exc}")
    print(f"SUMMARY queued_seen={len(issues)} newly_observed={observed} execution_enabled=false")
    return observed


def main() -> int:
    parser = argparse.ArgumentParser(description="Ashraf AI Bridge read-only queue observer")
    parser.add_argument("--config", default="config.json", help="path to local non-secret JSON config")
    parser.add_argument("--state-db", default="bridge_state.sqlite3", help="local task receipt database")
    parser.add_argument("--once", action="store_true", help="poll exactly once")
    args = parser.parse_args()
    token = os.environ.get("ASHRAF_BRIDGE_GITHUB_TOKEN")
    if not token:
        print("ERROR: ASHRAF_BRIDGE_GITHUB_TOKEN is not set; no action taken", file=sys.stderr)
        return 2
    config_path = Path(args.config).resolve()
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("config root must be an object")
        db = init_db(Path(args.state_db).resolve())
        interval = config.get("poll_interval_seconds", 60)
        if not isinstance(interval, int) or not 30 <= interval <= 900:
            raise ValueError("poll_interval_seconds must be an integer from 30 to 900")
        while True:
            run_once(config, token, db)
            if args.once:
                break
            time.sleep(interval)
        db.close()
        return 0
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError, sqlite3.Error) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
