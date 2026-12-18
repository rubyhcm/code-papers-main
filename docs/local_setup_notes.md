# Local Environment Setup Notes

## Status

- Scripts created but not yet executable locally
- Need to install Python dependencies first

## To Run Locally

### 1. Install Python Dependencies

```bash
pip install -r env/requirements-base.txt
```

Or minimal for preprocessing:

```bash
pip install drain3 numpy pandas pyarrow scikit-learn
```

### 2. Run BGL Parsing

```bash
python3 scripts/parse_bgl.py
```

Expected output:

- `data/parsed/BGL.log_structured.parquet` (~100-150MB)
- `data/parsed/BGL.log_templates.csv`
- Takes ~5-10 minutes for 4.7M lines

### 3. Create HDFS Split

```bash
source venv/bin/activate && python scripts/create_hdfs_split.py
python3 scripts/create_hdfs_split.py
```

Expected output:

- `data/splits/hdfs_split.npz`
- `data/splits/hdfs_meta.json`

### 4. Create BGL Split

```bash
source venv/bin/activate && python3 scripts/create_bgl_split.py
```

Expected output:

- `data/splits/bgl_split.npz`
- `data/splits/bgl_meta.json`

## Alternative: Run on Kaggle

Upload scripts to Kaggle notebook and run there (GPU T4 with all deps installed).

## Next Steps After Data Prep

Once splits are created:

1. Validate with `scripts/validate_splits.py`
2. Upload splits to Kaggle Dataset
3. Proceed with TASK 1.11 (validation)
