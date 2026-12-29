from collections import Counter

from src.config import get_shift_counts
from src.rules import is_available


def med_analyze_config(config):
    doctors = config["doctors"]
    rules = config.get("rules", {})
    qualifications = rules.get("required_qualifications", {})

    rows = []
    problems = []
    available_days = Counter()
    total_required = 0

    for day in config["days"]:
        day_count, night_count = get_shift_counts(config, day)

        required = {
            "day": day_count,
            "night": night_count
        }

        candidates = {
            shift: [
                doctor for doctor in doctors
                if is_available(doctor, day, shift)
            ]
            for shift in required
        }

        unique_ids = set()

        for shift, count in required.items():
            available = candidates[shift]
            total_required += count

            if count > 0:
                unique_ids.update(
                    doctor["id"] for doctor in available
                )

            if len(available) < count:
                problems.append(
                    f"{day} {shift}: requires {count} doctors, "
                    f"only {len(available)} available."
                )

            for qualification, minimum in qualifications.get(shift, {}).items():
                qualified = sum(
                    qualification in doctor.get("qualifications", [])
                    for doctor in available
                )

                if minimum > count:
                    problems.append(
                        f"{day} {shift}: requires {minimum} doctors "
                        f"with {qualification}, "
                        f"but only {count} shift positions."
                    )

                if qualified < minimum:
                    problems.append(
                        f"{day} {shift}: requires {minimum} doctors "
                        f"with {qualification}, only {qualified} available."
                    )

        if (
            len(candidates["day"]) >= day_count
            and len(candidates["night"]) >= night_count
            and len(unique_ids) < day_count + night_count
        ):
            problems.append(
                f"{day}: not enough different doctors "
                f"for both shifts together."
            )

        available_days.update(unique_ids)

        rows.append({
            "date": day,
            "day_required": day_count,
            "day_available": len(candidates["day"]),
            "night_required": night_count,
            "night_available": len(candidates["night"]),
            "unique_available": len(unique_ids)
        })

    total_capacity = 0
    total_minimum = 0

    for doctor in doctors:
        capacity = available_days[doctor["id"]]
        maximum = doctor.get("max_shifts")
        minimum = doctor.get("min_shifts", 0)

        if maximum is not None:
            capacity = min(capacity, maximum)

        total_capacity += capacity
        total_minimum += minimum

        if minimum > capacity:
            problems.append(
                f"{doctor['name']}: needs at least {minimum} shifts, "
                f"but can work at most {capacity}."
            )

    if total_capacity < total_required:
        problems.append(
            f"Total capacity is insufficient: "
            f"{total_capacity} of {total_required} required shifts."
        )

    if total_minimum > total_required:
        problems.append(
            f"Total minimum shifts ({total_minimum}) "
            f"exceed required shifts ({total_required})."
        )

    return {
        "days": rows,
        "problems": problems,
        "total_required": total_required,
        "total_capacity": total_capacity
    }


def med_show_diagnostics(config):
    report = med_analyze_config(config)

    print("\n--- CONFIGURATION DIAGNOSTICS ---")

    print(
        f"{'Date':<14}"
        f"{'Day avail/need':<18}"
        f"{'Night avail/need':<20}"
        f"{'Unique':>8}"
    )

    print("-" * 60)

    for row in report["days"]:
        day = f"{row['day_available']}/{row['day_required']}"
        night = f"{row['night_available']}/{row['night_required']}"

        print(
            f"{row['date']:<14}"
            f"{day:<18}"
            f"{night:<20}"
            f"{row['unique_available']:>8}"
        )

    print("-" * 60)
    print(f"Required shifts: {report['total_required']}")
    print(f"Maximum possible capacity: {report['total_capacity']}")

    if report["problems"]:
        print("\nDetected problems:")

        for problem in report["problems"]:
            print(f"- {problem}")

        print("\nNo valid schedule is possible due to these problems.")

    else:
        print("\nNo basic staffing problems detected.")
        print("Full generation is needed to verify feasibility.")