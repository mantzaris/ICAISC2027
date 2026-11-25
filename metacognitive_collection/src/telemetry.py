"""Low-rate hardware logging; numerical energy integration is performed on CUDA."""
import json
import threading
import time


class Telemetry:
    def __init__(self, path):
        self.path = path
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        # Fail before experiments start if power logging cannot initialize.
        import pynvml
        pynvml.nvmlInit()
        self.device = pynvml.nvmlDeviceGetHandleByIndex(0)
        pynvml.nvmlDeviceGetPowerUsage(self.device)
        self.thread.start()
        return self

    def _run(self):
        import pynvml
        device = self.device
        with self.path.open('a') as stream:
            while not self.stop.is_set():
                record = {'unix':time.time(), 'watts':pynvml.nvmlDeviceGetPowerUsage(device)/1000,
                          'utilization_percent':pynvml.nvmlDeviceGetUtilizationRates(device).gpu,
                          'memory_bytes':pynvml.nvmlDeviceGetMemoryInfo(device).used}
                stream.write(json.dumps(record)+'\n')
                stream.flush()
                self.stop.wait(1)
        pynvml.nvmlShutdown()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=3)
