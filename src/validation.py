from datetime import date

from src.calendar_utils import WEEKDAYS
from src.modes import med_get_search_mode


SHIFT_TYPES = ("day", "night")


def require_integer(value, field, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")


def _require_list(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list")


def _require_dict(value, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")


def _validate_strings(values, field, allowed=None):
    _require_list(values, field)

    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must contain non-empty strings")

        if allowed is not None and value not in allowed:
            raise ValueError(f"Invalid value in {field}: {value}")


def _parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format")

    try:
        result = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Invalid date in {field}: {value}") from None

    if result.isoformat() != value:
        raise ValueError(f"{field} must use YYYY-MM-DD format")

    return result


def _validate_dates(values, field, legacy_days):
    _require_list(values, field)

    for value in values:
        if legacy_days and value in WEEKDAYS:
            continue

        _parse_date(value, field)

        if legacy_days:
            raise ValueError(f"{field} requires date-based planning")


def _validate_periods(periods, field, legacy_days, with_shifts=False):
    _require_list(periods, field)

    if periods and legacy_days:
        raise ValueError(f"{field} requires date-based planning")

    for period in periods:
        _require_dict(period, field)

        start = _parse_date(period.get("from"), f"{field}.from")
        end = _parse_date(period.get("to"), f"{field}.to")

        if start > end:
            raise ValueError(f"{field}: from must not be after to")

        if with_shifts:
            _validate_strings(
                period.get("allowed_shifts"),
                f"{field}.allowed_shifts",
                SHIFT_TYPES
            )


def _validate_bounds(minimum, maximum, field):
    require_integer(minimum, f"{field} minimum")

    if maximum is not None:
        require_integer(maximum, f"{field} maximum")

        if minimum > maximum:
            raise ValueError(f"{field}: minimum must not exceed maximum")


def _validate_doctor(doctor, legacy_days):
    field = f"Doctor {doctor['id']}"

    _validate_strings(
        doctor.get("unavailable_days", []),
        f"{field}.unavailable_days", WEEKDAYS
    )

    for key in ("unavailable_dates", "weekday_exceptions"):
        _validate_dates(
            doctor.get(key, []),
            f"{field}.{key}",
            legacy_days
        )

    for key in ("allowed_shifts", "preferred_shifts"):
        _validate_strings(
            doctor.get(key, []),
            f"{field}.{key}",
            SHIFT_TYPES
        )

    _validate_strings(
        doctor.get("qualifications", []),
        f"{field}.qualifications"
    )

    _validate_periods(
        doctor.get("unavailable_periods", []),
        f"{field}.unavailable_periods", legacy_days
    )

    _validate_periods(
        doctor.get("shift_periods", []),
        f"{field}.shift_periods", legacy_days, with_shifts=True
    )

    _validate_bounds(
        doctor.get("min_shifts", 0),
        doctor.get("max_shifts"),
        f"{field}.shifts"
    )

    for key in ("max_consecutive_days", "max_consecutive_nights"):
        value = doctor.get(key)

        if value is not None:
            require_integer(value, f"{field}.{key}")

    weekly = doctor.get("weekly_limits", {})
    _require_dict(weekly, f"{field}.weekly_limits")

    if weekly and legacy_days:
        raise ValueError("Weekly limits require date-based planning")

    for shift, limits in weekly.items():
        if shift not in ("day", "night", "total"):
            raise ValueError(f"Invalid weekly limit type: {shift}")

        _require_dict(
            limits, f"{field}.weekly_limits.{shift}"
        )

        for key in limits:
            if key not in ("min", "max"):
                raise ValueError(f"Invalid weekly limit field: {key}")

        _validate_bounds(
            limits.get("min", 0),
            limits.get("max"),
            f"{field}.weekly_limits.{shift}"
        )


def _validate_doctor_id(value, ids, field):
    require_integer(value, field, 1)

    if value not in ids:
        raise ValueError(f"Unknown doctor ID in {field}: {value}")


def _validate_pair(pair, ids, field):
    _require_list(pair, field)

    if len(pair) != 2:
        raise ValueError(f"{field} must contain exactly two doctor IDs")

    for doctor_id in pair:
        _validate_doctor_id(doctor_id, ids, field)

    if pair[0] == pair[1]:
        raise ValueError(f"{field} must contain two different doctors")


def _validate_rules(rules, ids):
    _require_dict(rules, "rules")

    if type(rules.get("no_day_after_night", False)) is not bool:
        raise ValueError("no_day_after_night must be a boolean")

    qualifications = rules.get("required_qualifications", {})
    _require_dict(qualifications, "required_qualifications")

    for shift, requirements in qualifications.items():
        if shift not in SHIFT_TYPES:
            raise ValueError(f"Invalid qualification shift: {shift}")

        _require_dict(
            requirements, f"required_qualifications.{shift}"
        )

        for qualification, minimum in requirements.items():
            if not isinstance(qualification, str) or not qualification.strip():
                raise ValueError("Qualification name must not be empty")

            require_integer(
                minimum, f"Qualification {qualification}"
            )

    forbidden_pairs = rules.get("forbidden_pairs", [])
    _require_list(forbidden_pairs, "forbidden_pairs")

    for pair in forbidden_pairs:
        _validate_pair(pair, ids, "forbidden_pairs")

    required_partners = rules.get("required_partners", [])
    _require_list(required_partners, "required_partners")

    for requirement in required_partners:
        _require_dict(requirement, "required_partners")

        doctor_id = requirement.get("doctor_id")

        _validate_doctor_id(
            doctor_id, ids, "required_partners.doctor_id"
        )

        partners = requirement.get("any_of")
        _require_list(partners, "required_partners.any_of")

        if not partners:
            raise ValueError("required_partners.any_of must not be empty")

        for partner in partners:
            _validate_doctor_id(
                partner, ids, "required_partners.any_of"
            )

            if partner == doctor_id:
                raise ValueError("A doctor cannot be their own partner")

    weekday_pairs = rules.get("pair_allowed_weekdays", [])
    _require_list(weekday_pairs, "pair_allowed_weekdays")

    for requirement in weekday_pairs:
        _require_dict(requirement, "pair_allowed_weekdays")

        _validate_pair(
            requirement.get("pair"),
            ids,
            "pair_allowed_weekdays.pair"
        )

        _validate_strings(
            requirement.get("allowed_weekdays"),
            "pair_allowed_weekdays.allowed_weekdays",
            WEEKDAYS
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

    days = config.get("days")
    validate_days(days)

    legacy_days = all(day in WEEKDAYS for day in days)

    for doctor in doctors:
        _validate_doctor(doctor, legacy_days)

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
            if shift not in SHIFT_TYPES:
                raise ValueError(f"Invalid shift type: {shift}")

            require_integer(count, f"{day} {shift} count")

    if not isinstance(config.get("rules", {}), dict):
        raise ValueError("Invalid rules configuration")

    _validate_rules(config.get("rules", {}), ids)