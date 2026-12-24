import os

from src.scheduler import search_schedules


def run_worker(
    worker_id, config, options, branches, result_queue, control
):
    try:
        result_queue.put(("started", worker_id, os.getpid()))

        first_day = config["days"][0]

        for option in branches:
            if not control.checkpoint():
                break

            schedule = {first_day: option}

            for result in search_schedules(
                config, options, 1, schedule, control
            ):
                if not control.checkpoint():
                    break

                result_queue.put(("result", worker_id, result))

    except Exception as error:
        result_queue.put(("error", worker_id, str(error)))

    finally:
        result_queue.put(("done", worker_id, None))