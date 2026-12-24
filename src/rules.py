from collections import Counter
from src.calendar_utils import (
    get_weekday,
    is_in_period,
    get_week_key
)
def is_available(doctor, day, shift):
    unavailable_days = doctor.get("unavailable_days", [])
    unavailable_dates = doctor.get("unavailable_dates", [])
    unavailable_periods = doctor.get("unavailable_periods", [])
    allowed_shifts = doctor.get("allowed_shifts", ["day", "night"])

    exceptions = doctor.get("weekday_exceptions", [])
    shift_periods = doctor.get("shift_periods", [])

    if get_weekday(day) in unavailable_days and day not in exceptions:
        return False

    if day in unavailable_dates:
        return False

    for period in unavailable_periods:
        if is_in_period(day, period):
            return False

    if shift not in allowed_shifts:
        return False

    for period in shift_periods:
        if is_in_period(day, period):
            if shift not in period["allowed_shifts"]:
                return False

    return True


def check_shift_limits(schedule, doctors,complete=True):
    counts = Counter()

    for shifts in schedule.values():
        for shift in shifts.values():
            counts.update(shift)

    for doctor in doctors:
        doctor_id = doctor["id"]

        minimum = doctor.get("min_shifts", 0)
        maximum = doctor.get("max_shifts")

        if complete and counts[doctor_id] < minimum:
            return False

        if maximum is not None and counts[doctor_id] > maximum:
            return False

    return True


def check_rest_periods(schedule, days):
    for previous_day, current_day in zip(days, days[1:]):
        previous_night = schedule[previous_day]["night"]
        current_day_shift = schedule[current_day]["day"]

        for doctor_id in previous_night:
            if doctor_id in current_day_shift:
                return False

    return True

def check_qualifications(shift, doctors, requirements):
    for qualification, minimum in requirements.items():
        count = 0

        for doctor in doctors:
            if doctor["id"] in shift:
                if qualification in doctor.get("qualifications", []):
                    count += 1

        if count < minimum:
            return False

    return True

def check_relationships(shift, rules, day=None):
    for first, second in rules.get("forbidden_pairs", []):
        if first in shift and second in shift:
            return False

    for requirement in rules.get("required_partners", []):
        doctor_id = requirement["doctor_id"]
        partners = requirement["any_of"]

        if doctor_id in shift:
            if not any(partner in shift for partner in partners):
                return False

    for requirement in rules.get("pair_allowed_weekdays", []):
        first, second = requirement["pair"]

        if first in shift and second in shift:
            if day is None:
                raise ValueError("Missing day for relationship rule")

            if get_weekday(day) not in requirement["allowed_weekdays"]:
                return False

    return True

def check_consecutive_shifts(schedule, doctors, days):
    for doctor in doctors:
        doctor_id = doctor["id"]

        max_days = doctor.get("max_consecutive_days")
        max_nights = doctor.get("max_consecutive_nights")

        work_streak = 0
        night_streak = 0

        for day in days:
            shifts = schedule[day]

            if doctor_id in shifts["day"] or doctor_id in shifts["night"]:
                work_streak += 1
            else:
                work_streak = 0

            if doctor_id in shifts["night"]:
                night_streak += 1
            else:
                night_streak = 0

            if max_days is not None and work_streak > max_days:
                return False

            if max_nights is not None and night_streak > max_nights:
                return False

    return True

def check_weekly_limits(schedule, doctors, days,complete=True):
    if not any(doctor.get("weekly_limits") for doctor in doctors):
        return True

    weeks = {}

    for day in days:
        week = get_week_key(day)
        weeks.setdefault(week, []).append(day)

    for doctor in doctors:
        limits = doctor.get("weekly_limits", {})

        if not limits:
            continue

        for week_days in weeks.values():
            counts = {
                "day": 0,
                "night": 0,
                "total": 0
            }

            for day in week_days:
                for shift in ["day", "night"]:
                    if doctor["id"] in schedule[day][shift]:
                        counts[shift] += 1
                        counts["total"] += 1

            for shift, limit in limits.items():
                minimum = limit.get("min", 0)
                maximum = limit.get("max")

                if complete and counts[shift] < minimum:
                    return False

                if maximum is not None:
                    if counts[shift] > maximum:
                        return False

    return True