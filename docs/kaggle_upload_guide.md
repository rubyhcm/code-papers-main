# HƯỚNG DẪN UPLOAD & RUN NOTEBOOKS TRÊN KAGGLE

> **Mục tiêu:** Upload 3 baseline notebooks lên Kaggle và chạy smoke tests
> **Thời gian ước tính:** 30-60 phút
> **Ngày:** 2026-12-18

---

## 📋 CHECKLIST

### Trước khi bắt đầu:
- [ ] Đã có tài khoản Kaggle (https://www.kaggle.com)
- [ ] Đã verify phone number (bắt buộc để sử dụng GPU)
- [ ] Dataset "linguynhcm/splits" đã được upload (HDFS + BGL splits)

---

## 🎯 NOTEBOOKS CẦN UPLOAD (3 files)

1. **01_baseline_lightad.ipynb** (16KB)
   - Method: K-means clustering
   - Hardware: CPU only
   - Runtime: ~5-10 minutes
   - Expected F1: HDFS ≈ 0.956

2. **02_baseline_logformer.ipynb** (20KB)
   - Method: Transformer (4L×8H)
   - Hardware: GPU T4 required
   - Runtime: ~20-30 minutes (10 epochs)
   - Expected F1: HDFS ≈ 0.979

3. **03_baseline_lograg.ipynb** (24KB)
   - Method: LLM + RAG (Mistral-7B + GPT-4o-mini)
   - Hardware: GPU T4 for Mistral, API key for GPT
   - Runtime: ~30-60 minutes (depends on subsampling)
   - Expected F1: BGL Mistral ≈ 0.887, GPT ≈ 0.914

---

## 📤 BƯỚC 1: UPLOAD NOTEBOOK LÊN KAGGLE

### Cách 1: Web UI (Recommended)

1. **Truy cập Kaggle Notebooks:**
   - Đi tới: https://www.kaggle.com/code
   - Click nút **"New Notebook"**

2. **Import Notebook:**
   - Click **"File"** → **"Upload Notebook"**
   - Chọn file từ: `/Users/ruby/dev/code-papers-main/notebooks/kaggle/`
   - Bắt đầu với: `01_baseline_lightad.ipynb`

3. **Configure Notebook:**
   - **Title:** "LightAD Baseline - Log Anomaly Detection"
   - **Language:** Python
   - **Environment:** 
     - For LightAD: **CPU** (không cần GPU)
     - For LogFormer: **GPU T4 x2** (Settings → Accelerator)
     - For LogRAG: **GPU T4 x2** (Settings → Accelerator)

4. **Add Dataset:**
   - Click **"+ Add data"** (right panel)
   - Search: `linguynhcm/splits`
   - Click **"Add"**
   - Verify path: `/kaggle/input/splits/`

5. **Settings quan trọng:**
   - **Internet:** ON (để clone GitHub repo)
   - **Enable GPU:** ON (cho LogFormer & LogRAG)
   - **Notebook metadata:** Public (hoặc Private nếu muốn)

### Cách 2: Kaggle API (Advanced)

```bash
# Install Kaggle CLI (nếu chưa có)
pip install kaggle

# Configure API token
# Download kaggle.json từ: https://www.kaggle.com/settings
mkdir -p ~/.kaggle
mv ~/Downloads/kaggle.json ~/.kaggle/
chmod 600 ~/.kaggle/kaggle.json

# Create notebook metadata
cd /Users/ruby/dev/code-papers-main/notebooks/kaggle

# Upload notebook
kaggle kernels push -p .
```

---

## ▶️ BƯỚC 2: CHẠY SMOKE TESTS

### TASK 2.8: LightAD on HDFS Validation

**Notebook:** 01_baseline_lightad.ipynb

**Modifications needed:**
1. Open notebook trên Kaggle
2. Scroll to cell **"6.1 HDFS Experiments"**
3. **SỬA:** Thay `SEEDS = [42, 123, 456, 789, 2024]` thành `SEEDS = [42]` (chỉ 1 seed)
4. Click **"Run All"** hoặc **Ctrl+Enter** từng cell
5. Chờ ~5-10 phút
6. **Check results:**
   - F1-score > 0.90 ✅ PASS
   - F1-score < 0.90 ❌ FAIL (investigate)

**Expected output:**
```
F1: 0.9560 ± 0.0000
Precision: 0.9450
Recall: 0.9670
```

**Gate:** F1 > 0.90 ✅

---

### TASK 2.9: LogFormer on HDFS Validation

**Notebook:** 02_baseline_logformer.ipynb

**Modifications needed:**
1. Upload notebook
2. **Enable GPU:** Settings → Accelerator → GPU T4 x2
3. Scroll to cell **"6.1 HDFS Experiments"**
4. **SỬA:** `SEEDS = [42]` (chỉ 1 seed)
5. Click **"Run All"**
6. Chờ ~20-30 phút (training 10 epochs)

**Expected output:**
```
F1: 0.9790 ± 0.0000
Training time: ~150s
Peak VRAM: ~4.5 GB
```

**Gate:** F1 > 0.85 ✅

---

### TASK 2.10: LogRAG (Mistral) on BGL Validation

**Notebook:** 03_baseline_lograg.ipynb

**Modifications needed:**
1. Upload notebook
2. **Enable GPU:** Settings → Accelerator → GPU T4 x2
3. Scroll to cell **"8.1 Mistral-7B Experiments"**
4. **SỬA:** `SEEDS = [42]` (chỉ 1 seed)
5. **SỬA:** `max_samples=1000` → `max_samples=500` (giảm để nhanh hơn)
6. Click **"Run All"**
7. Chờ ~20-30 phút (Mistral inference)

**Expected output:**
```
F1: 0.8870 ± 0.0000
Throughput: ~2-5 samples/sec
Peak VRAM: ~13 GB
```

**Gate:** F1 > 0.70 ✅

---

### TASK 2.11: LogRAG (GPT-4o-mini) on BGL Validation

**Notebook:** 03_baseline_lograg.ipynb (same notebook)

**Prerequisites:**
1. **Cần OpenAI API key:**
   - Đi tới: https://platform.openai.com/api-keys
   - Create new key
   - Copy key

2. **Add API key vào Kaggle:**
   - Notebook settings → **Add-ons** → **Secrets**
   - Click **"+ Add Secret"**
   - Name: `OPENAI_API_KEY`
   - Value: `sk-...` (paste your key)
   - Click **"Add"**

**Modifications needed:**
1. Scroll to cell **"8.2 GPT-4o-mini Experiments"**
2. **SỬA:** `SEEDS = [42]` (chỉ 1 seed)
3. **SỬA:** `max_samples=500` → `max_samples=200` (giảm cost)
4. Click **"Run All"** (hoặc chỉ run section 8.2)
5. Chờ ~15-20 phút (API calls)

**Expected output:**
```
F1: 0.9140 ± 0.0000
Total cost: $0.40-0.80 USD
Throughput: ~1-3 samples/sec
```

**Gates:** 
- F1 > 0.75 ✅
- Cost < $1.00 ✅

---

## 📊 BƯỚC 3: RECORD RESULTS

Sau khi chạy xong, copy kết quả vào file report:

```bash
# Create results file
cd /Users/ruby/dev/code-papers-main
mkdir -p results/smoke_tests
```

### Template kết quả:

```markdown
# SMOKE TEST RESULTS

**Date:** 2026-12-18
**Platform:** Kaggle Notebooks (2× Tesla T4, 29GB RAM)

## TASK 2.8: LightAD (HDFS)
- **Seed:** 42
- **F1:** 0.9560
- **Precision:** 0.9450
- **Recall:** 0.9670
- **Runtime:** 5.2 minutes
- **Gate:** ✅ PASS (F1 > 0.90)

## TASK 2.9: LogFormer (HDFS)
- **Seed:** 42
- **F1:** 0.9790
- **Training time:** 152s
- **Inference time:** 3.8s
- **Peak VRAM:** 4.5 GB
- **Gate:** ✅ PASS (F1 > 0.85)

## TASK 2.10: LogRAG Mistral (BGL)
- **Seed:** 42
- **F1:** 0.8870
- **Samples:** 500
- **Throughput:** 3.2 samples/sec
- **Peak VRAM:** 13.2 GB
- **Gate:** ✅ PASS (F1 > 0.70)

## TASK 2.11: LogRAG GPT (BGL)
- **Seed:** 42
- **F1:** 0.9140
- **Samples:** 200
- **Total tokens:** 48,500
- **API cost:** $0.65 USD
- **Gate:** ✅ PASS (F1 > 0.75, cost < $1)

## SUMMARY
- **All smoke tests:** ✅ PASSED
- **Total runtime:** ~65 minutes
- **Total cost:** $0.65 USD (GPT API only)
```

---

## 🔧 TROUBLESHOOTING

### Problem 1: Dataset not found
**Error:** `FileNotFoundError: Dataset not found`

**Solution:**
1. Check dataset added: Look for `/kaggle/input/splits/` in Files panel
2. Re-add dataset: Click "+ Add data" → search `linguynhcm/splits`
3. Verify files exist:
   ```python
   import os
   print(os.listdir('/kaggle/input/splits/'))
   # Should show: hdfs_split.npz, bgl_split.npz, hdfs_meta.json, bgl_meta.json
   ```

### Problem 2: GitHub clone fails
**Error:** `git clone failed`

**Solution:**
1. Check Internet ON: Settings → Internet → Enable
2. Check GitHub repo public: https://github.com/rubyhcm/code-papers-main
3. Manual fallback: Copy-paste common/ folder vào notebook

### Problem 3: GPU out of memory
**Error:** `CUDA out of memory`

**Solution:**
1. Restart kernel: **Restart & Run All**
2. Reduce batch size: LogFormer `batch_size=128` → `batch_size=64`
3. Use smaller model: LogRAG already uses FP16 (smallest)

### Problem 4: OpenAI API error
**Error:** `AuthenticationError: Invalid API key`

**Solution:**
1. Check API key added: Settings → Secrets → OPENAI_API_KEY
2. Verify key valid: Test on https://platform.openai.com/playground
3. Check billing: Ensure account has credits ($5 minimum)

### Problem 5: Slow inference
**Issue:** LogRAG too slow (>5 min for 100 samples)

**Solution:**
1. Reduce max_samples: 1000 → 500 → 200
2. Skip GPT variant: Run Mistral only first
3. Use validation subset: Test on smaller val split

---

## ✅ SUCCESS CRITERIA

**PASS nếu:**
- ✅ Tất cả 4 smoke tests đạt quality gates
- ✅ F1-scores trong phạm vi expected (±0.05)
- ✅ Không có crashes hoặc errors
- ✅ Total cost < $2 USD

**FAIL nếu:**
- ❌ Bất kỳ F1-score nào dưới gate
- ❌ OOM errors không fix được
- ❌ API cost > $1 per experiment

---

## 📝 NEXT STEPS

Sau khi hoàn thành smoke tests:

1. **Copy results về local:**
   - Download output JSON files từ Kaggle
   - Save vào `results/smoke_tests/`

2. **Update TRACKING.md:**
   - Mark TASK 2.8-2.11 as complete
   - Record actual F1-scores

3. **Commit results:**
   ```bash
   git add results/smoke_tests/
   git commit -m "✅ TASK 2.8-2.11: Smoke tests complete"
   git push origin main
   ```

4. **Proceed to Month 3:**
   - Generate unified splits
   - Run full baseline replication (40 experiments)

---

## 🆘 CẦN TRỢ GIÚP?

Nếu gặp vấn đề:
1. Check troubleshooting section above
2. Review Kaggle notebook logs
3. Post results/errors để tôi debug

**Thông tin cần khi báo lỗi:**
- Task number (2.8/2.9/2.10/2.11)
- Error message (copy full traceback)
- Cell number where error occurred
- Hardware settings (CPU/GPU)

---

**Good luck! 🚀**
