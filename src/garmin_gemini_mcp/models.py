"""Pydantic models for Garmin structured workouts and domain specifications."""

from __future__ import annotations

import re
from typing import Literal, Union

from pydantic import BaseModel, Field, model_validator

PACE_PATTERN = re.compile(r"^\d{1,2}:[0-5]\d$")

StepType = Literal["warmup", "interval", "recovery", "rest", "cooldown", "other"]
EndConditionType = Literal["time", "distance", "lap_button"]
TargetType = Literal[
    "no_target",
    "heart_rate_zone",
    "heart_rate_range",
    "power_zone",
    "power_range",
    "cadence_range",
    "pace_range",
]
SportType = Literal["running", "cycling", "swimming", "strength_training", "walking", "other"]


class WorkoutStepSpec(BaseModel):
    """Specification for a single executable workout step."""

    kind: Literal["step"] = "step"
    step_type: StepType = "interval"
    description: str | None = None

    # End condition
    end_condition: EndConditionType = "lap_button"
    duration_seconds: float | None = Field(default=None, gt=0)
    distance_meters: float | None = Field(default=None, gt=0)

    # Target
    target_type: TargetType = "no_target"
    target_zone: int | None = Field(default=None, ge=1, le=7)
    target_min: float | None = Field(default=None, ge=0)
    target_max: float | None = Field(default=None, ge=0)

    # Pace range in MM:SS format (e.g. "05:00" to "04:30")
    pace_min: str | None = Field(default=None, description="Slower pace bound MM:SS")
    pace_max: str | None = Field(default=None, description="Faster pace bound MM:SS")
    pace_unit: Literal["km", "mi"] = "km"

    @model_validator(mode="after")
    def validate_conditions_and_targets(self) -> WorkoutStepSpec:
        if self.end_condition == "time" and self.duration_seconds is None:
            raise ValueError("duration_seconds is required when end_condition='time'")
        if self.end_condition == "distance" and self.distance_meters is None:
            raise ValueError("distance_meters is required when end_condition='distance'")

        if self.target_type in ("heart_rate_zone", "power_zone"):
            if self.target_zone is None:
                raise ValueError(f"target_zone is required when target_type='{self.target_type}'")
        elif self.target_type in ("heart_rate_range", "power_range", "cadence_range"):
            if self.target_min is None or self.target_max is None:
                raise ValueError(
                    f"target_min and target_max are required when target_type='{self.target_type}'"
                )
            if self.target_min > self.target_max:
                raise ValueError("target_min must be <= target_max")
        elif self.target_type == "pace_range":
            if not self.pace_min or not self.pace_max:
                raise ValueError("pace_min and pace_max are required when target_type='pace_range'")
            if not PACE_PATTERN.match(self.pace_min) or not PACE_PATTERN.match(self.pace_max):
                raise ValueError("pace_min and pace_max must be in MM:SS format (e.g., '05:00')")

        return self


class RepeatGroupSpec(BaseModel):
    """Specification for a repeated group of workout steps."""

    kind: Literal["repeat"] = "repeat"
    iterations: int = Field(..., ge=1, le=100)
    steps: list[WorkoutStepSpec] = Field(..., min_length=1)


WorkoutItemSpec = Union[WorkoutStepSpec, RepeatGroupSpec]


class WorkoutSpec(BaseModel):
    """Top-level structured workout specification."""

    name: str = Field(..., min_length=1, max_length=200)
    sport: SportType = "running"
    description: str | None = None
    steps: list[WorkoutItemSpec] = Field(..., min_length=1)
