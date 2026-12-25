from src.config import load_config
from src.controller import PlannerController
from src.logging_utils import create_logger, close_logger


def main():
    try:
        config = load_config("config/stress_test.json")

    except (OSError, ValueError, OverflowError) as error:
        print(f"Configuration error: {error}")
        return

    logger, log_path = create_logger()

    controller = PlannerController(config, logger)

    logger.info("Application started")

    print(f"Log file: {log_path}")

    try:
        while True:
            print("\n" + "=" * 40)
            print("       HOSPITAL SHIFT PLANNER")
            print("=" * 40)

            status = controller.get_status()

            print(f"Status: {status['state']}")
            print(f"Found schedules: {status['count']}")

            print("-" * 40)
            print("1. Start generation")
            print("2. Show status")
            print("3. Pause")
            print("4. Resume")
            print("5. Restart")
            print("6. Stop")
            print("7. Show best schedule")
            print("8. Exit")

            choice = input("\nSelect option: ").strip()

            if choice == "1":
                controller.start()

            elif choice == "2":
                status = controller.get_status()

                print(f"\nStatus: {status['state']}")
                print(f"Schedules: {status['count']}")
                print(f"Best score: {status['best_score']}")

                print("\nWORKER STATUS")
                print("-" * 44)

                print(f"{'Worker':<8}{'PID':<10}{'State':<12}{'Results':>14}")

                for worker_id, worker in sorted(
                    status["workers"].items()
                ):
                    print(
                        f"{worker_id:<8}"
                        f"{worker['pid']:<10}"
                        f"{worker['state']:<12}"
                        f"{worker['count']:>14}"
                    )

                if status["error"]:
                    print(f"Error: {status['error']}")

            elif choice == "3":
                controller.pause()

            elif choice == "4":
                controller.resume()

            elif choice == "5":
                controller.restart()

            elif choice == "6":
                controller.stop()

            elif choice == "7":
                status = controller.get_status()
                schedule = status["best_schedule"]

                if schedule is None:
                    print("No schedule found.")
                    continue

                names = {
                    doctor["id"]: doctor["name"]
                    for doctor in config["doctors"]
                }

                print(f"\nBest score: {status['best_score']}")

                for day, shifts in schedule.items():
                    print(f"\n{day}:")

                    for shift, doctors in shifts.items():
                        assigned = ", ".join(
                            names[doctor_id] for doctor_id in doctors
                        )

                        print(f"  {shift}: {assigned}")

            elif choice == "8":
                break

            else:
                print("Invalid option.")

    finally:
        controller.stop()
        logger.info("Application closed")
        close_logger(logger)


if __name__ == "__main__":
    main()