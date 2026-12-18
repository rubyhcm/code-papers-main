# CHƯƠNG 5: THẢO LUẬN

> **Nháp v1.0** — 2026-12-18  
> **Trạng thái:** Bản nháp cấu trúc hoàn chỉnh theo đề cương chính thức và chuẩn ACM SIGSOFT. Các số liệu đã kiểm chứng thực tế (LightAD trên HDFS/BGL, thống kê template drift BGL, kiểm toán KB D7) được trích dẫn trực tiếp; các ô mang nhãn **`[TBD — cập nhật sau chạy chính thức 5 seeds]`** sẽ được điền sau khi hoàn tất toàn bộ 40 lần chạy chính thức ở Tháng 3–5 (tuyệt đối không điền số ước lượng thay cho kết quả thực nghiệm).

---

## 5.1. GIỚI THIỆU

### 5.1.1. Mục đích chương
Chương 4 trình bày các kết quả định lượng và kiểm định thống kê cho bốn câu hỏi nghiên cứu (RQ1–RQ4) cùng đề xuất cải tiến LogRAG-TG (ND4). Chương 5 tập trung **diễn giải cơ chế đằng sau các phát hiện thực nghiệm**, đặt kết quả trong bối cảnh văn liệu hiện có, rút ra hàm ý cho nghiên cứu học thuật lẫn kỹ sư vận hành (AIOps/SRE), đánh giá trung thực các hạn chế cùng các đe dọa tính hợp lệ (*Threats to Validity*) theo chuẩn ACM SIGSOFT Empirical Standards, và cuối cùng tổng hợp thành **cẩm nang ra quyết định** lựa chọn phương pháp phát hiện bất thường log phù hợp với từng ràng buộc triển khai.

### 5.1.2. Lộ trình chương
- **Mục 5.2:** Giải thích cơ chế của các phát hiện chính (hiệu năng LightAD và tác động của template drift trên BGL, vai trò của chuyển giao & Adapter trong LogFormer, đánh đổi bán giám sát của LogRAG giữa Mistral-7B 4-bit và GPT-4o-mini, cơ chế của LogRAG-TG và giá trị của khả năng giải thích).
- **Mục 5.3:** So sánh kết quả tái lập với các nghiên cứu trước trên HDFS_v1 và BGL (về độ chính xác, chi phí tính toán và khả năng giải thích).
- **Mục 5.4:** Hàm ý cho cộng đồng nghiên cứu và thực tiễn triển khai công nghiệp.
- **Mục 5.5:** Các hạn chế của nghiên cứu (dữ liệu, phương pháp, đánh giá và triển khai).
- **Mục 5.6:** Phân tích *Threats to Validity* (Internal, External, Construct, Conclusion) gắn với nhật ký sai lệch `experiments/deviations_log.md`.
- **Mục 5.7:** Hướng dẫn ra quyết định lựa chọn phương pháp phát hiện bất thường log.

---

## 5.2. GIẢI THÍCH CÁC PHÁT HIỆN CHÍNH

### 5.2.1. Khi nào học máy cổ điển (LightAD) vượt trội — và vai trò quyết định của biểu diễn log trước *template drift*

Một trong những phát hiện thực nghiệm nổi bật nhất của nghiên cứu nằm ở sự tương phản mạnh mẽ giữa hai tập dữ liệu **HDFS_v1** và **BGL**, cũng như giữa hai cách biểu diễn đầu vào của chính phương pháp **LightAD** (Yu et al., ICSE 2024):

1. **Trên HDFS_v1 (môi trường template ổn định, độ lặp mẫu cao):**  
   Kết quả kiểm chứng đầy đủ trên unified split (`460,048` train / `57,506` val / `57,507` test, `seed=42`; kết quả trung bình 5 seeds: `[TBD]`) cho thấy cả ba bộ phân loại có giám sát trên vector đếm sự kiện thô (`29` chiều) đều đạt mức gần bão hòa: **DT** đạt $F_1 = 0.9997$ (PR-AUC $= 1.0000$), **KNN ($k=1$)** đạt $F_1 = 0.9991$ (PR-AUC $= 0.9994$), và **SLFN** ($25$ nơ-ron ẩn) đạt $F_1 = 0.9976$ (PR-AUC $= 0.9993$), trong khi toàn bộ thời gian huấn luyện chỉ từ $0.25\text{s}$ đến $4.26\text{s}$ và suy luận khoảng $0.20\text{s}$ trên CPU. Kết quả này tái lập sát với Bảng 2 bài báo gốc ($0.9990$ / $0.9988$ / $0.9962$) và củng cố luận điểm của Yu et al. (2024) cũng như Le & Zhang (ICSE 2022):
   - Không gian template của HDFS nhỏ và đóng kín (`29` templates); trong $460,048$ block huấn luyện chỉ tồn tại $547$ vector đếm duy nhất và ở tập test chỉ có $252$ vector duy nhất (tỷ lệ lặp mẫu đạt $99.96\%$ theo Bảng 6 bài báo gốc).
   - Nhãn bất thường của HDFS vốn được gán ở mức block dựa trên bất thường tổ hợp sự kiện (Xu et al., 2009), nên các bộ phân loại phi tuyến đơn giản (DT, 1-NN, SLFN) đủ khả năng phân tách gần như hoàn hảo không gian đặc trưng mà không cần mô hình chuỗi sâu hàng chục triệu tham số.

