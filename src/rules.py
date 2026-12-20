def is_available(doctor, day, shift):
    unavailable_days = doctor.get("unavailable_days", [])
    allowed_shifts = doctor.get("allowed_shifts", ["day", "night"])

    if day in unavailable_days:
        return False

    if shift not in allowed_shifts:
        return False

    return True