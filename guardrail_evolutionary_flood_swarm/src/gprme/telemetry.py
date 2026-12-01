"""Local device telemetry; sampled measurements are never kernel-active time.

NVML is loaded only when a collector starts. Unsupported readings remain null.
Energy covers the selected board, including any unrelated work on that board.
"""
import importlib
import math
import threading
import time
from collections.abc import Mapping
from .evidence import DurableRecords


def _text(value):
    return value.decode() if isinstance(value, bytes) else str(value)


class NVMLReader:
    """Read only the requested RTX 5000 Ada UUID, never a physical index."""
    origin = 'nvml'

    def __init__(self, gpu_uuid):
        self.module = importlib.import_module('pynvml')
        self.module.nvmlInit()
        self.closed = False
        try:
            self.handle = self.module.nvmlDeviceGetHandleByUUID(gpu_uuid)
            self.gpu_uuid = _text(self.module.nvmlDeviceGetUUID(self.handle))
            self.gpu_name = _text(self.module.nvmlDeviceGetName(self.handle))
            if self.gpu_uuid.lower() != gpu_uuid.lower():
                raise ValueError('NVML returned a different GPU UUID')
            if 'RTX 5000 Ada' not in self.gpu_name:
                raise ValueError('telemetry is restricted to the selected RTX 5000 Ada')
        except BaseException:
            self.close()
            raise

    def read(self):
        result = {'origin': self.origin, 'gpu_uuid': self.gpu_uuid,
                  'gpu_name': self.gpu_name, 'memory_used_bytes': None,
                  'memory_total_bytes': None, 'power_mw': None,
                  'total_energy_mj': None, 'measurement_errors': {}}
        try:
            memory = self.module.nvmlDeviceGetMemoryInfo(self.handle)
            result.update(memory_used_bytes=int(memory.used), memory_total_bytes=int(memory.total))
        except Exception as error:
            result['measurement_errors']['memory'] = type(error).__name__ + ': ' + str(error)
        for field, method in [('power_mw', 'nvmlDeviceGetPowerUsage'),
                              ('total_energy_mj', 'nvmlDeviceGetTotalEnergyConsumption')]:
            try:
                result[field] = int(getattr(self.module, method)(self.handle))
            except Exception as error:
                result['measurement_errors'][field] = type(error).__name__ + ': ' + str(error)
        return result

    def close(self):
        if not self.closed:
            self.closed = True
            self.module.nvmlShutdown()


