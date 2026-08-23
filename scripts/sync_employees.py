#!/usr/bin/env python3
"""Sync employees.csv (an HR export) into Matrix accounts via the Synapse
Admin API.

This is the one piece of custom glue this system needs — everything else
(messaging, encryption, presence, media) is handled by Synapse/Element
already. Run it whenever HR exports a fresh roster (cron, or triggered by
the HR system).

Usage:
    SYNAPSE_ADMIN_TOKEN=... python3 sync_employees.py data/employees.csv

CSV columns: employee_id,email,full_name,department,status
  status is one of: active, terminated
"""
import csv
import os
import re
import sys
import urllib.request
import urllib.error
import json

SYNAPSE_URL = os.environ.get("SYNAPSE_URL", "http://localhost:8008")
SERVER_NAME = os.environ.get("MATRIX_SERVER_NAME", "chat.kenings.local")
ADMIN_TOKEN = os.environ.get("SYNAPSE_ADMIN_TOKEN")


def _api(method: str, path: str, body: dict | None = None) -> dict:
    url = f"{SYNAPSE_URL}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {ADMIN_TOKEN}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read().decode()}") from e


def _username_for(employee_id: str) -> str:
    # Stable, predictable localparts: emp-1042, not derived from a name
    # that can change (marriage, legal name change) and break logins.
    slug = re.sub(r"[^a-z0-9]", "", employee_id.lower())
    return f"emp-{slug}"


def upsert_active_employee(employee_id: str, email: str, full_name: str, department: str) -> None:
    username = _username_for(employee_id)
    user_id = f"@{username}:{SERVER_NAME}"
    _api(
        "PUT",
        f"/_synapse/admin/v2/users/{user_id}",
        {
            "displayname": full_name,
            "threepids": [{"medium": "email", "address": email}],
            "external_ids": [],
            "admin": False,
            "deactivated": False,
        },
    )
    print(f"  ok    {user_id}  ({department})")


def deactivate_employee(employee_id: str) -> None:
    username = _username_for(employee_id)
    user_id = f"@{username}:{SERVER_NAME}"
    try:
        _api("POST", f"/_synapse/admin/v1/deactivate/{user_id}", {"erase": False})
        print(f"  deactivated  {user_id}")
    except RuntimeError as e:
        # Already deactivated / never existed — not fatal for a sync run.
        print(f"  skip  {user_id}: {e}")


def main(csv_path: str) -> None:
    if not ADMIN_TOKEN:
        sys.exit("SYNAPSE_ADMIN_TOKEN is not set — get one from an admin account "
                 "(Element: Settings > Help & About > Access Token).")

    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            status = row["status"].strip().lower()
            if status == "active":
                upsert_active_employee(
                    row["employee_id"].strip(),
                    row["email"].strip(),
                    row["full_name"].strip(),
                    row["department"].strip(),
                )
            elif status == "terminated":
                deactivate_employee(row["employee_id"].strip())
            else:
                print(f"  warn  unknown status '{status}' for {row['employee_id']}, skipping")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(f"usage: {sys.argv[0]} <employees.csv>")
    main(sys.argv[1])
