"""
Reproducible random seed management for log anomaly detection experiments.

This module provides a single function to set all random seeds across Python's
random, NumPy, PyTorch, and system environment to ensure reproducible results.

Usage:
    from common.seeds import set_seed
    set_seed(42)  # All subsequent random operations will be reproducible
"""

import os
import random
import numpy as np


def set_seed(seed: int) -> None:
    """
    Set random seed for all libraries used in the benchmark.
    
    Sets seeds for:
    - Python's built-in random module
    - NumPy
    - PyTorch (CPU and CUDA)
    - PYTHONHASHSEED environment variable
    
    Args:
        seed: Integer seed value (typically 42, 123, 456, 789, 2024)
        
    Example:
        >>> set_seed(42)
        >>> # All random operations are now reproducible
        >>> np.random.rand(3)
        array([0.37454012, 0.95071431, 0.73199394])
    
    Note:
        - Call this BEFORE importing torch to ensure PYTHONHASHSEED takes effect
        - For full reproducibility with CUDA, also set:
          torch.backends.cudnn.deterministic = True
          torch.backends.cudnn.benchmark = False
    """
    # Python built-in random
    random.seed(seed)
    
    # NumPy random
    np.random.seed(seed)
    
    # PyTorch (import only if available)
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed(seed)
            torch.cuda.manual_seed_all(seed)  # For multi-GPU
            # For reproducibility with CUDA operations
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.benchmark = False
    except ImportError:
        pass  # torch not installed or not needed
    
    # Python hash seed (affects dict/set iteration order)
    os.environ['PYTHONHASHSEED'] = str(seed)


if __name__ == '__main__':
    # Test the function
    set_seed(42)
    print(f"Random seed set to 42")
    print(f"Python random: {random.random()}")
    print(f"NumPy random: {np.random.rand(3)}")
    
    try:
        import torch
        print(f"PyTorch random: {torch.rand(3).tolist()}")
        print(f"CUDA available: {torch.cuda.is_available()}")
    except ImportError:
        print("PyTorch not available")