def summarize_samples(samples, wall_start, wall_end):
    """Aggregate observed spans with explicit provenance and missing coverage.

    Counter deltas are direct device-counter readings. Power integration is a
    trapezoidal estimate on adjacent valid samples, not a measured counter delta.
    Gaps never acquire synthetic power/energy values or extend to wall boundaries.
    """
    samples = list(samples)
    if (not isinstance(wall_start, (int, float)) or not isinstance(wall_end, (int, float))
            or not math.isfinite(wall_start) or not math.isfinite(wall_end) or wall_end < wall_start):
        raise ValueError('finite ordered wall-clock boundaries required')
    times = [s['wall_seconds'] for s in samples]
    if (any(not math.isfinite(t) for t in times) or times != sorted(set(times))
            or any(t < wall_start or t > wall_end for t in times)):
        raise ValueError('samples require strictly increasing times within measured boundaries')
    identities = {s['gpu_uuid'] for s in samples if s.get('gpu_uuid') is not None}
    if len(identities) > 1:
        raise ValueError('cannot aggregate different physical GPUs')
    names = {s['gpu_name'] for s in samples if s.get('gpu_name') is not None}
    if len(names) > 1:
        raise ValueError('inconsistent device identity')
    for sample in samples:
        for field in ('memory_used_bytes', 'memory_total_bytes', 'power_mw', 'total_energy_mj'):
            value = sample.get(field)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                      or not math.isfinite(value) or value < 0):
                raise ValueError('invalid measured '+field)
    memories = [s['memory_used_bytes'] for s in samples if s.get('memory_used_bytes') is not None]
    capacities = [s['memory_total_bytes'] for s in samples if s.get('memory_total_bytes') is not None]
    counter = [(s['wall_seconds'], s['total_energy_mj']) for s in samples
               if s.get('total_energy_mj') is not None]
    counter_reset = any(b[1] < a[1] for a, b in zip(counter, counter[1:]))
    counter_joules, counter_span = None, None
    if len(counter) >= 2 and not counter_reset:
        counter_joules = (counter[-1][1]-counter[0][1])/1000
        counter_span = [counter[0][0], counter[-1][0]]
    integrated, covered = 0., 0.
    power_intervals = []
    for left, right in zip(samples, samples[1:]):
        a, b = left.get('power_mw'), right.get('power_mw')
        if a is not None and b is not None:
            duration = right['wall_seconds']-left['wall_seconds']
            integrated += (a+b)/2/1000*duration
            covered += duration
            power_intervals.append([left['wall_seconds'], right['wall_seconds']])
    sample_span = times[-1]-times[0] if len(times) >= 2 else None
    complete_power = (sample_span is not None and len(power_intervals) == len(samples)-1)
    power_joules = integrated if power_intervals else None
    energy, method, energy_span = None, 'unavailable', None
    if counter_joules is not None:
        energy, method, energy_span = counter_joules, 'nvml_counter_delta', counter_span
    elif complete_power:
        energy, method, energy_span = power_joules, 'trapezoidal_power_estimate', [times[0], times[-1]]
    origins = sorted({s.get('origin', 'unspecified') for s in samples})
    return {'wall_start': wall_start, 'wall_end': wall_end,
            'allocated_gpu_seconds': wall_end-wall_start,
            'allocation_time_definition': 'collector wall interval on one selected GPU; not utilization-active time or unobserved server lifetime',
            'gpu_uuid': next(iter(identities), None), 'gpu_name': next(iter(names), None),
            'measurement_origins': origins, 'samples': len(samples),
            'peak_vram_bytes': max(memories) if memories else None,
            'peak_vram_definition': 'sampled maximum device-wide used memory; shorter peaks may be missed',
            'memory_total_bytes': max(capacities) if capacities else None,
            'memory_samples': len(memories),
            'gpu_energy_joules': energy, 'energy_method': method,
            'energy_scope': 'selected physical GPU including unrelated workloads; excludes host-system electricity',
            'energy_wall_interval': energy_span,
            'counter_energy_joules': counter_joules, 'counter_wall_interval': counter_span,
            'counter_samples': len(counter), 'counter_reset_detected': counter_reset,
            'power_estimate_joules_observed_intervals': power_joules,
            'power_estimate_covered_seconds': covered if power_intervals else None,
            'power_estimate_complete_sample_span': complete_power,
            'power_estimate_intervals': power_intervals,
            'sampled_wall_seconds': sample_span,
            'measurement_error_samples': sum(bool(s.get('measurement_errors')) for s in samples),
            'callback_error_samples': sum('callback_error' in s for s in samples)}


