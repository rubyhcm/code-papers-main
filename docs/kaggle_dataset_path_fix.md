# Debug: Find actual dataset path

## Add this cell BEFORE the dataset check cell:

```python
import os

print("=== Debugging Dataset Path ===")

# List all directories in /kaggle/input/
print("\nDirectories in /kaggle/input/:")
if os.path.exists('/kaggle/input'):
    dirs = os.listdir('/kaggle/input')
    for d in sorted(dirs):
        full_path = os.path.join('/kaggle/input', d)
        if os.path.isdir(full_path):
            print(f"  - {d}/")
            # List files in each directory
            files = os.listdir(full_path)
            for f in sorted(files):
                size = os.path.getsize(os.path.join(full_path, f)) / (1024**2)
                print(f"      {f} ({size:.1f} MB)")
else:
    print("  /kaggle/input/ does not exist!")

# Try common paths
possible_paths = [
    '/kaggle/input/splits',
    '/kaggle/input/splits/',
    '/kaggle/input/linguynhcm-splits',
    '/kaggle/input/logad-splits',
]

print("\n=== Testing Possible Paths ===")
for path in possible_paths:
    if os.path.exists(path):
        print(f"✅ Found: {path}")
        files = os.listdir(path)
        print(f"   Files: {files}")
        break
    else:
        print(f"❌ Not found: {path}")
```

## Giải pháp:

**Cách 1: Sửa code để dùng đúng path**

Sau khi chạy cell debug trên, bạn sẽ thấy path thực tế (ví dụ: `/kaggle/input/splits-abc123/`)

Thì sửa tất cả các cell từ:
```python
dataset_path = '/kaggle/input/splits'
```

Thành:
```python
dataset_path = '/kaggle/input/splits'  # Hoặc path thực tế từ debug
```

**Cách 2: Tự động detect path**

Thay cell check dataset bằng:

```python
import os
import glob

print("=== Auto-detecting Dataset Path ===")

# Find any directory containing our files
for root, dirs, files in os.walk('/kaggle/input'):
    if 'hdfs_split.npz' in files and 'bgl_split.npz' in files:
        dataset_path = root
        print(f"✅ Dataset found: {dataset_path}")
        
        # List files
        print(f"\nFiles in dataset:")
        for f in sorted(os.listdir(dataset_path)):
            size = os.path.getsize(os.path.join(dataset_path, f)) / (1024**2)
            print(f"  - {f:30s} {size:>8.1f} MB")
        
        break
else:
    print("❌ Dataset not found!")
    print("   Available directories:")
    for d in os.listdir('/kaggle/input'):
        print(f"   - {d}")
```

**Cách 3: Hardcode đúng tên dataset**

Từ ảnh, dataset có vẻ tên là "splits". Kaggle thường mount tại tên dataset slug.

Thử các path này theo thứ tự:

```python
# Try these paths in order
possible_paths = [
    '/kaggle/input/splits',           # Most likely
    '/kaggle/input/splits-1',         # If you have multiple versions
    '/kaggle/input/logad-splits',     # If dataset named differently
]

dataset_path = None
for path in possible_paths:
    if os.path.exists(path) and os.path.exists(os.path.join(path, 'hdfs_split.npz')):
        dataset_path = path
        break

if dataset_path:
    print(f"✅ Using: {dataset_path}")
else:
    print("❌ Could not find dataset")
```

---

## Quick Fix cho notebook:

Thay cell "2. Verify Kaggle Dataset" bằng:

```python
import os

print("=== Finding Dataset ===\")

# Auto-detect dataset path
dataset_path = None
for item in os.listdir('/kaggle/input'):
    full_path = os.path.join('/kaggle/input', item)
    if os.path.isdir(full_path):
        # Check if it contains our files
        try:
            files = os.listdir(full_path)
            if 'hdfs_split.npz' in files and 'bgl_split.npz' in files:
                dataset_path = full_path
                print(f"✅ Dataset found: {dataset_path}")
                break
        except:
            pass

if dataset_path is None:
    print("❌ Dataset not found!")
    print(f"\nAvailable in /kaggle/input/:")
    for item in os.listdir('/kaggle/input'):
        print(f"  - {item}")
    raise FileNotFoundError("Please add dataset: linguynhcm/splits")

# List files
print(f"\nFiles in dataset:")
for f in sorted(os.listdir(dataset_path)):
    size = os.path.getsize(os.path.join(dataset_path, f)) / (1024**2)
    print(f"  - {f:30s} {size:>8.1f} MB")
```

Rồi ở cell "3. Load and Verify Splits", dùng biến `dataset_path`:

```python
import numpy as np
import json

print("=== Loading HDFS Split ===")
hdfs_data = np.load(os.path.join(dataset_path, 'hdfs_split.npz'), allow_pickle=True)
with open(os.path.join(dataset_path, 'hdfs_meta.json'), 'r') as f:
    hdfs_meta = json.load(f)
# ... rest of code
```

---

Hãy thử cell debug đầu tiên để xem path thực tế là gì! 🔍
