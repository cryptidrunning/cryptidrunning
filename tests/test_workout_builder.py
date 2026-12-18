"""Unit tests for models.py and workout_builder.py."""

import pytest

from garmin_gemini_mcp.models import RepeatGroupSpec, WorkoutSpec, WorkoutStepSpec
from garmin_gemini_mcp.workout_builder import build_garmin_workout, pace_to_mps


def test_pace_to_mps():
    # 5:00/km = 1000m / 300s = 3.3333 m/s
    assert pace_to_mps("05:00", "km") == pytest.approx(3.3333, rel=1e-3)
    # 8:00/mi = 1609.344m / 480s = 3.3528 m/s
    assert pace_to_mps("08:00", "mi") == pytest.approx(3.3528, rel=1e-3)


def test_workout_step_validation_errors():
    with pytest.raises(ValueError, match="duration_seconds"):
        WorkoutStepSpec(end_condition="time")
    with pytest.raises(ValueError, match="distance_meters"):
        WorkoutStepSpec(end_condition="distance")
    with pytest.raises(ValueError, match="target_zone"):
        WorkoutStepSpec(target_type="heart_rate_zone")
    with pytest.raises(ValueError, match="MM:SS"):
        WorkoutStepSpec(target_type="pace_range", pace_min="5:0", pace_max="04:30")


def test_build_garmin_workout_full_dto():
    spec = WorkoutSpec(
        name="5x1K Threshold",
        sport="running",
        description="Warmup, 5x1K at threshold pace, cooldown",
        steps=[
            WorkoutStepSpec(
                step_type="warmup",
                end_condition="time",
                duration_seconds=600,
                target_type="heart_rate_zone",
                target_zone=2,
            ),
            RepeatGroupSpec(
                iterations=5,
                steps=[
                    WorkoutStepSpec(
                        step_type="interval",
                        end_condition="distance",
                        distance_meters=1000,
                        target_type="pace_range",
                        pace_min="04:15",
                        pace_max="04:00",
                        pace_unit="km",
                    ),
                    WorkoutStepSpec(
                        step_type="recovery",
                        end_condition="time",
                        duration_seconds=90,
                        target_type="heart_rate_range",
                        target_min=120,
                        target_max=140,
                    ),
                ],
            ),
            WorkoutStepSpec(
                step_type="cooldown",
                end_condition="lap_button",
                target_type="cadence_range",
                target_min=165,
                target_max=180,
            ),
        ],
    )

    dto = build_garmin_workout(spec)
    assert dto["workoutName"] == "5x1K Threshold"
    assert dto["sportType"]["sportTypeKey"] == "running"
    steps = dto["workoutSegments"][0]["workoutSteps"]
    assert len(steps) == 3

    # Warmup
    assert steps[0]["type"] == "ExecutableStepDTO"
    assert steps[0]["endCondition"]["conditionTypeKey"] == "time"
    assert steps[0]["endConditionValue"] == 600.0
    assert steps[0]["zoneNumber"] == 2

    # Repeat group
    assert steps[1]["type"] == "RepeatGroupDTO"
    assert steps[1]["numberOfIterations"] == 5
    interval = steps[1]["workoutSteps"][0]
    assert interval["targetType"]["workoutTargetTypeKey"] == "pace.zone"
    # 04:15/km (3.9216 m/s) < 04:00/km (4.1667 m/s)
    assert interval["targetValueOne"] < interval["targetValueTwo"]
    assert interval["targetValueOne"] == pytest.approx(3.9216, rel=1e-3)
    assert interval["targetValueTwo"] == pytest.approx(4.1667, rel=1e-3)

    # Cooldown
    assert steps[2]["endCondition"]["conditionTypeKey"] == "lap.button"
    assert steps[2]["targetType"]["workoutTargetTypeKey"] == "cadence"
    assert steps[2]["targetValueOne"] == 165.0
    assert steps[2]["targetValueTwo"] == 180.0
