import multiprocessing


class SearchControl:

    def __init__(self):
        context = multiprocessing.get_context("spawn")

        self.run_event = context.Event()
        self.stop_event = context.Event()

        self.run_event.set()

    def pause(self):
        self.run_event.clear()

    def resume(self):
        self.run_event.set()

    def stop(self):
        self.stop_event.set()
        self.run_event.set()

    def is_stopped(self):
        return self.stop_event.is_set()

    def checkpoint(self, notify=None):
            if self.stop_event.is_set():
                return False

            if self.run_event.is_set():
                return True

            if notify is not None:
                notify("paused")

            while not self.stop_event.is_set():
                if self.run_event.wait(timeout=0.1):
                    if self.stop_event.is_set():
                        return False

                    if notify is not None:
                        notify("resumed")

                    return True

            return False

