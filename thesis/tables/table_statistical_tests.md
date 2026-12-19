# Bảng Kiểm định Thống kê (Mann-Whitney U + Holm-Bonferroni + Vargha-Delaney A12)

| Nhóm kiểm định | Dataset | Cấu hình A | Cấu hình B | F1(A) | F1(B) | ΔF1 | p (raw) | Holm α | Sig (α=0.05) | A12 | Effect |
|---|---|---|---|---:|---:|---:|---:|---:|:---:|---:|---|
| HDFS Main 4 Baselines (6 pairs) | HDFS | `lightad:dt` | `logformer:adapter` | 0.9996 | 0.8984 | +0.1013 | 0.0097 | 0.0500 | ✅ | 1.00 | large |
| HDFS Main 4 Baselines (6 pairs) | HDFS | `lightad:dt` | `lograg:gpt` | 0.9996 | 0.3635 | +0.6362 | 0.0056 | 0.0100 | ✅ | 1.00 | large |
| HDFS Main 4 Baselines (6 pairs) | HDFS | `lightad:dt` | `lograg:mistral` | 0.9996 | 0.3294 | +0.6703 | 0.0056 | 0.0125 | ✅ | 1.00 | large |
| HDFS Main 4 Baselines (6 pairs) | HDFS | `logformer:adapter` | `lograg:gpt` | 0.8984 | 0.3635 | +0.5349 | 0.0075 | 0.0167 | ✅ | 1.00 | large |
| HDFS Main 4 Baselines (6 pairs) | HDFS | `logformer:adapter` | `lograg:mistral` | 0.8984 | 0.3294 | +0.5690 | 0.0075 | 0.0250 | ✅ | 1.00 | large |
| HDFS Main 4 Baselines (6 pairs) | HDFS | `lograg:gpt` | `lograg:mistral` | 0.3635 | 0.3294 | +0.0341 | 0.0040 | 0.0083 | ✅ | 1.00 | large |
| BGL Main 4 Baselines (6 pairs) | BGL | `lightad:semantics_match` | `logformer:adapter` | 0.9665 | 0.8270 | +0.1394 | 0.0075 | 0.0167 | ✅ | 1.00 | large |
| BGL Main 4 Baselines (6 pairs) | BGL | `lightad:semantics_match` | `lograg:mistral` | 0.9665 | 0.8260 | +0.1404 | 0.0040 | 0.0083 | ✅ | 1.00 | large |
| BGL Main 4 Baselines (6 pairs) | BGL | `lightad:semantics_match` | `lograg:gpt` | 0.9665 | 0.3469 | +0.6196 | 0.0071 | 0.0100 | ✅ | 1.00 | large |
| BGL Main 4 Baselines (6 pairs) | BGL | `logformer:adapter` | `lograg:mistral` | 0.8270 | 0.8260 | +0.0010 | 0.6558 | 0.0500 | — | 0.40 | small |
| BGL Main 4 Baselines (6 pairs) | BGL | `logformer:adapter` | `lograg:gpt` | 0.8270 | 0.3469 | +0.4801 | 0.0117 | 0.0250 | ✅ | 1.00 | large |
| BGL Main 4 Baselines (6 pairs) | BGL | `lograg:mistral` | `lograg:gpt` | 0.8260 | 0.3469 | +0.4792 | 0.0071 | 0.0125 | ✅ | 1.00 | large |
