def calculate_preference_score(schedule, doctors):
    preferences = {
        doctor["id"]: doctor.get("preferred_shifts", [])
        for doctor in doctors
    }

    score = 0

    for shifts in schedule.values():
        for shift, assigned_doctors in shifts.items():
            for doctor_id in assigned_doctors:
                if shift in preferences[doctor_id]:
                    score += 1

    return score