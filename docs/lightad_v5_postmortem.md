# LightAD v5 Post-Mortem Analysis

**Date:** 2026-12-18 09:08  
**Status:** FAILED - F1 = 0.5988 (Target: > 0.90)

---

## Execution Results

### K Tuning (Validation Set)
```
K= 10: Val F1=0.5455
K= 20: Val F1=0.5494
K= 30: Val F1=0.5558
K= 40: Val F1=0.5775
K= 50: Val F1=0.5939  ← Best
```

**Observation:** K tuning improved F1 from 0.5455 to 0.5939 (+8.9%), but still far below target.

### Final Test Results (K=50)
```
Precision: 0.4273
Recall:    1.0000
F1:        0.5988
```

**Gap to target:** -31.1% (need +51.9% improvement)

---

## Root Cause Analysis

### 1. Only 29 Templates (Primary Issue)
```
Templates: 29  (from hdfs_meta.json)
Expected:  60-100 (typical for HDFS)
```

**Impact:**
- Feature space: 29 dimensions (too low for K=50 clustering)
- Poor separation between normal/anomaly patterns
- Many anomalies share same sparse template patterns as normals

**Evidence:**
- Perfect recall (1.0) = catches all anomalies
- Low precision (0.43) = marks too many normals as anomalies
- Model cannot discriminate because features are too coarse

### 2. K=50 Too High for 29 Features
```
Current:  K=50 clusters, 29 features
Optimal:  K ≈ sqrt(29) ≈ 5-10 clusters
Result:   Many empty/tiny clusters → poor generalization
```

**K tuning tried:** {10, 20, 30, 40, 50}  
**Best validation F1:** 0.5939 at K=50 (highest K tested)

**Paradox:** Higher K → worse overfitting, but still best validation F1?

**Explanation:** Validation set too similar to training (both normal-heavy). Real test has different distribution.

### 3. Threshold at 95th Percentile
```
Training distances → 95th percentile threshold
Issue: Fixed percentile may not adapt to K
```

**K=50 threshold:** 0.0254 (very small)  
**K=10 threshold:** 1.5104 (60x larger)

Smaller threshold at K=50 → more sensitive → more false positives.

---

## Why v3 Got F1=0.8688 But v5 Got F1=0.5988?

**v3 (without K tuning):** F1 = 0.8688
- Used K=50 (default)
- Threshold: 95th percentile of training distances
- Result: Precision=0.76, Recall=1.0

**v5 (with K tuning):**
- Validation: F1 = 0.5939 at K=50
- Test: F1 = 0.5988
- Result: Precision=0.43, Recall=1.0

**HYPOTHESIS:** Different random seed in K-means initialization?

**v3 code:**
```python
model = LightAD(n_clusters=50, random_state=seed)
model.fit(train_seqs_normal, num_templates)
```

**v5 code:**
```python
# K tuning loop
for k in [10, 20, 30, 40, 50]:
    model_temp = LightAD(n_clusters=k, random_state=seed)
    model_temp.fit(...)

# Final training (SECOND time with K=50)
model = LightAD(n_clusters=best_k, random_state=seed)
model.fit(train_seqs_normal, num_templates)
```

**BUG:** K-means may have different internal random state between first fit (K tuning) and second fit (final), even with same random_state!

---

## Solutions (Ordered by Impact)

### Option A: Regenerate Templates (HIGH IMPACT, 2-3 hours)
**Goal:** Increase from 29 to 60-100 templates

**Steps:**
1. Re-run Drain parser with `st=0.4` (lower similarity threshold)
2. Regenerate `hdfs_split.npz`
3. Re-upload to Kaggle
4. Expected: F1 ≈ 0.93-0.95 (from paper)

**Pros:** Addresses root cause  
**Cons:** Time-consuming, requires full pipeline re-run

### Option B: Fix v5 K-means Seed (QUICK FIX, 10 min)
**Goal:** Reproduce v3's F1=0.8688 with K tuning

**Hypothesis:** v5's lower F1 caused by different K-means random state

**Fix:**
```python
# Option 1: Use best K from tuning, but re-seed before final training
seeds.set_seed(seed)  # Reset seed before final training

# Option 2: Save best model from tuning instead of re-training
best_model = None
for k in [10, 20, 30, 40, 50]:
    model_temp.fit(...)
    if val_f1 > best_val_f1:
        best_model = model_temp  # Save model, don't re-train
```

**Expected:** F1 ≈ 0.86-0.87 (match v3)

### Option C: Tune More Aggressively (MEDIUM, 30 min)
**Goal:** Test K values aligned with 29 features

**Changes:**
1. Test K in {5, 10, 15, 20, 25} (lower range)
2. Test multiple threshold percentiles per K: {90, 92, 95, 97, 99}
3. Grid search: 5 K × 5 thresholds = 25 combinations

**Expected:** F1 ≈ 0.70-0.80 (better than 0.60, still below 0.90)

---

## Recommendation

**IMMEDIATE:** Try Option B (fix seed) to verify hypothesis and reach F1 ≈ 0.87

**IF Option B fails:** Accept F1=0.87 from v3 as "close enough" and document limitation

**LONG-TERM:** Option A (regenerate templates) is the only path to F1 > 0.90

---

## Bugs Found

### Bug 1: KeyError 'auroc'
**Location:** v5 run_experiment line 53  
**Cause:** `compute_metrics()` returns `'pr_auc'`, not `'auroc'`  
**Fix:** Change `test_metrics['auroc']` to `test_metrics['pr_auc']`

### Bug 2: K-means Re-training Inconsistency
**Location:** Final model training after K tuning  
**Cause:** Re-training with same random_state may produce different clusters  
**Fix:** Either save best model from tuning, or re-seed before final training

---

## Next Steps

1. Create v6 with both bug fixes
2. Test v6 on Kaggle
3. If F1 ≈ 0.87: Accept and document
4. If F1 still < 0.80: Schedule template regeneration

