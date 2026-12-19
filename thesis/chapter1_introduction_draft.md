# CHƯƠNG 1: GIỚI THIỆU

> **Bản thảo hoàn chỉnh v2.1** — 2026-12-19 (đồng bộ 100% với Đề cương S01, Chương 2–6, **105 runs chính thức 5 seeds + 3 ablations + đối chiếu 4 LLM backbones**, **0 `[TBD]`**)

## 1.1. Bối cảnh nghiên cứu

Trong kỷ nguyên điện toán đám mây và các hệ thống phân tán quy mô lớn, dữ liệu log vận hành đóng vai trò xương sống trong việc giám sát, phát hiện sự cố và duy trì độ tin cậy dịch vụ (AIOps/SRE). Tuy nhiên, khối lượng log lên đến hàng triệu dòng mỗi giờ cùng sự biến đổi liên tục của cấu trúc thông điệp (*template drift*) khiến việc giám sát thủ công hoàn toàn bất khả thi. **Phát hiện bất thường dựa trên dữ liệu log (Log-based Anomaly Detection)** vì thế đã trở thành một chủ đề nghiên cứu cốt lõi trong kỹ nghệ phần mềm và vận hành hệ thống.

### 1.1.1. Ba thế hệ công nghệ: Từ Học máy cổ điển đến Mô hình Ngôn ngữ Lớn

1. **Thế hệ 1 — Học máy cổ điển có giám sát / so khớp ngữ nghĩa đơn giản:**  
   Đại diện tiêu biểu gần đây là **LightAD** (Yu et al., ICSE 2024), chứng minh rằng các bộ phân loại cổ điển trên vector đếm sự kiện thô (**KNN $k=1$**, **Decision Tree**, **SLFN** 25 nơ-ron ẩn) đạt $F_1 = 0.9962\text{–}0.9990$ trên HDFS, còn so khớp khoảng cách Jaccard trên tập từ loại chữ số (`semantics_match`) đạt $F_1 = 0.9802$ trên BGL mà không cần GPU.
2. **Thế hệ 2 — Học sâu chuỗi và Transformer chuyển giao:**  
   Đại diện là **LogFormer** (Guo et al., AAAI 2024), kết hợp nhúng ngữ nghĩa câu **Sentence-BERT** đóng băng với kiến trúc 4 lớp Transformer Encoder và **Bottleneck Serial Adapter** (chỉ cập nhật ~2.87% tham số khi thích ứng miền đích), công bố $F_1 = 0.98$ trên HDFS, $0.97$ trên BGL và $0.99$ trên Thunderbird.
3. **Thế hệ 3 — Bán giám sát kết hợp Mô hình Ngôn ngữ Lớn và RAG:**  
   Đại diện là **LogRAG** (Zhang et al., ISSRE 2024), sử dụng kiến trúc **bán giám sát 2 giai đoạn** — **DeepSVDD** huấn luyện chỉ trên log bình thường (không cần nhãn bất thường) kết hợp hậu kiểm **RAG + LLM** (`prompt5` CoT 3 bước trả về JSON `{is_anomaly, reason}`), công bố $F_1 = 0.898$ (Mistral, $w=200$) và $0.888$ (ChatGPT, $w=0.5\text{h}$) trên BGL cùng khả năng giải thích bằng ngôn ngữ tự nhiên.

### 1.1.2. Khoảng trống nghiên cứu

Mặc dù mỗi thế hệ công nghệ đều công bố kết quả ấn tượng, vẫn thiếu một **nghiên cứu thực nghiệm so sánh công bằng cả ba hướng tiếp cận** trên cùng phân chia dữ liệu thống nhất (không rò rỉ), cùng đơn vị đánh giá và cùng khung đo chi phí – hiệu năng – khả năng giải thích. Bốn câu hỏi cốt lõi còn bỏ ngỏ:
1. Trên cùng unified split (kể cả môi trường *template drift* mạnh như BGL theo thời gian), mô hình phức tạp (Transformer/LLM) có thực sự vượt học máy cổ điển?
2. Chi phí tính toán (thời gian, độ trễ, RAM/VRAM) và chi phí API thực tế đánh đổi ra sao với độ chính xác?
3. Giữa LLM mã nguồn mở lượng tử hóa cục bộ (**Mistral-7B-Instruct-v0.2 4-bit NF4**, \$0 API) và các tầng LLM thương mại OpenAI (**GPT-4.1** flagship, đối chiếu **GPT-4.1-mini** & **GPT-4o-mini** sau khi `gpt-3.5-turbo-0125` bị ngừng phục vụ ngày 23/10/2026), khoảng cách thực tế khi chạy trên cùng Knowledge Base sạch rò rỉ là gì?
4. Có thể cải thiện chất lượng truy xuất RAG bằng thông tin đồng xuất hiện cấu trúc (**LogRAG-TG**) để xử lý tình trạng truy xuất rỗng trên các template chưa từng thấy không?