class GPUTelemetry:
    """0.25 s threaded sampler with optional fsynced raw records and callback.

    ``with GPUTelemetry(uuid, raw_path=path, extra_sample=lambda: {...}) as t``
    records a final sample on exit. ``t.summary()`` is available after stop.
    Callback fields share the sample's monotonic wall_seconds clock. Tests may
    inject a reader_factory with an explicitly synthetic origin, never GPU data.
    """
    def __init__(self, gpu_uuid, raw_path=None, interval=.25, extra_sample=None,
                 *, reader_factory=NVMLReader, record_factory=DurableRecords):
        if not isinstance(gpu_uuid, str) or not gpu_uuid.startswith('GPU-'):
            raise ValueError('explicit NVIDIA GPU UUID required')
        if not isinstance(interval, (int, float)) or not math.isfinite(interval) or interval <= 0:
            raise ValueError('positive finite sampling interval required')
        self.gpu_uuid, self.raw_path, self.interval = gpu_uuid, raw_path, interval
        self.extra_sample, self.reader_factory = extra_sample, reader_factory
        self.record_factory=record_factory
        self.samples = []
        self.reader = self.thread = None
        self.wall_start = self.wall_end = None
        self.startup_error = self.background_error = None
        self.finished = threading.Event()
        self.sample_lock = threading.Lock()
        self.stopped = False

    def start(self):
        if self.wall_start is not None or self.stopped:
            raise RuntimeError('telemetry instances cannot be restarted')
        if self.raw_path is not None:
            self.samples = self.record_factory(self.raw_path)
        try:
            try:
                self.reader = self.reader_factory(self.gpu_uuid)
            except ValueError:
                raise  # Wrong physical identity is a configuration error.
            except Exception as error:
                self.startup_error = type(error).__name__ + ': ' + str(error)
            self.wall_start = time.monotonic()
            self._sample()
            self.thread = threading.Thread(target=self._run, name='gprme-gpu-telemetry', daemon=True)
            self.thread.start()
            return self
        except BaseException:
            if self.reader is not None:
                self.reader.close()
            if isinstance(self.samples, DurableRecords):
                self.samples.close()
            self.stopped = True
            raise

    def _sample(self):
        with self.sample_lock:
            started = time.monotonic()
            if self.reader is None:
                record = {'origin': 'nvml_unavailable', 'gpu_uuid': self.gpu_uuid,
                          'gpu_name': None, 'memory_used_bytes': None,
                          'memory_total_bytes': None, 'power_mw': None, 'total_energy_mj': None,
                          'measurement_errors': {'nvml_initialization': self.startup_error}}
            else:
                try:
                    record = dict(self.reader.read())
                except Exception as error:
                    record = {'origin': getattr(self.reader, 'origin', 'unspecified'),
                              'gpu_uuid': self.gpu_uuid,
                              'gpu_name': getattr(self.reader, 'gpu_name', None),
                              'measurement_errors': {'read': type(error).__name__ + ': ' + str(error)}}
            if self.extra_sample is not None:
                try:
                    extra = self.extra_sample()
                    if not isinstance(extra, Mapping):
                        raise TypeError('sample callback must return a mapping')
                    reserved = set(record) | {'wall_seconds', 'query_started_wall', 'query_elapsed_seconds',
                                              'gpu_uuid', 'gpu_name', 'origin', 'memory_used_bytes',
                                              'memory_total_bytes', 'power_mw', 'total_energy_mj',
                                              'measurement_errors'}
                    if reserved.intersection(extra):
                        raise ValueError('sample callback cannot overwrite measurement fields')
                    record.update(extra)
                except Exception as error:
                    record['callback_error'] = type(error).__name__ + ': ' + str(error)
            ended = time.monotonic()
            record.update(wall_seconds=ended, query_started_wall=started,
                          query_elapsed_seconds=ended-started)
            self.samples.append(record)

    def _run(self):
        while not self.finished.wait(self.interval):
            try:
                self._sample()
            except BaseException as error:
                self.background_error = error
                self.finished.set()
                return

    def stop(self):
        if self.stopped:
            return self
        if self.wall_start is None:
            raise RuntimeError('telemetry has not started')
        self.finished.set()
        try:
            if self.thread is not None:
                self.thread.join()
            if self.background_error is not None:
                raise RuntimeError('telemetry evidence persistence failed') from self.background_error
            self._sample()
        finally:
            self.wall_end = time.monotonic()
            self.stopped = True
            try:
                if self.reader is not None:
                    self.reader.close()
            finally:
                if isinstance(self.samples, DurableRecords):
                    self.samples.close()
        return self

    def summary(self):
        if self.wall_end is None:
            raise RuntimeError('stop telemetry before final aggregation')
        result = summarize_samples(self.samples, self.wall_start, self.wall_end)
        result.update(requested_sampling_interval_seconds=self.interval,
                      raw_path=str(self.raw_path) if self.raw_path is not None else None,
                      startup_error=self.startup_error)
        return result

    def __enter__(self):
        return self.start()

    def __exit__(self, kind, error, traceback):
        self.stop()
        return False
