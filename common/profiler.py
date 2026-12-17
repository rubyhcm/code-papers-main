"""
Performance profiling utilities for memory and latency measurement.

Provides:
1. PeakMemoryMonitor: Background thread monitoring peak RAM/VRAM usage
2. measure_latency: Precise latency measurement with warmup and statistics

Usage:
    from common.profiler import PeakMemoryMonitor, measure_latency
    
    # Memory monitoring
    monitor = PeakMemoryMonitor(poll_interval=0.1)
    monitor.start()
    # ... run your code ...
    monitor.stop()
    print(f"Peak RAM: {monitor.peak_ram_mb:.1f} MB")
    print(f"Peak VRAM: {monitor.peak_vram_mb:.1f} MB")
    
    # Latency measurement
    def predict_one(x):
        return model(x)
    
    stats = measure_latency(predict_one, samples, n_warmup=10, n_measure=100)
    print(f"Mean latency: {stats['mean_ms']:.2f} ms")
"""

import time
import threading
from typing import Callable, List, Dict, Any, Optional
import numpy as np

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


class Profiler:
    """
    Simple profiler for timing inference without psutil dependency.
    
    Usage:
        prof = Profiler()
        prof.start()
        # ... run inference ...
        prof.stop()
        print(f"Time: {prof.inference_time:.2f}s")
        print(f"Throughput: {prof.throughput:.1f} samples/sec")
    """
    
    def __init__(self):
        self.start_time = None
        self.inference_time = 0.0
        self.num_samples = 0
    
    def start(self):
        """Start timing."""
        self.start_time = time.time()
    
    def stop(self):
        """Stop timing and calculate metrics."""
        if self.start_time is None:
            raise RuntimeError("Profiler not started")
        
        self.inference_time = time.time() - self.start_time
        self.start_time = None
    
    @property
    def throughput(self):
        """Calculate throughput (samples/sec)."""
        if self.inference_time > 0 and self.num_samples > 0:
            return self.num_samples / self.inference_time
        return 0.0


