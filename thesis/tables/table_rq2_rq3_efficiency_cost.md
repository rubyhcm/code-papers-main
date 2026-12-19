# Bảng RQ2 & RQ3: Hiệu năng tính toán, Tài nguyên & Chi phí API (5 seeds — Baselines + LogRAG-TG)

| Dataset | Method | Variant | Test F1 | Train (s) | Infer (s) | Throughput (u/s) | Latency mean (ms) | Peak VRAM (MB) | Peak RAM (MB) | API Calls (val+test) | API Cost (USD) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HDFS | lightad | `dt` | 0.9996 | 1.17 | 0.58 | 99,721.9 | 0.30 | 0.0 | 1023.7 | 0 | $0.0000 |
| HDFS | lightad | `knn` | 0.9991 | 5.60 | 0.60 | 96,677.1 | 1.69 | 0.0 | 1113.0 | 0 | $0.0000 |
| HDFS | lightad | `slfn` | 0.9957 | 23.31 | 0.58 | 99,760.3 | 0.37 | 0.0 | 1024.7 | 0 | $0.0000 |
| HDFS | logformer | `scratch` | 0.9033 | 2247.63 | 6.04 | 9,527.9 | 1.99 | 1409.6 | 3055.3 | 0 | $0.0000 |
| HDFS | logformer | `adapter` | 0.8984 | 1851.84 | 6.57 | 8,754.6 | 2.81 | 1514.4 | 3154.0 | 0 | $0.0000 |
| HDFS | lograg_tg | `gpt` | 0.5602 | 271.89 | 1.58 | 79,178.5 | 329.34 | 765.8 | 2525.9 | 24 | $0.0065 |
| HDFS | lograg_tg | `mistral` | 0.3635 | 267.27 | 7.78 | 76,178.5 | 2392.72 | 2520.4 | 2989.8 | 24 | $0.0000 |
| HDFS | lograg | `mistral` | 0.3294 | 275.22 | 0.26 | 223,519.0 | — | 2649.7 | 2802.1 | 21 | $0.0000 |
| HDFS | lograg | `gpt` | 0.3020 | 289.55 | 0.22 | 258,009.6 | — | 894.6 | 2397.5 | 21 | $0.0054 |
| HDFS | lograg | `deepsvdd_only` | 0.1111 | 288.43 | 0.05 | 1,164,290.4 | — | 638.6 | 2077.4 | 0 | $0.0000 |
| BGL | lightad | `semantics_match` | 0.9665 | 0.04 | 0.24 | 96,384.6 | 0.03 | 0.0 | 1260.7 | 0 | $0.0000 |
| BGL | lograg_tg | `mistral` | 0.9205 | 93.25 | 702.15 | 687.5 | 8545.64 | 2258.4 | 3445.8 | 547 | $0.0000 |
| BGL | logformer | `scratch` | 0.8825 | 163.14 | 2.34 | 9,753.6 | 1.95 | 1414.1 | 2659.1 | 0 | $0.0000 |
| BGL | logformer | `adapter` | 0.8270 | 1859.16 | 2.56 | 8,909.1 | 2.82 | 1413.3 | 3146.4 | 0 | $0.0000 |
| BGL | lograg | `mistral` | 0.8260 | 97.01 | 586.77 | 2,254.4 | 2081.96 | 2425.6 | 3238.1 | 476 | $0.0000 |
| BGL | lightad | `dt` | 0.5075 | 7.13 | 7.31 | 3,117.0 | 0.31 | 0.0 | 1606.7 | 0 | $0.0000 |
| BGL | lightad | `slfn` | 0.4930 | 51.82 | 7.45 | 3,061.4 | 0.53 | 0.0 | 1636.5 | 0 | $0.0000 |
| BGL | lightad | `knn` | 0.4430 | 8.11 | 13.37 | 1,704.8 | 46.50 | 0.0 | 1817.3 | 0 | $0.0000 |
| BGL | lograg | `gpt` | 0.3270 | 102.09 | 104.74 | 2,923.4 | 354.28 | 569.7 | 2760.0 | 476 | $0.1441 |
| BGL | lograg_tg | `gpt` | 0.3250 | 95.85 | 132.24 | 1,024.2 | 1376.58 | 442.4 | 2965.4 | 530 | $0.1646 |
| BGL | lograg | `deepsvdd_only` | 0.1862 | 101.54 | 0.31 | 72,851.8 | — | 315.9 | 2733.0 | 0 | $0.0000 |

> *Ghi chú:* Độ trễ `Latency mean (ms)` của LightAD/LogFormer đo trên 1 đơn vị (10 warmup + 100 mẫu); của LogRAG/LogRAG-TG là độ trễ trung bình mỗi lời gọi LLM trên 1 template mới (chưa tính cache hit). Chi phí API cộng đủ cả `val + test` qua 5 seeds.