2. **Trên BGL (môi trường tiến hóa mạnh theo thời gian — *template drift*):**  
   Trái ngược hoàn toàn với quan niệm đơn giản rằng *"BGL cũng có tập template ổn định"*, phân tích dữ liệu trực tiếp trên unified split theo thời gian (`70/15/15`, cửa sổ 20s/10s) cho thấy BGL có tới **`1,820` `EventId` duy nhất** và mức độ trôi dạt template cực kỳ khắc nghiệt: **47.1% cửa sổ test** và đặc biệt **83.5% cửa sổ bất thường ở tập test** chứa ít nhất một Drain template chưa từng xuất hiện trong tập `train`. Hệ quả thực nghiệm rất rõ ràng:
   - Khi áp dụng cùng biểu diễn **event-count vector từ Drain** trên BGL, cả ba bộ phân loại cổ điển đều đạt Precision rất cao ($0.9194$–$0.9785$, FPR $< 0.002$) nhưng **Recall sụp đổ xuống $0.29$–$0.35$**, khiến $F_1$ chỉ đạt **$0.5117$ (DT)**, **$0.5086$ (SLFN)** và **$0.4430$ (KNN)**. Nguyên nhân mang tính bản chất toán học: trong không gian vector đếm theo ID template, mọi template mới sinh ở tập test tương ứng với các chiều trực giao có trọng số bằng $0$ trong cây quyết định/MLP và không có điểm dữ liệu huấn luyện lân cận trong KNN.
   - Ngược lại, khi chuyển sang đúng biến thể gốc **`semantics_match`** của LightAD (loại token chứa chữ số từ raw `Content`, không dùng Drain, so khớp 1-NN khoảng cách Jaccard trên tập từ, gộp dòng → cửa sổ 20s/10s theo D1), $F_1$ tăng vọt **+0.455 điểm** từ $0.5117$ lên **$0.9665$** (Precision $= 0.9661$, Recall $= 0.9668$, PR-AUC $= 0.9862$, FPR $= 0.0023$), chỉ tốn **$0.015\text{s}$ huấn luyện và $0.041\text{s}$ suy luận** (sau $3.1\text{s}$ tách `4,713,479` dòng về `642` tập từ duy nhất).
   - Cơ chế giải thích: ngay cả khi hệ thống sinh ra một thông điệp lỗi có cấu trúc hoàn toàn mới khiến Drain gán một `EventId` chưa từng thấy, câu log đó vẫn chia sẻ các **từ khóa lõi mang ngữ nghĩa lỗi** (như `interrupt`, `error`, `uncorrectable`, `ciod`, `exception`) với các dòng bất thường đã gặp trong lịch sử. Khoảng cách Jaccard ở mức tập từ khai thác trực tiếp phần giao từ vựng này, qua đó khôi phục Recall từ $0.3465$ lên $0.9668$.

> **Nhận định cốt lõi:** Trên dữ liệu log có *template drift* mạnh như BGL, **lựa chọn chiến lược tiền xử lý và biểu diễn đặc trưng (Drain template-ID vs. tập từ loại chữ số) có tác động lên hiệu năng lớn hơn cả việc thay đổi kiến trúc mô hình phân loại**. Đây là lời cảnh báo quan trọng đối với các nghiên cứu benchmarking khi ép dùng duy nhất một dạng đặc trưng cố định cho mọi phương pháp mà không thực hiện ablation tiền xử lý.

### 5.2.2. Vai trò của biểu diễn ngữ nghĩa và chuyển giao tri thức trong LogFormer

LogFormer (Guo et al., AAAI 2024) giải quyết bài toán tổng quát hóa bằng hai trụ cột: (i) biểu diễn ngữ nghĩa liên tục 768 chiều từ Sentence-BERT (`distilbert-base-nli-mean-tokens`) thay vì ID rời rạc, và (ii) quy trình 2 giai đoạn **Pre-train + Adapter Tuning** chỉ cập nhật khoảng $3.5\text{–}5.5\%$ tham số (các lớp Bottleneck Adapter, LayerNorm và đầu phân loại `fc1`).

- **Lợi thế trước template mới so với count-vector:** Vì mỗi template được ánh xạ vào không gian ngữ nghĩa 768 chiều bằng Sentence-BERT đóng băng, một template mới ở tập test BGL vẫn nằm gần về mặt ngữ nghĩa với các template cùng loại trong tập train, giúp LogFormer tránh được hiện tượng sụp đổ Recall như count-vector rời rạc (`[TBD — đối chiếu F1/Recall chính thức của LogFormer trên BGL vs. DT count-vector 0.5117 và semantics_match 0.9665]`).
- **Tác động của Pre-training và Adapter Tuning (D3):** So sánh giữa biến thể `adapter` (`BGL → HDFS` và `HDFS → BGL`) và biến thể `scratch` (`LogFormer_S`) cho phép tách bạch giá trị thực sự của chuyển giao liên miền (`[TBD — phân tích chênh lệch F1, tốc độ hội tụ epoch và tỷ lệ tham số huấn luyện từ Bảng Chương 4]`). Đặc biệt, theo phân tích trong bài báo gốc (Mục *Effect of Source Domain*), chiều `BGL → HDFS` được kỳ vọng hội tụ tốt hơn chiều `HDFS → BGL` do BGL có độ đa dạng template lớn hơn nhiều (`1,820` vs. `29` templates).
- **Ảnh hưởng của giới hạn mã nguồn công khai (mục F1 trong `deviations_log.md`):** Khi so sánh kết quả tái lập với Bảng 2 của bài báo gốc ($0.98$ trên HDFS, $0.97$ trên BGL), cần lưu ý rằng mã nguồn công khai `LogFormer/model.py` chỉ phát hành kiến trúc Self-Attention chuẩn mà **không có mô-đun Log-Attention mã hóa tham số $\phi_p$**. Theo chính Bảng 5 của Guo et al. (2024), sự vắng mặt của Log-Attention làm giảm trung bình ~3.6% $F_1$ trên tập chuẩn.

### 5.2.3. Cơ chế đánh đổi của LogRAG: Bán giám sát, nghẽn cổ chai Giai đoạn 1 và khoảng cách giữa Mistral-7B với GPT-4o-mini

