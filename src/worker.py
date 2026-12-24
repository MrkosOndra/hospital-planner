import os

from src.scheduler import search_schedules


class WorkerControl:

    def __init__(self, control, worker_id, result_queue):
        self.control = control
        self.worker_id = worker_id
        self.result_queue = result_queue

    def notify(self, state):
        self.result_queue.put((state, self.worker_id, None))

    def checkpoint(self):
        return self.control.checkpoint(self.notify)


def run_worker(
    worker_id, config, options, branches, result_queue, control
):
    try:
        result_queue.put(("started", worker_id, os.getpid()))

        worker_control = WorkerControl(
            control, worker_id, result_queue
        )

        first_day = config["days"][0]

        for option in branches:
            if not worker_control.checkpoint():
                break

            schedule = {first_day: option}

            for result in search_schedules(
                config, options, 1, schedule, worker_control
            ):
                if not worker_control.checkpoint():
                    break

                result_queue.put(("result", worker_id, result))

    except Exception as error:
        result_queue.put(("error", worker_id, str(error)))

    finally:
        result_queue.put(("done", worker_id, None))