---

## 1.2. Mục tiêu nghiên cứu

- **MT1:** Thiết lập giao thức benchmark thống nhất, minh bạch, không rò rỉ dữ liệu theo chuẩn ACM SIGSOFT Empirical Standards trên **HDFS_v1** và **BGL**.
- **MT2:** Đánh giá toàn diện độ chính xác ($P, R, F_1$, PR-AUC, FPR), hiệu năng tính toán (thời gian, latency, RAM/VRAM) và chi phí tiền tệ (API USD, giờ GPU) của **LightAD**, **LogFormer** và **LogRAG** (với LLM cục bộ **Mistral-7B 4-bit** và nhánh API **GPT-4.1-2025-04-14**, kèm đối chiếu độ nhạy `gpt-4.1-mini` & `gpt-4o-mini`).
- **MT3:** Phân tích lỗi định lượng (FP/FN, tác động của *template drift* và chất lượng truy xuất KB) cùng đánh giá khả năng giải thích của LLM **tự động & khách quan** trên toàn bộ tập kiểm thử (loại bỏ thiên vị tác giả).
- **MT4:** Đề xuất và đánh giá cải tiến **LogRAG-TG** (*Template-Guided Retrieval* dựa trên ma trận đồng xuất hiện PPMI và cơ chế fallback ngữ cảnh cho unseen templates).
- **MT5:** Xây dựng hướng dẫn ra quyết định (*Decision Guidelines*) lựa chọn phương pháp phù hợp theo ràng buộc triển khai thực tế.

---

## 1.3. Các câu hỏi nghiên cứu và nội dung phát triển

- **RQ1 (Độ chính xác):** Ba phương pháp (LightAD, LogFormer, LogRAG) so sánh như thế nào về Precision, Recall, $F_1$ và PR-AUC trên HDFS_v1 và BGL dưới unified splits?
- **RQ2 (Hiệu năng & Tài nguyên):** Sự đánh đổi về thời gian huấn luyện, độ trễ suy luận, thông lượng và tiêu thụ RAM/VRAM giữa ba thế hệ phương pháp là gì?
- **RQ3 (Chi phí & LLM Backbone):** Chi phí API thực tế và tương quan hiệu năng giữa **Mistral-7B 4-bit cục bộ** (\$0 API) và các tầng API thương mại (**GPT-4.1** / **GPT-4.1-mini** / **GPT-4o-mini**) trên cùng Knowledge Base cục bộ ra sao?
- **RQ4 (Phân tích lỗi, Template Drift & Khả năng giải thích):** Các mô hình thất bại ở những dạng bất thường nào (template drift, bất thường chuỗi, truy xuất rỗng) và mức độ hữu ích của lời giải thích từ LLM?
- **ND4 (Đề xuất cải tiến — LogRAG-TG):** Truy xuất định hướng theo đồng xuất hiện template (PPMI + contextual fallback cho unseen templates) cải thiện chất lượng truy xuất và $F_1$ của LogRAG như thế nào trên cả hai LLM backbone?

---

## 1.4. Đóng góp chính của luận văn