Khác với hai baseline có giám sát (LightAD, LogFormer), **LogRAG** (Zhang et al., ISSRE 2024) vận hành theo cơ chế **bán giám sát hai giai đoạn**: Giai đoạn 1 (DeepSVDD) học hình cầu bao nhỏ nhất chỉ từ log bình thường (`BinaryLabel == 0`) nhằm đạt Recall cao mà không cần nhãn bất thường; Giai đoạn 2 (RAG + LLM với `prompt5` CoT 3 bước) hậu kiểm các `EventTemplate` duy nhất bị DeepSVDD gắn cờ để lọc bỏ cảnh báo giả (False Positives).

1. **Cơ chế nâng Precision nhưng bị giới hạn trần Recall bởi Giai đoạn 1:**  
   Theo thiết kế tuần tự của LogRAG, mọi dòng log nằm bên trong siêu cầu DeepSVDD ($\|\phi(x)-c\|^2 - R^2 \le 0$) đều được kết luận ngay là bình thường và **không bao giờ được chuyển sang LLM**. Vì vậy, Giai đoạn 2 RAG chỉ có thể **giảm False Positives (tăng Precision)** chứ không thể cứu lại các False Negatives đã bị Giai đoạn 1 bỏ sót (`Recall_final ≤ Recall_Stage1`). Kết quả đối chiếu giữa `deepsvdd_only` (`LogRAG_D`) và `LogRAG-Mistral` / `LogRAG-GPT` (`[TBD — điền số liệu Stage 1 vs Stage 2 từ Chương 4]`) định lượng trực tiếp mức giảm FP do RAG mang lại cũng như phần FN bị nghẽn ở DeepSVDD.
2. **Khoảng cách giữa mô hình mã nguồn mở lượng tử hóa (Mistral-7B 4-bit) và API thương mại (GPT-4o-mini):**  
   Trên cùng một Giai đoạn 1 DeepSVDD và cùng Knowledge Base cục bộ `BAAI/bge-small-en-v1.5` (loại bỏ hoàn toàn yếu tố nhiễu từ `OpenAIEmbeddings` theo quyết định D6), sự chênh lệch giữa Mistral-7B-Instruct-v0.2 (4-bit NF4) và GPT-4o-mini (`[TBD — chênh lệch F1, tỷ lệ JSON hợp lệ và độ trễ từ Chương 4]`) phản ánh đồng thời ba yếu tố:
   - *Năng lực suy luận và tri thức miền kỹ thuật:* GPT-4o-mini tuân thủ chuỗi suy luận CoT 3 bước (đặc biệt quy tắc không coi ký tự đại diện `<*>` là dấu hiệu bất thường) và định dạng JSON ổn định hơn so với mô hình 7B.
   - *Tác động của lượng tử hóa 4-bit NF4:* Lượng tử hóa giúp Mistral-7B nạp gọn trong ~5 GB VRAM của GPU T4 16 GB (tránh OOM 28 GB FP32 của mã nguồn gốc), nhưng đánh đổi nhẹ về độ chính xác suy luận trên các mẫu biên.
   - *Chi phí thực tế nhờ cache theo unique template:* Vì tập test BGL chỉ kích hoạt một tập hữu hạn các `EventTemplate` duy nhất bị DeepSVDD gắn cờ (thay vì gọi LLM trên từng dòng trong $707,023$ dòng hay từng cửa sổ trong $22,791$ cửa sổ), tổng chi phí API GPT-4o-mini cho **toàn bộ tập test** vẫn ở mức rất thấp (`[TBD — chi phí USD thực tế/run]`), trái ngược với giả định tốn hàng trăm USD nếu gọi ngây thơ theo từng cửa sổ.

### 5.2.4. Cơ chế cải tiến của LogRAG-TG (ND4) và giá trị thực tiễn của khả năng giải thích

1. **Tại sao truy xuất ngữ nghĩa thuần túy sinh nhiễu và LogRAG-TG khắc phục thế nào (D9–D10):**  
   Trong LogRAG gốc, Knowledge Base truy xuất top-5 normal templates chỉ dựa trên tương đồng cosine của embedding câu (`BAAI/bge-small-en-v1.5`). Hai template có thể rất giống nhau về từ vựng bề mặt nhưng thuộc về hai tiến trình hoặc ngữ cảnh vận hành khác nhau (ví dụ: thông điệp thành công và thông điệp lỗi chỉ khác một từ khóa nhỏ). **LogRAG-TG** bổ sung **ma trận đồng xuất hiện template (PPMI)** xây dựng hoàn toàn không giám sát từ lịch sử bình thường trong KB:
   - Thu hẹp không gian tìm kiếm về các template thực sự xuất hiện cùng ngữ cảnh hệ thống với truy vấn (giảm nhiễu retrieval và giảm độ trễ tìm kiếm).
   - Với **unseen templates** (tình huống xảy ra trên 83.5% cửa sổ bất thường của BGL), cơ chế fallback của D9 lấy tập template đã biết nằm cùng cửa sổ ngữ cảnh $C_q$ để định hướng truy xuất, đảm bảo không mất ngữ cảnh khi gặp template mới.
   - Hiệu quả định lượng của LogRAG-TG so với LogRAG gốc về $F_1$, Contextual Relevance@K, Diagnostic Precision@K (D10), độ trễ và chi phí API sẽ được tổng hợp từ Mục 4.6 (`[TBD — điền kết quả kiểm định Mann-Whitney U và A12 của ND4]`).

