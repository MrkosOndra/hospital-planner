from threading import Thread, Event, Lock
from multiprocessing import freeze_support

from src.controller import PlannerController
from src.logging_utils import create_logger, close_logger
from src.config_menu import med_choose_config, med_edit_settings
from src.diagnostics import med_show_diagnostics


def dem_format_mode(status):
    mode = status["mode"]

    if mode == "UNLIMITED":
        return mode

    if mode == "TIMEOUT":
        return f"TIMEOUT {status['mode_value']} s"

    return f"LIMIT {status['mode_value']}"


def dem_watch_progress(
    controller, stop_event, waiting_for_input, output_lock
):
    last_update = None

    while not stop_event.wait(2):
        with output_lock:
            if not waiting_for_input.is_set():
                continue

            status = controller.get_status()

            if status["state"] == "IDLE":
                continue

            update = (
                status["run_id"],
                status["state"],
                status["count"],
                status["elapsed_seconds"]
            )

            if update == last_update:
                continue

            last_update = update

            print(
                f"\n[{status['state']}] "
                f"Schedules: {status['count']} | "
                f"Time: {status['elapsed_seconds']} s | "
                f"Best score: {status['best_score']}",
                flush=True
            )

            if status["finish_reason"] is not None:
                print(f"Reason: {status['finish_reason']}")

            if status["error"]:
                print(f"Error: {status['error']}")


def dem_show_status(controller):
    status = controller.get_status()

    print(f"\nStatus: {status['state']}")
    print(f"Mode: {dem_format_mode(status)}")
    print(f"Schedules: {status['count']}")
    print(f"Best score: {status['best_score']}")
    print(f"Elapsed time: {status['elapsed_seconds']} s")

    if status["finish_reason"] is not None:
        print(f"Finish reason: {status['finish_reason']}")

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


def med_show_best_schedule(controller, config):
    status = controller.get_status()
    schedule = status["best_schedule"]

    if schedule is None:
        print("No schedule found.")
        return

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


def main():
    try:
        selected = med_choose_config()

    except (KeyboardInterrupt, EOFError):
        return

    if selected is None:
        return

    config, config_path = selected

    logger, log_path = create_logger()

    controller = PlannerController(config, logger)

    logger.info("Application started")
    logger.info("Configuration loaded: %s", config_path)

    print(f"Log file: {log_path}")

    monitor_stop = Event()
    waiting_for_input = Event()
    output_lock = Lock()

    monitor = Thread(
        target=dem_watch_progress,
        args=(
            controller,
            monitor_stop,
            waiting_for_input,
            output_lock
        )
    )

    monitor.start()

    try:
        while True:
            with output_lock:
                print("\n" + "=" * 44)
                print("         HOSPITAL SHIFT PLANNER")
                print("=" * 44)

                status = controller.get_status()

                print(f"Configuration: {config_path.name}")
                print(f"Doctors: {len(config['doctors'])}")
                print(f"Planning days: {len(config['days'])}")
                print(f"Processes: {config.get('processes', 2)}")

                print("-" * 44)

                print(f"Status: {status['state']}")
                print(f"Mode: {dem_format_mode(status)}")
                print(f"Found schedules: {status['count']}")
                print(f"Elapsed time: {status['elapsed_seconds']} s")

                if status["finish_reason"] is not None:
                    print(f"Reason: {status['finish_reason']}")

                print("-" * 44)
                print("1. Start generation")
                print("2. Show status")
                print("3. Pause")
                print("4. Resume")
                print("5. Restart")
                print("6. Stop")
                print("7. Show best schedule")
                print("8. Exit")
                print("9. Load configuration")
                print("10. Change generation settings")
                print("11. Analyze configuration")

                waiting_for_input.set()

                print("\nSelect option: ", end="", flush=True)

            try:
                choice = input().strip()
            finally:
                waiting_for_input.clear()

            if choice == "1":
                if not controller.start():
                    print("Generation is already active.")

            elif choice == "2":
                dem_show_status(controller)

            elif choice == "3":
                if not controller.pause():
                    print("Generation cannot be paused.")

            elif choice == "4":
                if not controller.resume():
                    print("Generation is not paused.")

            elif choice == "5":
                controller.restart()

            elif choice == "6":
                print("Stopping generation...")
                controller.stop()

            elif choice == "7":
                med_show_best_schedule(controller, config)

            elif choice == "8":
                break

            elif choice == "9":
                status = controller.get_status()

                if status["state"] in [
                    "RUNNING", "PAUSED", "STOPPING"
                ]:
                    print("Stop generation before changing configuration.")
                    continue

                selected = med_choose_config()

                if selected is not None:
                    new_config, new_path = selected

                    if controller.med_set_config(new_config):
                        config = new_config
                        config_path = new_path

                        logger.info(
                            "Configuration loaded: %s",
                            config_path
                        )

                        print("Configuration successfully changed.")

                    else:
                        print("Generation is still active.")

            elif choice == "10":
                status = controller.get_status()

                if status["state"] in [
                    "RUNNING", "PAUSED", "STOPPING"
                ]:
                    print("Stop generation before changing settings.")
                    continue

                updated = med_edit_settings(config)

                if updated is not None:
                    if controller.med_set_config(updated):
                        config = updated
                        print("Settings successfully updated.")
                    else:
                        print("Generation is still active.")

            elif choice == "11":
                med_show_diagnostics(config)

            else:
                print(f"Invalid option: {choice!r}")

    except (KeyboardInterrupt, EOFError):
        print("\nClosing application...")

    finally:
        waiting_for_input.clear()

        monitor_stop.set()
        monitor.join()

        controller.stop()
        logger.info("Application closed")
        close_logger(logger)


if __name__ == "__main__":
    freeze_support()
    main()