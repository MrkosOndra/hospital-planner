from src.config import load_config
from src.parallel import generate_parallel_schedules
from src.preferences import calculate_preference_score


def main():
    config = load_config("config/hospital.json")

    names = {
        doctor["id"]: doctor["name"]
        for doctor in config["doctors"]
    }

    count = 0
    best_score = None
    best_schedule = None

    for schedule in generate_parallel_schedules(
        config, config.get("processes", 2)
    ):
        count += 1

        score = calculate_preference_score(
            schedule, config["doctors"]
        )

        if best_score is None or score > best_score:
            best_score = score
            best_schedule = count

        print(f"\nSchedule {count}")
        print(f"Preference score: {score}")
        print("-" * 30)

        for day, shifts in schedule.items():
            day_names = ", ".join(
                names[doctor_id] for doctor_id in shifts["day"]
            )

            night_names = ", ".join(
                names[doctor_id] for doctor_id in shifts["night"]
            )

            print(f"{day}:")
            print(f"  Day:   {day_names}")
            print(f"  Night: {night_names}")

    print(f"\nTotal schedules: {count}")

    if best_schedule is not None:
        print(f"Best schedule: {best_schedule}")
        print(f"Best score: {best_score}")


if __name__ == "__main__":
    main()