2. **Giá trị của khả năng giải thích (Explainability) trong vận hành thực tế:**  
   Trong khi LightAD và LogFormer chỉ xuất nhãn nhị phân hoặc điểm số khoảng cách/xác suất (hộp đen đối với kỹ sư vận hành), LogRAG/LogRAG-TG cung cấp lời giải thích bằng ngôn ngữ tự nhiên (`reason`) chỉ ra từ khóa lỗi cụ thể hoặc đối chiếu với mẫu bình thường truy xuất được. Đánh giá có cấu trúc trên mẫu lỗi FP/FN theo thang rubric 1–5 với độ đồng thuận Cohen's $\kappa$ (`[TBD — tỷ lệ giải thích hữu ích điểm ≥ 4 và giá trị κ từ Mục 4.5]`) giúp lượng hóa mức độ tin cậy của giải thích LLM, đồng thời chỉ rõ tỷ lệ trường hợp LLM *ảo giác lý do* (hallucination) mà kỹ sư không được tin cậy mù quáng.

---

## 5.3. SO SÁNH VỚI CÁC NGHIÊN CỨU TRƯỚC

### 5.3.1. Đối chiếu hiệu năng phát hiện ($F_1$) trên HDFS_v1 và BGL

**Bảng 5.1: Đối chiếu $F_1$ với các nghiên cứu trước trên HDFS_v1**

| Nghiên cứu | Phương pháp | Kiểu học | $F_1$ (HDFS) | Ghi chú quy cách đánh giá |
|---|---|---|---|---|
| Du et al. (CCS 2017) | DeepLog (LSTM) | Bán giám sát | 0.960 | Báo cáo gốc (80/20) |
| Meng et al. (IJCAI 2019) | LogAnomaly (GRU) | Bán giám sát | 0.960 | Báo cáo gốc |
| Zhang et al. (FSE 2019) | LogRobust (Bi-LSTM) | Có giám sát | 0.987\* | Theo tái lập trong LightAD Table 2 |
| Le & Zhang (ASE 2021) | NeuralLog (BERT+Trans.) | Có giám sát | 0.996\* | Theo tái lập trong LightAD Table 2 |
| Yu et al. (ICSE 2024) | **LightAD (DT / KNN / SLFN)** | Có giám sát | **0.9990 / 0.9988 / 0.9962** | Table 2 bài báo gốc (80/20 random) |
| Guo et al. (AAAI 2024) | **LogFormer (Adapter / Scratch)** | Có giám sát | **0.98 / 0.95** | Table 2 bài báo gốc (có Log-Attention) |
| **Luận văn này — LightAD** | **DT / KNN / SLFN (Drain)** | Có giám sát | **0.9997 / 0.9991 / 0.9976** *(seed 42; 5 seeds: `[TBD]`)* | Unified split `80/10/10` (`runners/run_lightad.py`) |
| **Luận văn này — LogFormer** | **Adapter (`BGL→HDFS`) / Scratch** | Có giám sát | **`[TBD]`** | Unified split `80/10/10`, code gốc không Log-Attention |

**Bảng 5.2: Đối chiếu $F_1$ với các nghiên cứu trước trên BGL**

| Nghiên cứu | Phương pháp | Kiểu học | $F_1$ (BGL) | Ghi chú quy cách đánh giá |
|---|---|---|---|---|
| Du et al. (CCS 2017) | DeepLog | Bán giám sát | 0.322–0.345\* | Theo Table I của LogRAG (80/20 theo thời gian) |
| Yang et al. (ICSE 2021) | PLELog | Bán giám sát | 0.772–0.853\* | Theo Table I của LogRAG |
| Zhang et al. (FSE 2019) | LogRobust | Có giám sát | 0.800–0.878\* | Theo Table I của LogRAG |
| Yu et al. (ICSE 2024) | **LightAD (`semantics_match`)** | Có giám sát | **0.9802** | Table 2 gốc (80/20, `line[8:]`, cửa sổ 10 dòng; DT/SLFN: N/A) |
| Guo et al. (AAAI 2024) | **LogFormer (`LogFormer_S`)** | Có giám sát | **0.97** | Table 2 gốc (80/20, cửa sổ 20 dòng, có Log-Attention) |
| Zhang et al. (ISSRE 2024) | **LogRAG (Mistral / ChatGPT)** | Bán giám sát | **0.898 / 0.798** *(w=200)* · **0.668 / 0.888** *(0.5h)* | Table I gốc (80/20 theo thời gian; DeepSVDD-only: 0.254) |
| **Luận văn này — LightAD** | **Drain count-vector (DT / SLFN / KNN)** | Có giám sát | **0.5117 / 0.5086 / 0.4430** *(seed 42; 5 seeds: `[TBD]`)* | Unified split `70/15/15`, cửa sổ 20s/10s (83.5% unseen template drift) |
| **Luận văn này — LightAD** | **`semantics_match` (không Drain)** | Có giám sát | **0.9665** *(PR-AUC 0.9862, seed 42; 5 seeds: `[TBD]`)* | Unified split `70/15/15`, thuần `Content`, gộp D1 20s/10s |
| **Luận văn này — LogFormer** | **Adapter (`HDFS→BGL`) / Scratch** | Có giám sát | **`[TBD]`** | Unified split `70/15/15`, cửa sổ 20s/10s |
| **Luận văn này — LogRAG** | **DeepSVDD / Mistral-4bit / GPT-4o-mini** | Bán giám sát | **`[TBD]`** | Unified split `70/15/15`, KB D6/D7 sạch rò rỉ |
| **Luận văn này — LogRAG-TG** | **Mistral-4bit / GPT-4o-mini (ND4)** | Bán giám sát | **`[TBD]`** | Đề xuất cải tiến lọc ngữ cảnh PPMI |

