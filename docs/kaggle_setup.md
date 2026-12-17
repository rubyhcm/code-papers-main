# Kaggle Setup Instructions

## 📦 Resources

**Kaggle Dataset:** https://www.kaggle.com/datasets/linguynhcm/splits  
**GitHub Repository:** https://github.com/rubyhcm/code-papers-main

---

## 🚀 Quick Start

### 1. Create New Kaggle Notebook

Go to: https://www.kaggle.com/code  
Click: **New Notebook**

### 2. Configure Notebook Settings

**Right Panel → Settings:**
- ✅ **Accelerator:** GPU T4 × 2
- ✅ **Internet:** ON
- ✅ **Language:** Python

### 3. Add Dataset

**Right Panel → Input:**
- Click **Add data**
- Search: `linguynhcm/splits`
- Click **Add**

Dataset will be mounted at: `/kaggle/input/splits/`

### 4. Add Secrets

**Right Panel → Add-ons → Secrets:**
- Click **Add a new secret**
- Name: `HF_TOKEN`
  - Value: Your HuggingFace token
  - Get from: https://huggingface.co/settings/tokens
  
- Name: `OPENAI_API_KEY`
  - Value: Your OpenAI API key
  - Get from: https://platform.openai.com/api-keys

### 5. Upload Notebook

**Option A: Copy-Paste**
- Copy content from `notebooks/kaggle/00_setup_updated.ipynb`
- Paste into Kaggle notebook cells

**Option B: Import from GitHub**
- File → Import Notebook
- Paste URL: `https://github.com/rubyhcm/code-papers-main/blob/main/notebooks/kaggle/00_setup_updated.ipynb`

### 6. Run All Cells

Click: **Run All** (or Shift+Enter cell by cell)

---

## 📊 Expected Results

### Datasets Loaded
```
✅ HDFS loaded: 12 arrays
   Train: 460,048 blocks
   Val:   57,506 blocks
   Test:  57,507 blocks
   Anomaly rate: 0.0293
   Templates: 29
```

### Common Utilities
```
✅ common.seeds working
✅ common.evaluate working (F1=0.800)
✅ common.profiler working
✅ common.statistics working (p=0.0117, A12=1.000)
```

### Hardware
```
✅ GPU count: 2
   GPU 0: Tesla T4
     Memory: 15.0 GB
   GPU 1: Tesla T4
     Memory: 15.0 GB
```

### Mistral-7B
```
✅ Model loaded
   VRAM used: 4.5-5.5 GB
✅ Inference test passed
```

### GPT-4o-mini
```
✅ API call successful
   Tokens: 25 in + 15 out
   Cost: $0.000012
```

---

## 🔧 Troubleshooting

### Dataset Not Found
**Error:** `FileNotFoundError: /kaggle/input/splits/`

**Solution:**
1. Right panel → Input
2. Click **Add data**
3. Search: `linguynhcm/splits`
4. Click **Add**

### GPU Not Available
**Error:** `torch.cuda.is_available() = False`

**Solution:**
1. Right panel → Settings → Accelerator
2. Select: **GPU T4 × 2**
3. Click **Save**
4. Restart kernel: Session → Restart Session

### Secrets Not Found
**Error:** `Secret "HF_TOKEN" not found`

**Solution:**
1. Right panel → Add-ons → Secrets
2. Click **Add a new secret**
3. Enter name and value
4. Enable the secret (toggle ON)

### Import Errors
**Error:** `ModuleNotFoundError: No module named 'common'`

**Solution:**
- Cell 1 should clone GitHub repo
- Check output: "✅ Repository cloned"
- If not, manually run:
  ```python
  !git clone https://github.com/rubyhcm/code-papers-main.git /kaggle/working/code-papers-main
  import sys
  sys.path.insert(0, '/kaggle/working/code-papers-main')
  ```

### HuggingFace Model Access
**Error:** `401 Unauthorized` when loading Mistral

**Solution:**
1. Go to: https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2
2. Click: **Agree and access repository**
3. Create token: Settings → Access Tokens → New token
4. Add token to Kaggle Secrets

---

## 📁 File Locations

### Kaggle Dataset (Read-only)
```
/kaggle/input/splits/
├── hdfs_split.npz          (28.4 MB)
├── hdfs_meta.json          (564 bytes)
├── bgl_split.npz           (8.8 MB)
└── bgl_meta.json           (510 bytes)
```

### GitHub Code (Cloned)
```
/kaggle/working/code-papers-main/
├── common/
│   ├── __init__.py
│   ├── seeds.py
│   ├── evaluate.py
│   ├── profiler.py
│   ├── pricing.py
│   ├── io_contract.py
│   └── statistics.py
├── env/
│   ├── requirements-kaggle.txt
│   └── pricing.json
└── scripts/
    ├── parse_bgl.py
    ├── create_hdfs_split.py
    ├── create_bgl_split.py
    └── validate_splits.py
```

### Output Directory (Read-write)
```
/kaggle/working/
└── code-papers-main/  (cloned repo)
```

---

## 💡 Tips

**Save Progress:**
- Kaggle auto-saves notebooks
- Download results: File → Download → .ipynb
- Or commit output: Version → Save Version

**GPU Hours:**
- Free tier: ~30 hours/week
- Monitor usage: Account → Settings → GPU Quota

**Running Experiments:**
- Use separate notebook for each method
- Save results to `/kaggle/working/`
- Download before session ends (12-hour limit)

**Cost Management:**
- GPT-4o-mini: Set hard limit at $30 on OpenAI
- Monitor usage: https://platform.openai.com/usage

---

## 📋 Next Steps

After setup verified:

1. **Create experiment notebooks:**
   - `01_lightad_experiments.ipynb`
   - `02_logformer_experiments.ipynb`
   - `03_lograg_experiments.ipynb`

2. **Run baseline experiments:**
   - 8 configurations × 5 seeds = 40 runs
   - Save results following data contract

3. **Analyze results:**
   - Use `common/statistics.py`
   - Generate tables for Chapter 4

---

**Status:** ✅ Setup instructions complete  
**Last updated:** 2026-12-17
