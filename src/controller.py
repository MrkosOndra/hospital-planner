from threading import Thread, Lock
from contextlib import closing

from src.control import SearchControl
from src.parallel import generate_parallel_schedules
from src.preferences import calculate_preference_score


class PlannerController:

    def __init__(self, config):
        self.config = config
        self.lock = Lock()

        self.thread = None
        self.control = None

        self.state = "IDLE"
        self.count = 0
        self.best_score = None
        self.best_schedule = None
        self.error = None
        self.workers = {}

    def _run(self):
        try:
            generator = generate_parallel_schedules(
                self.config,
                self.config.get("processes", 2),
                self.control,
                self._on_worker_event
            )

            with closing(generator) as schedules:
                for schedule in schedules:
                    score = calculate_preference_score(
                        schedule, self.config["doctors"]
                    )

                    with self.lock:
                        self.count += 1

                        if self.best_score is None or score > self.best_score:
                            self.best_score = score
                            self.best_schedule = schedule

            with self.lock:
                if self.control.is_stopped():
                    self.state = "STOPPED"
                else:
                    self.state = "FINISHED"

        except Exception as error:
            with self.lock:
                self.error = str(error)
                self.state = "ERROR"

    def start(self):
        with self.lock:
            if self.thread is not None and self.thread.is_alive():
                return False

            self.control = SearchControl()
            self.count = 0
            self.best_score = None
            self.best_schedule = None
            self.error = None
            self.workers = {}

            self.state = "RUNNING"

            self.thread = Thread(target=self._run)
            self.thread.start()

            return True

    def pause(self):
        with self.lock:
            if self.state != "RUNNING":
                return False

            self.control.pause()
            self.state = "PAUSED"

            return True

    def resume(self):
        with self.lock:
            if self.state != "PAUSED":
                return False

            self.control.resume()
            self.state = "RUNNING"

            return True

    def stop(self):
        with self.lock:
            thread = self.thread

            if thread is None:
                return False

            active = self.state in ["RUNNING", "PAUSED"]

            if active:
                self.state = "STOPPING"
                self.control.stop()

        thread.join()

        return active

    def restart(self):
        self.stop()
        return self.start()

    def _on_worker_event(self, message, worker_id, data):
        with self.lock:
            if message == "started":
                self.workers[worker_id] = {
                    "pid": data,
                    "state": "RUNNING",
                    "count": 0
                }

            elif worker_id in self.workers:
                worker = self.workers[worker_id]

                if message == "result":
                    worker["count"] += 1

                elif message == "paused":
                    worker["state"] = "PAUSED"

                elif message == "resumed":
                    worker["state"] = "RUNNING"

                elif message == "done":
                    worker["state"] = "DONE"

                elif message == "error":
                    worker["state"] = "ERROR"

    def get_status(self):
        with self.lock:
            return {
                "state": self.state,
                "count": self.count,
                "best_score": self.best_score,
                "best_schedule": self.best_schedule,
                "error": self.error,
                "workers": {
                    worker_id: info.copy()
                    for worker_id, info in self.workers.items()
                }
            }