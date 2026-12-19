# BÁO CÁO ĐÁNH GIÁ KHẢ NĂNG GIẢI THÍCH TỰ ĐỘNG & KHÁCH QUAN (RQ4b)

> **Phương pháp luận (loại bỏ hoàn toàn *author confirmation bias*):** Thay vì chấm điểm chủ quan từ chính tác giả trên mẫu nhỏ, báo cáo đo lường tự động **100% lời giải thích** (tổng cộng **`2,342` lời giải thích duy nhất** trên toàn bộ tập `test` `seed=42`) bằng 5 nhóm chỉ số kiểm chứng được bằng chương trình (`analysis/evaluate_explanations_auto.py`).

# Bảng RQ4(b): Đánh giá Tự động & Khách quan Chất lượng Lời giải thích LLM (100% templates, seed=42)

| Dataset | Method | LLM Backbone | N tpls | Valid JSON | Mâu thuẫn KB rỗng | Mâu thuẫn nhãn | Cắt cụt JSON | Tổng lỗi kiểm chứng | Query Grounding | Trích ≥2 từ khóa | KB Ref % | Hedge bảo thủ % | Số từ TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BGL | `lograg` | `Mistral-7B 4-bit` | 379 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **0.695** | 73.6% | 97.7% | 0.5% | 36.4 |
| BGL | `lograg_tg` | `Mistral-7B 4-bit` | 379 | 97.9% | 0.0% | 0.0% | 2.1% | **2.1%** | **0.752** | 78.1% | 97.2% | 0.8% | 40.2 |
| BGL | `lograg` | `gpt-4.1-2025-04-14` | 379 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **0.956** | 99.5% | 100.0% | 17.9% | 70.7 |
| BGL | `lograg_tg` | `gpt-4.1-2025-04-14` | 379 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **0.970** | 99.7% | 100.0% | 6.3% | 70.1 |
| BGL | `lograg` | `gpt-4.1-mini (arch)` | 379 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **0.896** | 94.5% | 100.0% | 20.1% | 68.1 |
| BGL | `lograg` | `gpt-4o-mini (arch)` | 379 | 100.0% | 0.0% | 0.5% | 0.0% | **0.5%** | **0.939** | 98.4% | 100.0% | 9.2% | 65.4 |
| HDFS | `lograg` | `Mistral-7B 4-bit` | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **0.409** | 41.2% | 100.0% | 5.9% | 30.0 |
| HDFS | `lograg_tg` | `Mistral-7B 4-bit` | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **0.529** | 52.9% | 100.0% | 0.0% | 33.8 |
| HDFS | `lograg` | `gpt-4.1-2025-04-14` | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **1.000** | 100.0% | 100.0% | 17.6% | 57.2 |
| HDFS | `lograg_tg` | `gpt-4.1-2025-04-14` | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **0.0%** | **1.000** | 100.0% | 100.0% | 0.0% | 57.5 |

## Độ nhạy phản thực khi thay đổi ngữ cảnh truy xuất (Counterfactual Sensitivity: LogRAG → LogRAG-TG)

| Cặp đối chiếu | N chung | Đổi ngữ cảnh KB | Đổi lý do khi đổi KB | Sửa FP→TN (tpl / dòng) | Sửa FN→TP (tpl / dòng) | Lỗi mới TN→FP (tpl / dòng) | Bỏ sót mới TP→FN (tpl / dòng) |
|---|---:|---:|---:|---:|---:|---:|---:|
| BGL · Mistral-7B 4-bit (LogRAG → LogRAG-TG) | 379 | 86.8% | 83.6% | **2** (23,145) | 2 (40) | 50 (1,084) | 2 (5,122) |
| BGL · gpt-4.1 (LogRAG → LogRAG-TG) | 379 | 67.8% | 98.4% | **2** (14,544) | 0 (0) | 5 (113,079) | 0 (0) |
| HDFS · Mistral-7B 4-bit (LogRAG → LogRAG-TG) | 17 | 100.0% | 76.5% | **0** (0) | 1 (126) | 0 (0) | 2 (21) |
| HDFS · gpt-4.1 (LogRAG → LogRAG-TG) | 17 | 100.0% | 94.1% | **0** (0) | 0 (0) | 0 (0) | 0 (0) |

---

## Kiểm toán chi tiết các ca mâu thuẫn kiểm chứng tự động (Tổng: 2 ca)

1. **[label_reason_contradiction]** `bgl` · `lograg` (`gpt-4o-mini (arch)`, `pred=1`): `com.ibm.bgldevices.BulkPowerModule with VPD of com.ibm.bgldevices.BulkPowerModule$VpdReply` → *"The input log template contains a statement indicating that the item is 'usable but not a supported version.' This suggests a potential issue or limitation with the product, which is a significant deviation from normal o"*
2. **[label_reason_contradiction]** `bgl` · `lograg` (`gpt-4o-mini (arch)`, `pred=1`): `ciod: Error reading message prefix on CioStream socket to 172.16.96.116:41739, Connection ` → *"The input log template indicates an error related to a connection timeout while reading a message from a socket. This suggests a failure in communication, which is typically considered an anomaly. Additionally, there are"*
