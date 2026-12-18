# SMOKE TEST RESULTS

**Date:** 2026-12-18
**Executor:** [Your name]
**Platform:** Kaggle Notebooks (2× Tesla T4, 29GB RAM)
**Status:** 🔄 IN PROGRESS

---

## TASK 2.8: LightAD on HDFS Validation

**Status:** ⬜ NOT STARTED / 🔄 RUNNING / ✅ PASS / ❌ FAIL

**Configuration:**
- Notebook: 01_baseline_lightad.ipynb
- Dataset: HDFS
- Seed: 42
- Hardware: CPU only

**Results:**
- F1-score: _____ (target: > 0.90)
- Precision: _____
- Recall: _____
- Runtime: _____ minutes
- Throughput: _____ samples/sec

**Gate:** ⬜ F1 > 0.90

**Notes:**
```
[Paste any observations, warnings, or issues here]
```

---

## TASK 2.9: LogFormer on HDFS Validation

**Status:** ⬜ NOT STARTED / 🔄 RUNNING / ✅ PASS / ❌ FAIL

**Configuration:**
- Notebook: 02_baseline_logformer.ipynb
- Dataset: HDFS
- Seed: 42
- Hardware: GPU T4 x2

**Results:**
- F1-score: _____ (target: > 0.85)
- Precision: _____
- Recall: _____
- Training time: _____ seconds
- Inference time: _____ seconds
- Peak VRAM: _____ GB
- Throughput: _____ samples/sec

**Gate:** ⬜ F1 > 0.85

**Notes:**
```
[Paste training logs, convergence info, etc.]
```

---

## TASK 2.10: LogRAG (Mistral-7B) on BGL Validation

**Status:** ⬜ NOT STARTED / 🔄 RUNNING / ✅ PASS / ❌ FAIL

**Configuration:**
- Notebook: 03_baseline_lograg.ipynb
- Dataset: BGL
- Seed: 42
- Model: Mistral-7B-Instruct-v0.2 (FP16)
- Hardware: GPU T4 x2
- Max samples: 500 (subsampled)

**Results:**
- F1-score: _____ (target: > 0.70)
- Precision: _____
- Recall: _____
- Inference time: _____ seconds
- Peak VRAM: _____ GB
- Throughput: _____ samples/sec

**Gate:** ⬜ F1 > 0.70

**Notes:**
```
[Paste inference stats, memory usage, etc.]
```

---

## TASK 2.11: LogRAG (GPT-4o-mini) on BGL Validation

**Status:** ⬜ NOT STARTED / 🔄 RUNNING / ✅ PASS / ❌ FAIL

**Configuration:**
- Notebook: 03_baseline_lograg.ipynb
- Dataset: BGL
- Seed: 42
- Model: GPT-4o-mini (API)
- Max samples: 200 (cost control)

**Results:**
- F1-score: _____ (target: > 0.75)
- Precision: _____
- Recall: _____
- Inference time: _____ seconds
- Total tokens: _____
- API cost: $_____ USD (target: < $1.00)
- Throughput: _____ samples/sec

**Gates:** 
- ⬜ F1 > 0.75
- ⬜ Cost < $1.00

**Notes:**
```
[Paste API usage stats, cost breakdown, etc.]
```

---

## SUMMARY

**Overall Status:** ⬜ NOT STARTED / 🔄 IN PROGRESS / ✅ ALL PASS / ⚠️  PARTIAL / ❌ FAIL

**Passed:** __ / 4 tasks
**Failed:** __ / 4 tasks

**Total Runtime:** _____ minutes
**Total Cost:** $_____ USD

**Key Findings:**
- [Finding 1]
- [Finding 2]
- [Finding 3]

**Issues Encountered:**
- [Issue 1 + resolution]
- [Issue 2 + resolution]

**Recommendations:**
- [Recommendation 1]
- [Recommendation 2]

---

## ARTIFACTS

**Kaggle Notebook Links:**
- LightAD: https://www.kaggle.com/code/[username]/[notebook-id]
- LogFormer: https://www.kaggle.com/code/[username]/[notebook-id]
- LogRAG: https://www.kaggle.com/code/[username]/[notebook-id]

**Output Files:**
- [ ] lightad_results_[timestamp].json
- [ ] logformer_results_[timestamp].json
- [ ] lograg_results_[timestamp].json

**Screenshots:**
- [ ] LightAD F1 score
- [ ] LogFormer training curve
- [ ] LogRAG cost summary

---

**Completed by:** ___________
**Date completed:** ___________
**Sign-off:** ⬜ Ready for Month 3
