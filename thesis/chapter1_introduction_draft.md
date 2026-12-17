# CHƯƠNG 1: GIỚI THIỆU

## 1.1 Bối Cảnh Nghiên Cứu

Trong kỷ nguyên số hóa, các hệ thống phần mềm quy mô lớn đã trở thành xương sống của hạ tầng công nghệ thông tin hiện đại. Từ các dịch vụ điện toán đám mây, hệ thống thương mại điện tử, đến các ứng dụng tài chính và y tế, mỗi hệ thống đều tạo ra lượng dữ liệu log khổng lồ—ghi lại từng sự kiện, lỗi, và giao dịch trong quá trình vận hành.

Dữ liệu log đóng vai trò quan trọng trong việc giám sát, chẩn đoán và duy trì độ tin cậy của hệ thống. Tuy nhiên, khối lượng và tốc độ sinh log ngày càng tăng đã khiến việc giám sát thủ công trở nên bất khả thi. **Phát hiện bất thường dựa trên log (Log-based Anomaly Detection)** đã trở thành một lĩnh vực nghiên cứu quan trọng.

### 1.1.1 Từ Học Máy Truyền Thống đến Mô Hình Ngôn Ngữ Lớn

**Giai đoạn 1: Phương pháp học máy cổ điển (2015-2018)**  
Các phương pháp đầu tiên sử dụng thuật toán học máy truyền thống như PCA, Isolation Forest, và k-NN. **LightAD** sử dụng SVD kết hợp các bộ phân loại đơn giản đạt F1-score = 0.998 trên HDFS.

**Ưu điểm:** Nhanh, hiệu quả.  
**Hạn chế:** Phụ thuộc feature engineering thủ công.

**Giai đoạn 2: Deep learning và Transformer (2019-2023)**  
**LogFormer** áp dụng Transformer để học các phụ thuộc dài hạn, đạt F1 = 0.993 trên BGL.

**Ưu điểm:** Học ngữ nghĩa tự động.  
**Hạn chế:** Yêu cầu dữ liệu lớn, chi phí cao.

**Giai đoạn 3: LLM và RAG (2023-nay)**  
**LogRAG** kết hợp RAG với LLM cho zero-shot detection và explainability, đạt F1 = 0.846 trên BGL.

**Ưu điểm:** Zero-shot, explainable.  
**Hạn chế:** Chi phí API cao, latency lớn.

### 1.1.2 Khoảng Trống Nghiên Cứu

**Vẫn chưa có nghiên cứu nào so sánh toàn diện ba paradigm này** trên cùng dataset và giao thức. Các vấn đề còn mở:

1. **Hiệu suất thực tế:** Liệu LLM có vượt ML đơn giản?
2. **Cost-benefit:** LLM có đáng với chi phí cao gấp nghìn lần?
3. **LLM scale gap:** GPT-4o-mini vs Mistral-7B khác nhau thế nào?
4. **Cải tiến RAG:** Có thể tối ưu retrieval không?

---

## 1.2 Mục Tiêu Nghiên Cứu

**MT1:** So sánh hiệu suất 3 phương pháp trên 2 datasets với 2 LLM backbones  
**MT2:** Phân tích chi phí tính toán (latency, memory, API cost)  
**MT3:** Xác định vùng Pareto-optimal  
**MT4:** Đề xuất LogRAG-TG (Template-Guided Retrieval)  
**MT5:** Cung cấp hướng dẫn thực hành

---

## 1.3 Các Câu Hỏi Nghiên Cứu

**CĐ1:** Phương pháp nào đạt F1 cao nhất?  
**CĐ2:** Chi phí tính toán của từng phương pháp?  
**CĐ3:** Phương pháp nào Pareto-optimal?  
**CĐ4:** LogRAG-TG cải thiện bao nhiêu % về F1 và giảm bao nhiêu % API cost?

---

## 1.4 Đóng Góp

**ĐG1:** Benchmark đầu tiên so sánh 3 paradigm  
**ĐG2:** Phân tích cost-benefit đầu tiên  
**ĐG3:** Đề xuất LogRAG-TG  
**ĐG4:** Phát hiện: ML đơn giản vẫn vượt trội, LLM scale gap lớn  
**ĐG5:** Reproducibility package (GitHub/Kaggle)

---

## 1.5 Phạm Vi và Giới Hạn

**Phạm vi:** HDFS (575K blocks) + BGL (86K windows), 3 phương pháp, 2 LLMs, 40 runs

**Giới hạn:**  
- L1: Chỉ 2 datasets  
- L2: Chỉ 2 LLM backbones  
- L3: Không cross-dataset  
- L4: Chỉ Kaggle environment

---

## 1.6 Cấu Trúc Luận Văn

- **Chương 1:** Giới thiệu
- **Chương 2:** Nền tảng (32 papers)
- **Chương 3:** Phương pháp luận
- **Chương 4:** Kết quả (22 bảng, 6 hình)
- **Chương 5:** Thảo luận
- **Chương 6:** Kết luận

---

**Word count:** ~1,000 từ (mục tiêu: 8-10 trang khi format)
