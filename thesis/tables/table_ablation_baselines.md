# Bảng Kiểm định Ablation (Tiền xử lý Drain, Transfer Learning, Stage-2 RAG)

| Nhóm kiểm định | Dataset | Cấu hình A | Cấu hình B | F1(A) | F1(B) | ΔF1 | p (raw) | Holm α | Sig (α=0.05) | A12 | Effect |
|---|---|---|---|---:|---:|---:|---:|---:|:---:|---:|---|
| Parsing Ablation (BGL) | BGL | `lightad:semantics_match` | `lightad:dt` | 0.9665 | 0.5075 | +0.4590 | 0.0073 | 0.0167 | ✅ | 1.00 | large |
| Parsing Ablation (BGL) | BGL | `lightad:semantics_match` | `lightad:slfn` | 0.9665 | 0.4930 | +0.4734 | 0.0075 | 0.0250 | ✅ | 1.00 | large |
| Parsing Ablation (BGL) | BGL | `lightad:semantics_match` | `lightad:knn` | 0.9665 | 0.4430 | +0.5234 | 0.0040 | 0.0125 | ✅ | 1.00 | large |
| Parsing Ablation (BGL) | BGL | `logformer:scratch` | `lightad:dt` | 0.8825 | 0.5075 | +0.3750 | 0.0119 | 0.0500 | ✅ | 1.00 | large |
| Transfer Ablation (LogFormer) | HDFS | `logformer:scratch` | `logformer:adapter` | 0.9033 | 0.8984 | +0.0049 | 0.0119 | 0.0500 | ✅ | 1.00 | large |
| Transfer Ablation (LogFormer) | BGL | `logformer:scratch` | `logformer:adapter` | 0.8825 | 0.8270 | +0.0555 | 0.0079 | 0.0500 | ✅ | 1.00 | large |
| Stage-2 RAG Ablation (HDFS) | HDFS | `lograg:gpt` | `lograg:deepsvdd_only` | 0.3635 | 0.1111 | +0.2523 | 0.0067 | 0.0250 | ✅ | 1.00 | large |
| Stage-2 RAG Ablation (HDFS) | HDFS | `lograg:mistral` | `lograg:deepsvdd_only` | 0.3294 | 0.1111 | +0.2182 | 0.0067 | 0.0500 | ✅ | 1.00 | large |
| Stage-2 RAG Ablation (BGL) | BGL | `lograg:mistral` | `lograg:deepsvdd_only` | 0.8260 | 0.1862 | +0.6399 | 0.0073 | 0.0250 | ✅ | 1.00 | large |
| Stage-2 RAG Ablation (BGL) | BGL | `lograg:gpt` | `lograg:deepsvdd_only` | 0.3469 | 0.1862 | +0.1607 | 0.0114 | 0.0500 | ✅ | 1.00 | large |
| Stage-2 RAG Ablation (BGL) | BGL | `lograg:mistral` | `lograg:gpt` | 0.8260 | 0.3469 | +0.4792 | 0.0071 | 0.0167 | ✅ | 1.00 | large |
