# Bảng RQ4: Phân rã định lượng lỗi FP/FN theo cấu trúc dữ liệu (seed=42, tập Test)

| Dataset | Mô hình | TP | FP | FN | FP có unseen tpl (E1) | FN có unseen tpl (E1) | FN toàn normal tpl (E2) | FN chuỗi dài >20 (E3) | Empty Ret % (E5) | Empty→Anom % (E6) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HDFS | LightAD (dt) | 1,684 | 1 | 0 | 0.0% | 0.0% | 0.0% | 0.0% | — | — |
| HDFS | LogFormer (scratch) | 1,399 | 11 | 285 | 0.0% | 0.0% | 99.3% | 99.6% | — | — |
| HDFS | LogFormer (adapter) | 1,393 | 26 | 291 | 0.0% | 0.0% | 99.3% | 99.3% | — | — |
| HDFS | LogRAG (Mistral) | 332 | 0 | 1,352 | 0.0% | 0.0% | 96.9% | 49.1% | 17.6% | 100.0% |
| HDFS | LogRAG (GPT-4.1) | 374 | 0 | 1,310 | 0.0% | 0.0% | 100.0% | 48.2% | 17.6% | 100.0% |
| HDFS | LogRAG-TG (Mistral) | 374 | 0 | 1,310 | 0.0% | 0.0% | 100.0% | 48.2% | 0.0% | 0.0% |
| HDFS | LogRAG-TG (GPT-4.1) | 374 | 0 | 1,310 | 0.0% | 0.0% | 100.0% | 48.2% | 0.0% | 0.0% |
| BGL | LightAD (semantics_match) | 1,398 | 49 | 48 | 100.0% | 70.8% | 29.2% | 56.2% | — | — |
| BGL | LightAD (Drain dt) | 500 | 11 | 946 | 45.5% | 96.8% | 2.0% | 84.9% | — | — |
| BGL | LogFormer (scratch) | 1,210 | 128 | 236 | 75.8% | 91.5% | 6.8% | 84.7% | — | — |
| BGL | LogFormer (adapter) | 1,086 | 118 | 360 | 86.4% | 90.6% | 6.9% | 82.5% | — | — |
| BGL | LogRAG (Mistral) | 1,351 | 474 | 95 | 100.0% | 45.3% | 47.4% | 64.2% | 20.1% | 59.2% |
| BGL | LogRAG (GPT-4.1) | 1,398 | 4,903 | 48 | 97.6% | 8.3% | 93.8% | 72.9% | 20.1% | 93.4% |
| BGL | LogRAG-TG (Mistral) | 1,337 | 122 | 109 | 92.6% | 48.6% | 21.1% | 63.3% | 6.6% | 96.0% |
| BGL | LogRAG-TG (GPT-4.1) | 1,398 | 5,091 | 48 | 97.7% | 8.3% | 93.8% | 72.9% | 6.6% | 100.0% |
