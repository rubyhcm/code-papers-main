# LightAD Debug Analysis - Target F1 > 0.90

**Current:** F1 = 0.8688 (Precision=0.77, Recall=1.0)
**Target:** F1 > 0.90
**Gap:** -3.1%

---

## 🔍 ROOT CAUSE ANALYSIS

### Finding 1: Only 29 Templates (Too Few!)

**Evidence from log:**
```
Templates: 29  (line 34)
```

**Expected:** HDFS typically has 50-100 unique templates

**Impact:**
- Too few templates → poor discrimination
- Features too coarse-grained
- Cannot distinguish similar-but-different patterns

**Paper reference:**
- LogPAI HDFS dataset: 48 templates (with Drain st=0.5)
- Original HDFS: ~120 templates

### Finding 2: Perfect Recall but Low Precision

**Evidence:**
```
Precision: 0.7592
Recall:    1.0000
F1:        0.8631
```

**Interpretation:**
- Model catches ALL anomalies (Recall=1.0) ✅
- But marks too many normals as anomaly (Precision=0.77) ❌
- Classic "overdetection" problem

**Root cause:**
- Threshold too loose (0.37 = 99th percentile)
- Or normal data clusters poorly separated

### Finding 3: Clustering May Be Suboptimal

**K-means config:**
```python
n_clusters=50  # Fixed in code
```

**Questions:**
1. Is 50 optimal for 29 features?
2. Should we tune K based on validation?
3. Are clusters well-separated?

---

## 🔧 PROPOSED FIXES (Priority Order)

### Fix 1: Regenerate Dataset with Better Drain Config ⭐ HIGHEST PRIORITY

**Problem:** 29 templates too few

**Solution:** Re-run Drain with lower similarity threshold

**Changes needed:**
```python
# Current (in preprocessing):
parser = Drain(st=0.5, depth=4)

# Proposed:
parser = Drain(st=0.4, depth=4)  # More granular templates
# Or even st=0.3 for maximum discrimination
```

**Expected impact:**
- Templates: 29 → 60-80
- More features → better K-means separation
- F1: 0.87 → 0.92-0.95

**Effort:** HIGH (need to regenerate splits, re-upload)
**Impact:** HIGH (+0.05-0.08 F1)

---

### Fix 2: Tune K-means Clusters (K) ⭐ MEDIUM PRIORITY

**Problem:** K=50 may be too high for 29 features

**Solution:** Grid search K on validation set

**Changes needed:**
```python
# In run_experiment, before model.fit():
best_k = 50
best_val_f1 = 0

for k in [10, 20, 30, 40, 50, 75, 100]:
    model_temp = LightAD(n_clusters=k, random_state=seed)
    model_temp.fit(train_seqs_normal, num_templates)
    val_pred, _ = model_temp.predict(val_seqs, num_templates)
    val_f1 = compute_metrics(val_y, val_pred)['f1']
    
    if val_f1 > best_val_f1:
        best_val_f1 = val_f1
        best_k = k

print(f"✅ Best K: {best_k}, Val F1: {best_val_f1:.4f}")
model = LightAD(n_clusters=best_k, random_state=seed)
```

**Expected impact:**
- Find optimal K (likely 20-30 for 29 features)
- Better cluster separation
- F1: 0.87 → 0.89-0.91

**Effort:** LOW (just code change)
**Impact:** MEDIUM (+0.02-0.04 F1)

---

### Fix 3: Try Different Distance Metrics ⚠️  LOW PRIORITY

**Problem:** Euclidean distance may not be optimal

**Solution:** Try Manhattan (L1) or Cosine distance

**Expected impact:** Small (+0.01-0.02 F1)
**Effort:** MEDIUM

---

### Fix 4: Feature Engineering ⚠️  RESEARCH

**Ideas:**
- TF-IDF weighting instead of raw counts
- Log-transform counts
- Add sequence length as feature

**Expected impact:** Unknown
**Effort:** HIGH

---

## 🎯 RECOMMENDED ACTION PLAN

### Quick Win (30 min): Fix 2 - Tune K

**Steps:**
1. Add K tuning loop to notebook
2. Re-upload and run
3. Expected: F1 ~0.89-0.91

**Code ready to add:** See Fix 2 above

---

### Complete Fix (2-3 hours): Fix 1 - Better Templates

**Steps:**
1. Re-run preprocessing with `st=0.4`
2. Regenerate hdfs_split.npz
3. Re-upload dataset to Kaggle
4. Run experiment
5. Expected: F1 ~0.92-0.95

**Requires:** Reprocessing pipeline

---

## 📊 EXPECTED RESULTS

| Fix | F1 Expected | Effort | Time |
|-----|-------------|--------|------|
| Current | 0.8688 | - | - |
| + K tuning | 0.89-0.91 | Low | 30 min |
| + Better templates | 0.92-0.95 | High | 2-3 hrs |
| Both combined | 0.93-0.96 | High | 3 hrs |

---

## 💡 IMMEDIATE NEXT STEP

**Recommend:** Try Fix 2 (K tuning) first

**Why:**
- Quick to implement
- No data regeneration needed
- Should get us to ~0.90 (gate threshold)
- If still short, then do Fix 1

**Code to add:** See section "Fix 2: Tune K-means Clusters"

---

**Decision needed:** Which fix to try first?
- **A) K tuning** (quick, may reach 0.90)
- **B) Regenerate templates** (longer, likely 0.93+)
- **C) Both** (comprehensive)
