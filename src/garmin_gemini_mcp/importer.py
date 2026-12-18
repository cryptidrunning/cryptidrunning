"""4-year running history importer for Garmin Connect."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .connector import GarminConnector

RUNNING_TYPE_KEYS = {
    "running",
    "treadmill_running",
    "trail_running",
    "track_running",
    "street_running",
    "indoor_running",
}


def _parse_activity_date(activity: dict[str, Any]) -> datetime | None:
    raw = activity.get("startTimeLocal") or activity.get("startTimeGMT")
    if not raw or not isinstance(raw, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw[:19], fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _is_running_activity(activity: dict[str, Any]) -> bool:
    act_type = activity.get("activityType")
    if isinstance(act_type, dict):
        type_key = str(act_type.get("typeKey") or "").lower()
    else:
        type_key = str(act_type or "").lower()
    return type_key in RUNNING_TYPE_KEYS or "run" in type_key


def import_running_history(
    connector: GarminConnector,
    *,
    years: int = 4,
    batch_size: int = 100,
    max_activities: int = 5000,
    output_path: str | Path | None = None,
    reference_now: datetime | None = None,
) -> dict[str, Any]:
    """Import up to `years` of running activities from Garmin Connect.

    Paginates through `connector.get_activities` until reaching activities older
    than `cutoff` or exhausting available history.
    """
    now = reference_now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=365 * years)

    runs: list[dict[str, Any]] = []
    start = 0
    total_scanned = 0

    while total_scanned < max_activities:
        resp = connector.get_activities(start=start, limit=batch_size)
        batch = resp.get("data") if isinstance(resp, dict) else resp
        if not batch or not isinstance(batch, list):
            break

        reached_cutoff = False
        for act in batch:
            total_scanned += 1
            dt = _parse_activity_date(act)
            if dt is not None and dt < cutoff:
                reached_cutoff = True
                break
            if _is_running_activity(act):
                runs.append(act)

        if reached_cutoff or len(batch) < batch_size:
            break
        start += batch_size

    payload: dict[str, Any] = {
        "imported_at": now.isoformat(),
        "years": years,
        "cutoff_date": cutoff.date().isoformat(),
        "total_scanned": total_scanned,
        "run_count": len(runs),
        "activities": runs,
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return payload
