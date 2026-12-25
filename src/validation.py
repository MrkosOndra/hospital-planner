from datetime import date

from src.calendar_utils import WEEKDAYS
from src.modes import med_get_search_mode


def require_integer(value, field, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(
            f"{field} must be an integer >= {minimum}"
        )


def validate_days(days):
    if not isinstance(days, list) or not days:
        raise ValueError("Planning days must be a non-empty list")

    if any(not isinstance(day, str) for day in days):
        raise ValueError("Planning days must be strings")

    if len(set(days)) != len(days):
        raise ValueError("Duplicate planning days")

    if all(day in WEEKDAYS for day in days):
        for previous, current in zip(days, days[1:]):
            if (WEEKDAYS.index(previous) + 1) % 7 != WEEKDAYS.index(current):
                raise ValueError("Planning days must be consecutive")

        return

    dates = [date.fromisoformat(day) for day in days]

    if [day.isoformat() for day in dates] != days:
        raise ValueError("Use date format YYYY-MM-DD")

    for previous, current in zip(dates, dates[1:]):
        if (current - previous).days != 1:
            raise ValueError("Planning days must be consecutive")


def validate_config(config):
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")

    require_integer(config.get("processes", 2), "processes", 1)

    med_get_search_mode(config)

    doctors = config.get("doctors")

    if not isinstance(doctors, list) or not doctors:
        raise ValueError("At least one doctor is required")

    ids = set()

    for doctor in doctors:
        if not isinstance(doctor, dict):
            raise ValueError("Invalid doctor definition")

        doctor_id = doctor.get("id")

        require_integer(doctor_id, "Doctor ID", 1)

        if doctor_id in ids:
            raise ValueError(f"Duplicate doctor ID: {doctor_id}")

        ids.add(doctor_id)

        name = doctor.get("name")

        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Missing doctor name: {doctor_id}")

    validate_days(config.get("days"))

    shifts = config.get("shifts")

    if not isinstance(shifts, dict):
        raise ValueError("Missing shift configuration")

    require_integer(shifts.get("day"), "Day shift count")
    require_integer(shifts.get("night"), "Night shift count")

    overrides = config.get("shifts_by_weekday", {})

    if not isinstance(overrides, dict):
        raise ValueError("Invalid weekday shift configuration")

    for day, shift_counts in overrides.items():
        if day not in WEEKDAYS:
            raise ValueError(f"Invalid weekday: {day}")

        if not isinstance(shift_counts, dict):
            raise ValueError(f"Invalid shift counts: {day}")

        for shift, count in shift_counts.items():
            if shift not in ["day", "night"]:
                raise ValueError(f"Invalid shift type: {shift}")

            require_integer(count, f"{day} {shift} count")

    if not isinstance(config.get("rules", {}), dict):
        raise ValueError("Invalid rules configuration")