1. **Benchmark thống nhất đầu tiên trên 3 thế hệ (ML cổ điển, Transformer, LLM+RAG):** Tái lập trung thực mã nguồn gốc trên unified splits cố định (HDFS `80/10/10` phân tầng; BGL `70/15/15` theo thời gian, cửa sổ 20s/10s) với **105 runs chính thức 5 seeds + 3 ablations ND4** (`runs/`, 216 thư mục artifact chuẩn hóa, kèm 2 bộ đối chiếu quy mô LLM) và nhật ký kiểm toán sai lệch minh bạch (`experiments/deviations_log.md`).
2. **Phát hiện thực nghiệm mới có giá trị học thuật và thực tiễn:**
   - Trên HDFS ổn định, **LightAD `dt`** đạt $F_1 = 0.9996$ trong 1.2s CPU, vượt LogFormer ($0.8984\text{–}0.9033$, `99.6%` FN do cắt `win=20`) và phơi bày giới hạn cấu trúc của LogRAG đơn-template ($F_1 = 0.33\text{–}0.36$, dù $P = 1.0000$).
   - Trên BGL có 83.5% unseen template drift, biểu diễn đặc trưng quyết định thành bại: `semantics_match` đạt $0.9665$ so với Drain count-vector $0.5075$ ($+0.459$ $F_1$); LogFormer `scratch` đạt $0.8825$ nhờ Sentence-BERT (`adapter` `HDFS→BGL` gặp *negative transfer* `-0.0555`).
   - Ở nhánh bán giám sát (0 nhãn bất thường), **LogRAG-Mistral 4-bit cục bộ** (\$0 API, 2.43 GB VRAM) đạt $F_1 = 0.8260$ trên BGL — ngang ngửa **LogFormer `adapter` có giám sát** ($0.8270$) và vượt xa cả 3 tầng OpenAI (`gpt-4.1`: $0.3609$, `gpt-4o-mini`: $0.3469$, `gpt-4.1-mini`: $0.3270$) do thiên lệch quá bảo thủ dưới retrieval rỗng tồn tại xuyên quy mô OpenAI.
3. **Đề xuất cải tiến LogRAG-TG (ND4):** Tích hợp ma trận đồng xuất hiện PPMI không giám sát, cơ chế *contextual fallback* cho unseen templates và *Hybrid Soft PPMI*, giảm **85.3%** không gian KB, cắt **66%** retrieval rỗng và đưa **`LogRAG-TG (Mistral 4-bit, \$0 API, 2.26 GB VRAM)` đạt $F_1 = 0.9205$ trên BGL** (`+0.0944` vs baseline, vượt cả `LogFormer scratch` có giám sát `0.8825` và mọi mốc BGL trong bài báo gốc!).
4. **Gói tái lập hoàn chỉnh (Open Science):** Mã nguồn runner thống nhất, notebook Kaggle tái lập 1 chạm, bộ kiểm toán không rò rỉ tự động (`test_access.log`, `lograg_kb_audit_{hdfs,bgl}.json`) và cây quyết định triển khai cho kỹ sư vận hành.

---

## 1.5. Phạm vi và giới hạn

- **Phạm vi:** Hai tập dữ liệu chuẩn **HDFS_v1** (`575,061` blocks) và **BGL** (`4,713,479` dòng / `86,410` cửa sổ 20s/10s); 3 baseline (LightAD, LogFormer, LogRAG) + đề xuất **LogRAG-TG**; LLM cục bộ **Mistral-7B-Instruct-v0.2 4-bit NF4** & nhánh API chính **GPT-4.1-2025-04-14** (kèm 2 bộ đối chiếu quy mô lưu trữ **GPT-4.1-mini-2025-04-14** & **GPT-4o-mini-2024-07-18**); 5 seeds cố định `[42, 123, 456, 789, 2024]` trên Kaggle Notebooks (Tesla T4, 29 GB RAM).
- **Giới hạn chính:** (L1) Giới hạn ở 2 bộ dữ liệu kinh điển HDFS và BGL; (L2) Chỉ đánh giá 2 LLM backbone đại diện; (L3) Mã nguồn công khai `LogFormer/model.py` không bao gồm mô-đun Log-Attention; (L4) Đánh giá ngoại tuyến trên môi trường Kaggle (chi tiết trình bày ở Chương 5).

---

## 1.6. Cấu trúc luận văn

- **Chương 1:** Giới thiệu bối cảnh, mục tiêu, câu hỏi nghiên cứu và đóng góp chính.
- **Chương 2:** Tổng quan lý thuyết và các nghiên cứu liên quan (32 công trình Q1/Q2, 2015–2025).
- **Chương 3:** Phương pháp nghiên cứu, giao thức thực nghiệm chuẩn hóa (D1–D11) và thiết kế LogRAG-TG.
- **Chương 4:** Kết quả thực nghiệm, kiểm định thống kê (Mann-Whitney U, Holm, $A_{12}$) và đánh giá LogRAG-TG.
- **Chương 5:** Thảo luận cơ chế phát hiện, đối chiếu văn liệu, *Threats to Validity* và hướng dẫn ra quyết định.
- **Chương 6:** Kết luận và hướng phát triển tương lai.