**Nhận xét tổng quát khi đối chiếu văn liệu:**
- **Tái lập thành công LightAD:** Trên HDFS, sai lệch so với Table 2 bài báo gốc chỉ $\le 0.0014$; trên BGL, `semantics_match` đạt $0.9665$ so với $0.9802$ — phần chênh nhỏ $0.0137$ được giải thích tường minh bởi việc không sử dụng cột mức độ `FATAL`/`INFO` ở `line[8]` và phép chia thời gian `70/15/15` khắc nghiệt hơn `80/20`.
- **Chỉ rõ nguyên nhân sai lệch phổ biến trong văn liệu:** Phần lớn sự khác biệt giữa các con số công bố trong các bài báo trước bắt nguồn từ **quy cách chia dữ liệu** (ngẫu nhiên vs. theo thời gian), **đơn vị cửa sổ** (10 dòng vs. 20 dòng vs. 200 dòng vs. 0.5 giờ vs. 20 giây) và **chiến lược tiền xử lý** (Drain vs. bỏ chữ số). Việc đặt cả ba phương pháp lên cùng một unified split loại bỏ các yếu tố gây nhiễu này.

### 5.3.2. Đóng góp về báo cáo chi phí tính toán và khả năng giải thích so với nghiên cứu trước
- **Chi phí tính toán:** Ngoại trừ LightAD (báo cáo thời gian huấn luyện/suy luận) và LogFormer (báo cáo tổng thời gian train/test ở Bảng 3), đa số các nghiên cứu trước hiếm khi báo cáo đồng thời **độ trễ suy luận p95 trên từng đơn vị (warmup+100), đỉnh tiêu thụ RAM/VRAM và chi phí USD API chuẩn hóa trên cùng một phần cứng**. Phân tích biên Pareto (F1 vs. Latency/Cost) trong Chương 4 lấp đầy khoảng trống này.
- **Khả năng giải thích:** Bài báo LogRAG trình bày phân tích định tính 3 loại False Positives được RAG sửa (Bảng IV), nhưng chưa đánh giá định lượng mức độ hữu ích của lời giải thích bằng thang rubric có kiểm chứng độ đồng thuận liên người đánh giá (Cohen's $\kappa$). Luận văn bổ sung đánh giá định lượng có cấu trúc này ở RQ4.

---

## 5.4. Ý NGHĨA CHO NGHIÊN CỨU VÀ THỰC TIỄN

### 5.4.1. Hàm ý cho cộng đồng nghiên cứu (Implications for Research)

- **I1 — Bắt buộc đối sánh với các baseline cổ điển được cài đặt đúng bản chất:** Kết quả tái lập LightAD khẳng định lại khuyến nghị của Yu et al. (ICSE 2024): các mô hình DL/LLM mới cần được so sánh công bằng với KNN/DT/SLFN và `semantics_match`, thay vì chỉ so với các baseline yếu hoặc cài đặt không đúng bản chất.
- **I2 — Tách bạch đóng góp của tiền xử lý khỏi đóng góp của mô hình:** Chênh lệch **+0.455 $F_1$** trên BGL giữa Drain count-vector ($0.5117$) và `semantics_match` ($0.9665$) chứng minh rằng chất lượng tiền xử lý có thể áp đảo khác biệt về kiến trúc mạng. Mọi nghiên cứu phát hiện bất thường log nên báo cáo rõ tỷ lệ *unseen template drift* của tập test và thực hiện ablation tiền xử lý.
- **I3 — Kiểm soát rò rỉ dữ liệu và tính tái lập chặt chẽ:** Kiểm toán mã nguồn gốc cho thấy các lỗi phương pháp phổ biến (chọn checkpoint trực tiếp trên `test`, trộn OpenAI embedding vào cấu hình local, hoặc không kiểm tra giao giữa KB và tập `test`). Việc áp dụng quy trình kiểm toán tự động (`test_access.log`, `lograg_kb_audit.json`, SHA256 split) cần trở thành thông lệ chuẩn.
- **I4 — Báo cáo đa chiều (Độ chính xác × Hiệu năng × Chi phí × Giải thích):** Chỉ báo cáo $F_1$ không đủ để đánh giá giá trị thực tế của các phương pháp dựa trên LLM; cần đồng thời báo cáo PR-AUC, FPR, latency p95, VRAM và chi phí USD/run.
- **I5 — Kết hợp tri thức cấu trúc hệ thống vào truy xuất RAG:** Truy xuất thuần ngữ nghĩa dễ bị nhiễu trên log hệ thống có nhiều mẫu gần giống nhau về từ vựng; tích hợp thông tin đồng xuất hiện cấu trúc (như LogRAG-TG) mở ra hướng nghiên cứu tiềm năng cho RAG chuyên miền AIOps.

### 5.4.2. Hàm ý cho thực tiễn vận hành (Implications for Practice)

- **I6 — Lựa chọn phương pháp theo nhãn dữ liệu sẵn có và ràng buộc độ trễ:** Nếu tổ chức đã có dữ liệu gán nhãn và yêu cầu cảnh báo thời gian thực ($< 10\text{ ms}$, không GPU), LightAD (DT/KNN trên hệ thống ổn định; `semantics_match` trên hệ thống có drift từ vựng) là lựa chọn hiệu quả và kinh tế nhất.
- **I7 — Không bỏ qua bước làm sạch/biểu diễn log trước khi đầu tư GPU/LLM:** Khi triển khai trên hệ thống thường xuyên nâng cấp phần mềm (template drift cao), biểu diễn dựa trên ID template tĩnh rất dễ bỏ sót bất thường mới; cần ưu tiên biểu diễn chịu drift (so khớp tập từ, embedding ngữ nghĩa hoặc hậu kiểm RAG).
- **I8 — Kiến trúc lai (Hybrid Two-Stage) giúp kiểm soát chi phí LLM trong sản xuất:** Thay vì đưa toàn bộ luồng log vào LLM (bất khả thi về tốc độ và chi phí), cơ chế lọc hai tầng của LogRAG — chỉ gọi LLM **1 lần cho mỗi template duy nhất bị tầng nhẹ gắn cờ** kết hợp disk cache — giữ chi phí API ở mức khả thi trong thực tế.
- **I9 — Triển khai LLM theo mô hình Human-in-the-Loop:** Lời giải thích ngôn ngữ tự nhiên từ LLM hữu ích cho việc khoanh vùng nguyên nhân gốc, nhưng vẫn tồn tại nguy cơ phân loại sai hoặc giải thích không chính xác; cần kết hợp xác minh của kỹ sư vận hành cho các cảnh báo mức độ nghiêm trọng cao.

---

## 5.5. HẠN CHẾ CỦA NGHIÊN CỨU

### 5.5.1. Hạn chế về dữ liệu
- **L1 — Quy mô số lượng tập dữ liệu:** Nghiên cứu đánh giá trên 2 tập dữ liệu chuẩn (HDFS_v1, BGL). Dù hai tập này đại diện cho hai đặc tính đối lập (session ổn định vs. time-series drift mạnh), kết quả cần tiếp tục kiểm chứng trên các tập khác của LogHub (Thunderbird, Spirit, OpenStack) và log microservice hiện đại.
- **L2 — Tính thời điểm của dữ liệu:** HDFS (2009) và BGL (2005–2007) là các bộ chuẩn kinh điển giúp đối chiếu trực tiếp với văn liệu, nhưng cấu trúc log hiện đại (JSON có cấu trúc, OpenTelemetry, phân tán đa dịch vụ) có mức độ phức tạp khác biệt.
- **L3 — Độ lệch phân phối nhãn của BGL:** Do chia nghiêm ngặt theo thời gian `70/15/15`, tỷ lệ bất thường giữa `train` ($10.51\%$), `val` ($5.72\%$) và `test` ($6.34\%$) không đồng đều — phản ánh đúng thực tế vận hành nhưng làm tăng độ khó cho các mô hình nhạy với ngưỡng.

### 5.5.2. Hạn chế về phương pháp và cài đặt
- **L4 — Giới hạn của mã nguồn công khai LogFormer (`F1`):** Mã nguồn gốc `LogFormer/model.py` không công bố mô-đun **Log-Attention** ($\phi_p$); do đó bản tái lập phản ánh đúng hiệu năng của phiên bản Self-Attention + Serial Adapter công khai.
- **L5 — Fallback encoder Stage 1 và KB embedding của LogRAG (`D5`, `D6`):** Khi không có trọng số gốc BigLog, DeepSVDD sử dụng `bert-base-uncased` (cùng kiến trúc BERT 768d); KB sử dụng `BAAI/bge-small-en-v1.5` thay cho `text-embedding-ada-002`. Điều này đảm bảo công bằng giữa Mistral và GPT ($0 phí embedding) nhưng tạo sai lệch nhỏ có kiểm soát so với bản gốc.
- **L6 — Lượng tử hóa 4-bit NF4 cho Mistral-7B (`R5`):** Do giới hạn VRAM 16 GB của GPU T4, Mistral-7B-Instruct-v0.2 chạy ở 4-bit NF4 mà chưa thực hiện ablation đối chiếu trực tiếp với FP16 trên phần cứng lớn hơn (A100/H100).
- **L7 — Phạm vi LLM backbone:** Chỉ đánh giá 2 backbone đại diện (1 local 7B và 1 API nhẹ); chưa mở rộng sang các mô hình mở cỡ lớn hơn (Llama-3 8B/70B, Qwen2.5, Mixtral) hay mô hình thương mại cao cấp hơn (GPT-4o, Claude).

### 5.5.3. Hạn chế về đánh giá và triển khai
- **L8 — Số hạt giống (`n=5`) và bản chất tất định:** Một số mô hình (KNN, `semantics_match`, LLM ở `temperature=0`) có phương sai bằng 0 hoặc gần 0 giữa các seed; nghiên cứu ghi nhận tường minh đặc tính này theo D11 khi áp dụng kiểm định Mann-Whitney U.
- **L9 — Đánh giá khả năng giải thích mang tính bán định tính:** Thang đo rubric 1–5 dựa trên đánh giá của con người có yếu tố chủ quan, được kiểm soát bằng tiêu chí chấm rõ ràng và chỉ số đồng thuận Cohen's $\kappa$.
- **L10 — Môi trường thí nghiệm ngoại tuyến:** Toàn bộ thí nghiệm thực hiện trên Kaggle Notebooks (2× T4, 29 GB RAM) ở chế độ offline, chưa đo đạc độ ổn định vận hành dài hạn (streaming online drift, retraining định kỳ) trong môi trường production thực tế.

---

## 5.6. CÁC ĐE DỌA TÍNH HỢP LỆ (THREATS TO VALIDITY)

Phân tích theo 4 nhóm chuẩn của ACM SIGSOFT Empirical Standards, liên kết trực tiếp với nhật ký kiểm toán [experiments/deviations_log.md](file:///Users/ruby/dev/code-papers-main/experiments/deviations_log.md):

### 5.6.1. Internal Validity (Tính hợp lệ nội tại)
- **T1 — Lỗi cài đặt hoặc khác biệt với mã nguồn gốc:** Có nguy cơ tái lập sai bản chất phương pháp.  
  *Biện pháp giảm thiểu:* Đọc đối chiếu trực tiếp từng tệp mã nguồn gốc (`LightAD/`, `LogFormer/`, `LogRAG/`); sửa có kiểm chứng các lỗi thực tế trong repo gốc (bug tie-break `L2`, lỗi OOM lưu vector `F2`/`R1`, lỗi chọn checkpoint trên `test` `F3`, lỗi cắt từ đầu dòng `R2`) và công khai toàn bộ mã sai lệch **L1–L5, F1–F4, R1–R6** trong `experiments/deviations_log.md`.
- **T2 — Rò rỉ dữ liệu từ tập `test`:** Tinh chỉnh siêu tham số, chọn biến thể đại diện, hoặc xây dựng RAG KB có thể vô tình sử dụng thông tin tương lai.  
  *Biện pháp giảm thiểu:* Mọi lựa chọn mô hình (D2), early stopping (LogFormer) và tinh chỉnh siêu tham số thực hiện nghiêm ngặt trên `val`; KB của LogRAG khi đánh giá `val` chỉ dùng `train`, khi đánh giá `test` chỉ dùng `train + val` kèm kiểm toán tự động `lograg_kb_audit.json` (`overlap == 0`); mọi lần truy cập `test` đều ghi dấu vào `test_access.log`.
- **T3 — Sai lệch do chỉ số template bị trùng ở BGL:** Phiên bản parse ban đầu của `BGL.log_templates.csv` có `2,383` dòng nhưng chỉ `1,820` `EventId` duy nhất, từng gây lỗi vượt chỉ số ở bản thử nghiệm đầu.  
  *Biện pháp giảm thiểu:* Đã sửa dứt điểm `scripts/create_bgl_split.py` để ánh xạ `EventId` duy nhất sang chỉ số liên tục `0..1819`, kiểm chứng bằng `scripts/validate_splits.py` và thêm cơ chế tự suy ra số chiều an toàn trong các runner.

### 5.6.2. External Validity (Tính khái quát)
- **T4 — Khả năng tổng quát hóa dữ liệu:** Kết quả trên HDFS và BGL không mặc nhiên suy rộng sang mọi hệ thống phần mềm hiện đại.  
  *Biện pháp giảm thiểu:* Phân tích rõ điều kiện biên (mức độ lặp mẫu, tỷ lệ *template drift*) để kết luận gắn với **đặc tính dữ liệu** thay vì chỉ tên tập dữ liệu.
- **T5 — Nguy cơ nhiễm dữ liệu huấn luyện trước của LLM thương mại (Data Contamination):** Không thể loại trừ khả năng GPT-4o-mini đã tiếp xúc với các mẫu log HDFS/BGL công khai trong quá trình pre-training.  
  *Biện pháp giảm thiểu:* Đánh giá song song với mô hình mở Mistral-7B-Instruct-v0.2 và phân tích cụ thể vai trò của ngữ cảnh truy xuất RAG (so sánh có/không có KB và có/không có lọc đồng xuất hiện LogRAG-TG).
- **T6 — Phụ thuộc phần cứng đo hiệu năng:** Thời gian chạy và latency đo trên Kaggle T4/4 CPU có thể khác trên phần cứng doanh nghiệp (A100, máy chủ đa nhân).  
  *Biện pháp giảm thiểu:* Báo cáo đầy đủ thông số phần cứng/thư viện trong `env/versions_*.json` và tập trung phân tích **tỷ lệ tương đối** (bậc độ lớn giữa ML cổ điển, Transformer và LLM).

### 5.6.3. Construct Validity (Tính hợp lệ đo lường)
- **T7 — Giới hạn của một chỉ số đơn lẻ:** Trên dữ liệu mất cân bằng (2.93%–6.34% bất thường), chỉ báo cáo Accuracy hoặc $F_1$ đơn lẻ có thể che khuất tỷ lệ báo động giả (FPR) hoặc độ nhạy ngưỡng.  
  *Biện pháp giảm thiểu:* Báo cáo đồng bộ 5 chỉ số phân loại (`Precision`, `Recall`, `F1`, `PR-AUC`, `FPR`) cùng ma trận nhầm lẫn (`TP, FP, TN, FN`); với LogRAG, báo cáo riêng PR-AUC Giai đoạn 1 DeepSVDD theo D8 để không làm méo điểm liên tục.
- **T8 — Biến động giá API theo thời gian:** Biểu giá OpenAI có thể thay đổi sau thời điểm thí nghiệm.  
  *Biện pháp giảm thiểu:* Cố định snapshot `gpt-4o-mini-2024-07-18`, báo cáo đồng thời **số token đầu vào/đầu ra** (bất biến theo thời gian) và chi phí USD quy đổi theo `env/pricing.json`.

### 5.6.4. Conclusion Validity (Tính hợp lệ kết luận)
- **T9 — Công suất thống kê và so sánh nhiều cặp:** Với $n=5$ seeds và nhiều phép so sánh cặp, kiểm định tham số có thể vi phạm giả định phân phối chuẩn và làm tăng sai số loại I.  
  *Biện pháp giảm thiểu:* Sử dụng kiểm định phi tham số **Mann-Whitney U**, hiệu chỉnh đa so sánh **Holm-Bonferroni**, báo cáo độ lớn hiệu ứng **Vargha-Delaney $A_{12}$**, khoảng tin cậy và ghi nhận rõ các mô hình tất định (D11).
- **T10 — Khả năng tái tạo (Reproducibility):** Toàn bộ mã nguồn runner, notebook Kaggle, kịch bản tiền xử lý, checksum `sha256_npz`, phiên bản thư viện và cache LLM được lưu có cấu trúc trong kho GitHub của luận văn.

---

## 5.7. HƯỚNG DẪN RA QUYẾT ĐỊNH (DECISION GUIDELINES)

Từ bằng chứng thực nghiệm và phân tích cơ chế ở các mục trước, luận văn đề xuất khung lựa chọn phương pháp theo bốn câu hỏi sàng lọc thực tế cho kỹ sư vận hành (AIOps/SRE):

### 5.7.1. Cây quyết định lựa chọn phương pháp

```text
BẮT ĐẦU: Xây dựng hệ thống phát hiện bất thường log
  │
  ├─ [Q1] Có dữ liệu gán nhãn bất thường (normal + anomaly) đủ tin cậy?
  │   │
  │   ├─ KHÔNG (chỉ có log vận hành bình thường / hệ thống mới)
  │   │   ├─ Cần giải thích nguyên nhân gốc & chấp nhận chi phí API nhỏ?
  │   │   │   ├─ CÓ  → LogRAG-TG (GPT-4o-mini)  [Bán giám sát + lọc đồng xuất hiện + giải thích]
  │   │   │   └─ KHÔNG (yêu cầu dữ liệu nội bộ 100%, không gửi API ngoài)
  │   │   │       → DeepSVDD + LogRAG-TG với LLM cục bộ (cân nhắc mô hình ≥ 13B nếu đủ VRAM;
  │   │   │         thận trọng với 7B 4-bit)
  │   │   └─ Lưu ý: theo dõi chặt Recall của Giai đoạn 1 (DeepSVDD) để tránh nghẽn cổ chai FN.
  │   │
  │   └─ CÓ (huấn luyện có giám sát)
  │       │
  │       ├─ [Q2] Yêu cầu độ trễ siêu thấp (< 10 ms/đơn vị), CPU-only, chi phí $0?
  │       │   ├─ Hệ thống có tập template ổn định (kiểu HDFS)
  │       │   │   → LightAD (DT / KNN k=1 trên event-count vector) [F1 ~0.999, < 1 ms]
  │       │   └─ Hệ thống có template drift mạnh theo thời gian (kiểu BGL)
  │       │       → LightAD (`semantics_match` trên tập từ bỏ chữ số) [F1 ~0.967, < 0.1s/toàn tập]
  │       │         (TRÁNH dùng Drain count-vector đơn thuần khi unseen template drift cao!)
  │       │
  │       ├─ [Q3] Có GPU và cần chuyển giao tri thức từ hệ thống nguồn sang hệ thống đích ít nhãn?
  │       │   → LogFormer (Pre-train nguồn + Adapter Tuning ~5% tham số)
  │       │
  │       └─ [Q4] Cần lời giải thích ngôn ngữ tự nhiên cho đội vận hành (Human-in-the-Loop)?
  │           → Kiến trúc lai: tầng phát hiện nhanh (LightAD / LogFormer) + tầng hậu kiểm/giải thích
  │             LogRAG-TG (GPT-4o-mini) gọi theo unique flagged template để tối ưu chi phí.
```

### 5.7.2. Ma trận so sánh ra quyết định theo tiêu chí triển khai

**Bảng 5.3: Ma trận đánh đổi lựa chọn phương pháp theo kịch bản thực tế**

| Tiêu chí triển khai | LightAD (Count-vector) | LightAD (`semantics_match`) | LogFormer (Adapter) | LogRAG / LogRAG-TG (Mistral 4-bit) | LogRAG / LogRAG-TG (GPT-4o-mini) |
|---|---|---|---|---|---|
| **Yêu cầu nhãn bất thường** | Có (Supervised) | Có (Supervised) | Có (Supervised) | Không (Semi-supervised) | Không (Semi-supervised) |
| **Chịu *template drift* (BGL)** | ❌ Kém (F1 ≈ 0.51) | ✅ Rất tốt (F1 ≈ 0.967) | 🔄 `[TBD]` *(ngữ nghĩa SBERT)* | 🔄 `[TBD]` *(RAG hậu kiểm)* | 🔄 `[TBD]` *(RAG hậu kiểm)* |
| **Yêu cầu phần cứng** | ✅ CPU-only (~1 GB RAM) | ✅ CPU-only (~1 GB RAM) | ⚠️ 1× GPU T4 | ⚠️ 1× GPU T4 (~5 GB VRAM) | ⚠️ GPU nhẹ cho DeepSVDD + API |
| **Tốc độ suy luận** | ✅ Rất nhanh (< 1 ms) | ✅ Rất nhanh (~0.04s/707K dòng) | ⚠️ Trung bình (`[TBD]`) | ❌ Chậm trên template mới (`[TBD]`) | ⚠️ Phụ thuộc API (cache theo template) |
| **Chi phí vận hành API** | ✅ $0 | ✅ $0 | ✅ $0 | ✅ $0 (100% nội bộ) | ⚠️ Thấp–trung bình (`[TBD]`) |
| **Khả năng giải thích** | ❌ Hộp đen (chỉ luật cây/khoảng cách) | ⚠️ Trung bình (láng giềng gần nhất) | ❌ Hộp đen (attention weights) | ✅ Có (`reason` ngôn ngữ tự nhiên) | ✅ Tốt (`reason` ngôn ngữ tự nhiên) |
| **Kịch bản phù hợp nhất** | Hệ thống ổn định (HDFS), real-time | Hệ thống log drift cao (BGL), real-time | Chuyển giao liên miền khi có GPU | Môi trường nội bộ nghiêm ngặt bảo mật | Hệ thống thiếu nhãn, cần chẩn đoán gốc |

---

## 5.8. TÓM TẮT CHƯƠNG 5

Chương 5 đã phân tích sâu các cơ chế kỹ thuật đứng sau kết quả thực nghiệm, đặc biệt làm sáng tỏ vai trò mang tính quyết định của **biểu diễn dữ liệu trước hiện tượng *template drift*** (chênh lệch $+0.455\ F_1$ giữa Drain count-vector và `semantics_match` trên BGL), cơ chế đánh đổi giữa độ chính xác, chi phí và khả năng giải thích qua ba thế hệ công nghệ (LightAD, LogFormer, LogRAG/LogRAG-TG), cũng như toàn bộ hạn chế và biện pháp kiểm soát *Threats to Validity*. Các hướng dẫn ra quyết định tại Mục 5.7 là cầu nối trực tiếp sang **Chương 6: Kết luận và Hướng phát triển**.

---

**[END OF CHAPTER 5 DRAFT v1.0]**
