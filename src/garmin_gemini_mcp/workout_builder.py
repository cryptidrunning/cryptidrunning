"""Compile Pydantic WorkoutSpec models into Garmin Connect workout JSON DTOs."""

from __future__ import annotations

from typing import Any

from .models import RepeatGroupSpec, WorkoutSpec, WorkoutStepSpec

METERS_PER_KM = 1000.0
METERS_PER_MILE = 1609.344

SPORT_TYPES: dict[str, dict[str, Any]] = {
    "running": {"sportTypeId": 1, "sportTypeKey": "running"},
    "cycling": {"sportTypeId": 2, "sportTypeKey": "cycling"},
    "swimming": {"sportTypeId": 4, "sportTypeKey": "swimming"},
    "strength_training": {"sportTypeId": 5, "sportTypeKey": "strength_training"},
    "walking": {"sportTypeId": 9, "sportTypeKey": "walking"},
    "other": {"sportTypeId": 3, "sportTypeKey": "other"},
}

STEP_TYPES: dict[str, dict[str, Any]] = {
    "warmup": {"stepTypeId": 1, "stepTypeKey": "warmup"},
    "cooldown": {"stepTypeId": 2, "stepTypeKey": "cooldown"},
    "interval": {"stepTypeId": 3, "stepTypeKey": "interval"},
    "recovery": {"stepTypeId": 4, "stepTypeKey": "recovery"},
    "rest": {"stepTypeId": 5, "stepTypeKey": "rest"},
    "repeat": {"stepTypeId": 6, "stepTypeKey": "repeat"},
    "other": {"stepTypeId": 7, "stepTypeKey": "other"},
}

END_CONDITIONS: dict[str, dict[str, Any]] = {
    "lap_button": {"conditionTypeId": 1, "conditionTypeKey": "lap.button"},
    "time": {"conditionTypeId": 2, "conditionTypeKey": "time"},
    "distance": {"conditionTypeId": 3, "conditionTypeKey": "distance"},
    "iterations": {"conditionTypeId": 7, "conditionTypeKey": "iterations"},
}

TARGET_TYPES: dict[str, dict[str, Any]] = {
    "no_target": {"workoutTargetTypeId": 1, "workoutTargetTypeKey": "no.target"},
    "power_zone": {"workoutTargetTypeId": 2, "workoutTargetTypeKey": "power.zone"},
    "power_range": {"workoutTargetTypeId": 2, "workoutTargetTypeKey": "power.zone"},
    "cadence_range": {"workoutTargetTypeId": 3, "workoutTargetTypeKey": "cadence"},
    "heart_rate_zone": {"workoutTargetTypeId": 4, "workoutTargetTypeKey": "heart.rate.zone"},
    "heart_rate_range": {"workoutTargetTypeId": 4, "workoutTargetTypeKey": "heart.rate.zone"},
    "pace_range": {"workoutTargetTypeId": 6, "workoutTargetTypeKey": "pace.zone"},
}


def pace_to_mps(pace_str: str, unit: str = "km") -> float:
    """Convert MM:SS pace string (per km or per mile) into meters per second."""
    parts = pace_str.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid pace format: {pace_str!r}. Expected MM:SS.")
    minutes = int(parts[0])
    seconds = int(parts[1])
    total_seconds = minutes * 60 + seconds
    if total_seconds <= 0:
        raise ValueError("Pace must be greater than 00:00.")
    meters = METERS_PER_MILE if unit == "mi" else METERS_PER_KM
    return round(meters / total_seconds, 4)


def _compile_executable_step(step: WorkoutStepSpec, step_order: int) -> dict[str, Any]:
    """Compile a single WorkoutStepSpec into a Garmin ExecutableStepDTO."""
    end_cond = END_CONDITIONS[step.end_condition]
    end_cond_value: float | None = None
    if step.end_condition == "time":
        end_cond_value = float(step.duration_seconds)  # type: ignore[arg-type]
    elif step.end_condition == "distance":
        end_cond_value = float(step.distance_meters)  # type: ignore[arg-type]

    target_type = TARGET_TYPES[step.target_type]
    target_value_one: float | None = None
    target_value_two: float | None = None
    zone_number: int | None = None

    if step.target_type in ("heart_rate_zone", "power_zone"):
        zone_number = step.target_zone
    elif step.target_type in ("heart_rate_range", "power_range", "cadence_range"):
        target_value_one = float(step.target_min)  # type: ignore[arg-type]
        target_value_two = float(step.target_max)  # type: ignore[arg-type]
    elif step.target_type == "pace_range":
        mps_a = pace_to_mps(step.pace_min, unit=step.pace_unit)  # type: ignore[arg-type]
        mps_b = pace_to_mps(step.pace_max, unit=step.pace_unit)  # type: ignore[arg-type]
        # Garmin expects targetValueOne <= targetValueTwo (slower m/s -> faster m/s)
        target_value_one = min(mps_a, mps_b)
        target_value_two = max(mps_a, mps_b)

    dto: dict[str, Any] = {
        "type": "ExecutableStepDTO",
        "stepId": None,
        "stepOrder": step_order,
        "childStepId": None,
        "description": step.description,
        "stepType": STEP_TYPES[step.step_type],
        "endCondition": end_cond,
        "endConditionValue": end_cond_value,
        "targetType": target_type,
        "targetValueOne": target_value_one,
        "targetValueTwo": target_value_two,
        "zoneNumber": zone_number,
    }
    return dto


def _compile_repeat_group(group: RepeatGroupSpec, step_order: int) -> dict[str, Any]:
    """Compile a RepeatGroupSpec into a Garmin RepeatGroupDTO."""
    child_steps = [
        _compile_executable_step(child, idx + 1) for idx, child in enumerate(group.steps)
    ]
    return {
        "type": "RepeatGroupDTO",
        "stepId": None,
        "stepOrder": step_order,
        "stepType": STEP_TYPES["repeat"],
        "numberOfIterations": group.iterations,
        "smartRepeat": False,
        "endCondition": END_CONDITIONS["iterations"],
        "endConditionValue": float(group.iterations),
        "workoutSteps": child_steps,
    }


def build_garmin_workout(spec: WorkoutSpec) -> dict[str, Any]:
    """Compile a WorkoutSpec into the Garmin Connect workout creation JSON payload."""
    compiled_steps: list[dict[str, Any]] = []
    for idx, item in enumerate(spec.steps, start=1):
        if isinstance(item, RepeatGroupSpec):
            compiled_steps.append(_compile_repeat_group(item, idx))
        else:
            compiled_steps.append(_compile_executable_step(item, idx))

    sport = SPORT_TYPES[spec.sport]
    payload: dict[str, Any] = {
        "workoutName": spec.name,
        "description": spec.description or "",
        "sportType": sport,
        "workoutSegments": [
            {
                "segmentOrder": 1,
                "sportType": sport,
                "workoutSteps": compiled_steps,
            }
        ],
    }
    return payload