class PeakMemoryMonitor:
    """
    Monitor peak RAM and VRAM usage in a background thread.
    
    Polls memory usage every `poll_interval` seconds and tracks maximum values.
    Measures:
    - RAM: Process RSS (Resident Set Size) including child processes
    - VRAM: NVIDIA GPU memory via pynvml (if available)
    
    Example:
        >>> monitor = PeakMemoryMonitor(poll_interval=0.1)
        >>> monitor.start()
        >>> # Run memory-intensive code
        >>> model = load_large_model()
        >>> monitor.stop()
        >>> print(f"Peak RAM: {monitor.peak_ram_mb:.1f} MB")
        >>> print(f"Peak VRAM: {monitor.peak_vram_mb:.1f} MB")
    """
    
    def __init__(self, poll_interval: float = 0.1):
        """
        Initialize memory monitor.
        
        Args:
            poll_interval: Polling interval in seconds (default: 0.1s = 100ms)
        """
        if not HAS_PSUTIL:
            raise ImportError("psutil is required for PeakMemoryMonitor. Install with: pip install psutil")
        
        self.poll_interval = poll_interval
        self.peak_ram_mb = 0.0
        self.peak_vram_mb = 0.0
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._process = psutil.Process()
        
        # Try to initialize NVML for GPU monitoring
        self._nvml_available = False
        try:
            import pynvml
            pynvml.nvmlInit()
            self._nvml_available = True
            self._pynvml = pynvml
        except (ImportError, Exception):
            pass  # pynvml not available or no GPU
    
    def _monitor_loop(self):
        """Background thread loop that polls memory usage."""
        while not self._stop_event.is_set():
            # Measure RAM (process + children)
            try:
                mem_info = self._process.memory_info()
                ram_mb = mem_info.rss / (1024 * 1024)  # bytes to MB
                
                # Include child processes
                for child in self._process.children(recursive=True):
                    try:
                        child_mem = child.memory_info()
                        ram_mb += child_mem.rss / (1024 * 1024)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                
                self.peak_ram_mb = max(self.peak_ram_mb, ram_mb)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            
            # Measure VRAM (all GPUs)
            if self._nvml_available:
                try:
                    device_count = self._pynvml.nvmlDeviceGetCount()
                    total_vram_mb = 0.0
                    for i in range(device_count):
                        handle = self._pynvml.nvmlDeviceGetHandleByIndex(i)
                        mem_info = self._pynvml.nvmlDeviceGetMemoryInfo(handle)
                        total_vram_mb += mem_info.used / (1024 * 1024)
                    
                    self.peak_vram_mb = max(self.peak_vram_mb, total_vram_mb)
                except Exception:
                    pass  # Ignore NVML errors
            
            time.sleep(self.poll_interval)
    
    def start(self):
        """Start monitoring in background thread."""
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError("Monitor already running")
        
        self.peak_ram_mb = 0.0
        self.peak_vram_mb = 0.0
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop monitoring and wait for thread to finish."""
        if self._thread is None or not self._thread.is_alive():
            return
        
        self._stop_event.set()
        self._thread.join(timeout=1.0)
        self._thread = None
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
        return False


def measure_latency(
    predict_one_fn: Callable[[Any], Any],
    samples: List[Any],
    n_warmup: int = 10,
    n_measure: int = 100,
    use_cuda: bool = True
) -> Dict[str, float]:
    """
    Measure inference latency with warmup and precise timing.
    
    Runs:
    1. n_warmup warmup iterations (discarded to warm up caches/GPU)
    2. n_measure measured iterations with precise timing
    
    Args:
        predict_one_fn: Function that takes one sample and returns prediction
        samples: List of samples to measure (must have >= n_warmup + n_measure)
        n_warmup: Number of warmup iterations (default: 10)
        n_measure: Number of measured iterations (default: 100)
        use_cuda: If True, call torch.cuda.synchronize() before timing (default: True)
        
    Returns:
        Dictionary with latency statistics:
        - mean_ms: Mean latency in milliseconds
        - std_ms: Standard deviation in milliseconds
        - p50_ms: Median (50th percentile)
        - p95_ms: 95th percentile
        - p99_ms: 99th percentile
        - n_warmup: Number of warmup iterations
        - n_measured: Number of measured iterations
        
    Example:
        >>> def predict(x):
        ...     return model(x)
        >>> samples = [data[i] for i in range(110)]
        >>> stats = measure_latency(predict, samples, n_warmup=10, n_measure=100)
        >>> print(f"{stats['mean_ms']:.2f} ± {stats['std_ms']:.2f} ms")
        1.23 ± 0.15 ms
    
    Raises:
        ValueError: If not enough samples
    """
    if len(samples) < n_warmup + n_measure:
        raise ValueError(
            f"Need at least {n_warmup + n_measure} samples, got {len(samples)}"
        )
    
    # Check if torch.cuda.synchronize() is available
    cuda_sync = None
    if use_cuda:
        try:
            import torch
            if torch.cuda.is_available():
                cuda_sync = torch.cuda.synchronize
        except ImportError:
            pass
    
    # Warmup phase (discard timing)
    for i in range(n_warmup):
        _ = predict_one_fn(samples[i])
    
    # Measurement phase
    latencies = []
    for i in range(n_warmup, n_warmup + n_measure):
        # Synchronize GPU before timing
        if cuda_sync is not None:
            cuda_sync()
        
        start = time.perf_counter()
        _ = predict_one_fn(samples[i])
        
        # Synchronize GPU after prediction
        if cuda_sync is not None:
            cuda_sync()
        
        end = time.perf_counter()
        latencies.append((end - start) * 1000)  # Convert to milliseconds
    
    # Calculate statistics
    latencies = np.array(latencies)
    return {
        'mean_ms': float(np.mean(latencies)),
        'std_ms': float(np.std(latencies)),
        'p50_ms': float(np.percentile(latencies, 50)),
        'p95_ms': float(np.percentile(latencies, 95)),
        'p99_ms': float(np.percentile(latencies, 99)),
        'n_warmup': n_warmup,
        'n_measured': n_measure
    }


if __name__ == '__main__':
    # Test PeakMemoryMonitor
    print("=== Testing PeakMemoryMonitor ===")
    monitor = PeakMemoryMonitor(poll_interval=0.1)
    monitor.start()
    
    # Simulate memory usage
    data = []
    for i in range(10):
        data.append(np.random.rand(1000, 1000))  # ~8 MB per array
        time.sleep(0.05)
    
    monitor.stop()
    print(f"Peak RAM: {monitor.peak_ram_mb:.1f} MB")
    print(f"Peak VRAM: {monitor.peak_vram_mb:.1f} MB (0 if no GPU)")
    
    # Test measure_latency
    print("\n=== Testing measure_latency ===")
    def dummy_predict(x):
        """Simulate prediction with ~1ms latency."""
        time.sleep(0.001)
        return x * 2
    
    samples = list(range(150))
    stats = measure_latency(
        dummy_predict, 
        samples, 
        n_warmup=10, 
        n_measure=100,
        use_cuda=False
    )
    
    print(f"Mean latency: {stats['mean_ms']:.2f} ± {stats['std_ms']:.2f} ms")
    print(f"Median: {stats['p50_ms']:.2f} ms")
    print(f"P95: {stats['p95_ms']:.2f} ms")
    print(f"P99: {stats['p99_ms']:.2f} ms")
    print(f"Measured: {stats['n_measured']} samples after {stats['n_warmup']} warmup")
