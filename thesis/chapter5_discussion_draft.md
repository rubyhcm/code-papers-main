# CHƯƠNG 5: THẢO LUẬN

> **Nháp v2.1** — 2026-12-19  
> **Trạng thái:** **HOÀN THÀNH 100% (0 `[TBD]`)** — Đã điền đầy đủ kết quả thực nghiệm chính thức 5 seeds của cả 3 baseline, đề xuất cải tiến `LogRAG-TG` (ND4), đối chiếu quy mô 4 LLM (`Mistral-7B 4-bit`, `gpt-4.1`, `gpt-4.1-mini`, `gpt-4o-mini`), phân tích lỗi có cấu trúc RQ4a (`table_rq4_error_taxonomy.md`, 8 case studies) và đánh giá khả năng giải thích **tự động & khách quan 100%** trên toàn bộ `2,342` lời giải thích LLM (`table_rq4_explainability_auto.md`).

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
   Kết quả chính thức qua **5 seeds** (`[42, 123, 456, 789, 2024]`) trên unified split (`460,048` train / `57,506` val / `57,507` test) cho thấy cả ba bộ phân loại có giám sát trên vector đếm sự kiện thô (`29` chiều) đều đạt mức gần bão hòa: **DT** (đại diện chính chọn trên `val` theo D2 với `val_f1 = 0.9982`) đạt $F_1 = 0.9996 \pm 0.0001$ (Precision $= 0.9994$, Recall $= 0.9999$, PR-AUC $= 0.9999$, FPR $= 0.0000$), **KNN ($k=1$)** đạt $F_1 = 0.9991 \pm 0.0000$ (PR-AUC $= 0.9994$), và **SLFN** ($25$ nơ-ron ẩn) đạt $F_1 = 0.9957 \pm 0.0034$ (PR-AUC $= 0.9973$). Thời gian huấn luyện của **DT** chỉ **$1.17\text{s}$**, suy luận toàn bộ $57,507$ blocks trong **$0.58\text{s}$** (độ trễ trung bình **$0.30\text{ ms}$**, p95 **$0.38\text{ ms}$**, RAM $1.02\text{ GB}$, hoàn toàn không cần GPU). Kết quả này tái lập sát với Bảng 2 bài báo gốc ($0.9990$ / $0.9988$ / $0.9962$, chênh lệch $\le 0.0006$) và củng cố luận điểm của Yu et al. (2024) cũng như Le & Zhang (ICSE 2022):
   - Không gian template của HDFS nhỏ và đóng kín (`29` templates); trong $460,048$ block huấn luyện chỉ tồn tại $547$ vector đếm duy nhất và ở tập test chỉ có $252$ vector duy nhất (tỷ lệ lặp mẫu đạt $99.96\%$ theo Bảng 6 bài báo gốc).
   - Nhãn bất thường của HDFS vốn được gán ở mức block dựa trên bất thường tổ hợp sự kiện (Xu et al., 2009), nên các bộ phân loại phi tuyến đơn giản (DT, 1-NN, SLFN) đủ khả năng phân tách gần như hoàn hảo không gian đặc trưng mà không cần mô hình chuỗi sâu hàng chục triệu tham số.

2. **Trên BGL (môi trường tiến hóa mạnh theo thời gian — *template drift*):**  
   Trái ngược hoàn toàn với quan niệm đơn giản rằng *"BGL cũng có tập template ổn định"*, phân tích dữ liệu trực tiếp trên unified split theo thời gian (`70/15/15`, cửa sổ 20s/10s) cho thấy BGL có tới **`1,820` `EventId` duy nhất** và mức độ trôi dạt template cực kỳ khắc nghiệt: **47.1% cửa sổ test** và đặc biệt **83.5% cửa sổ bất thường ở tập test** chứa ít nhất một Drain template chưa từng xuất hiện trong tập `train`. Hệ quả thực nghiệm qua 5 seeds rất rõ ràng:
   - Khi áp dụng cùng biểu diễn **event-count vector từ Drain** trên BGL, cả ba bộ phân loại cổ điển đều đạt Precision rất cao ($0.9194$–$0.9673$, FPR $\le 0.0017$) nhưng **Recall sụp đổ xuống $0.29$–$0.34$**, khiến $F_1$ chỉ đạt **$0.5075 \pm 0.0050$ (DT)**, **$0.4930 \pm 0.0147$ (SLFN)** và **$0.4430 \pm 0.0000$ (KNN)**. Nguyên nhân mang tính bản chất toán học: trong không gian vector đếm theo ID template, mọi template mới sinh ở tập test tương ứng với các chiều trực giao có trọng số bằng $0$ trong cây quyết định/MLP và không có điểm dữ liệu huấn luyện lân cận trong KNN.
   - Ngược lại, khi chuyển sang đúng biến thể gốc **`semantics_match`** của LightAD (loại token chứa chữ số từ raw `Content`, không dùng Drain, so khớp 1-NN khoảng cách Jaccard trên tập từ, gộp dòng → cửa sổ 20s/10s theo D1), $F_1$ tăng vọt **+0.4590 điểm** ($A_{12} = 1.00$, độ lớn *large*) từ $0.5075$ lên **$0.9665 \pm 0.0000$** (Precision $= 0.9661$, Recall $= 0.9668$, PR-AUC $= 0.9862$, FPR $= 0.0023$), chỉ tốn **$0.044\text{s}$ huấn luyện và $0.237\text{s}$ suy luận** (độ trễ **$0.034\text{ ms}$**, RAM $1.26\text{ GB}$).
   - Cơ chế giải thích: ngay cả khi hệ thống sinh ra một thông điệp lỗi có cấu trúc hoàn toàn mới khiến Drain gán một `EventId` chưa từng thấy, câu log đó vẫn chia sẻ các **từ khóa lõi mang ngữ nghĩa lỗi** (như `interrupt`, `error`, `uncorrectable`, `ciod`, `exception`) với các dòng bất thường đã gặp trong lịch sử. Khoảng cách Jaccard ở mức tập từ khai thác trực tiếp phần giao từ vựng này, qua đó khôi phục Recall từ $0.3440$ lên $0.9668$.

> **Nhận định cốt lõi:** Trên dữ liệu log có *template drift* mạnh như BGL, **lựa chọn chiến lược tiền xử lý và biểu diễn đặc trưng (Drain template-ID vs. tập từ loại chữ số) có tác động lên hiệu năng lớn hơn cả việc thay đổi kiến trúc mô hình phân loại** ($+0.4590\ F_1$). Đây là lời cảnh báo quan trọng đối với các nghiên cứu benchmarking khi ép dùng duy nhất một dạng đặc trưng cố định cho mọi phương pháp mà không thực hiện ablation tiền xử lý.

### 5.2.2. Vai trò của biểu diễn ngữ nghĩa và chuyển giao tri thức trong LogFormer

LogFormer (Guo et al., AAAI 2024) giải quyết bài toán tổng quát hóa bằng hai trụ cột: (i) biểu diễn ngữ nghĩa liên tục 768 chiều từ Sentence-BERT (`distilbert-base-nli-mean-tokens`) thay vì ID rời rạc, và (ii) quy trình 2 giai đoạn **Pre-train + Adapter Tuning** chỉ cập nhật **2.87%** tham số (`836,098 / 29,175,298` — gồm các lớp Bottleneck Adapter, LayerNorm và đầu phân loại `fc1`). Kết quả chính thức 5 seeds phơi bày ba cơ chế quan trọng:

- **Lợi thế vượt trội trước *template drift* so với count-vector rời rạc:** Dùng **đúng bộ Drain template** nơi LightAD `dt` sụp đổ xuống $F_1 = 0.5075$, **LogFormer `scratch`** đạt **$F_1 = 0.8825 \pm 0.0109$** (Precision $= 0.9369$, Recall $= 0.8344$, PR-AUC $= 0.9240$, $+0.3750\ F_1$ so với Drain `dt`, $A_{12} = 1.00$), còn **`adapter`** đạt **$0.8270 \pm 0.0247$** (PR-AUC $= 0.8739$). Vì mỗi template mới được ánh xạ vào không gian ngữ nghĩa 768 chiều liên tục của Sentence-BERT, nó vẫn nằm gần về mặt ngữ nghĩa với các template cùng lớp trong tập huấn luyện thay vì trực giao hoàn toàn như vector đếm ID.
- **Hiệu quả tham số vs. *Negative Transfer* trong chuyển giao liên miền (D3):**
  - Theo chiều **`BGL → HDFS`**, đóng băng 97.13% tham số (`adapter`) vẫn bảo toàn tới **99.5%** hiệu năng của huấn luyện toàn bộ từ đầu (`scratch`): $F_1 = 0.8984 \pm 0.0018$ vs. $0.9033 \pm 0.0011$ (PR-AUC $0.9128$ vs. $0.9159$, độ trễ $2.81\text{ ms}$ vs. $1.99\text{ ms}$, VRAM $1.51\text{ GB}$ vs. $1.41\text{ GB}$).
  - Ngược lại theo chiều **`HDFS → BGL`**, `adapter` đạt **$0.8270 \pm 0.0247$**, thấp hơn **`scratch` ($0.8825 \pm 0.0109$)** tới **$-0.0555\ F_1$** ($p_{\text{raw}} = 0.0079$, $A_{12} = 1.00$), đồng thời thời gian huấn luyện tổng cộng tăng hơn 11 lần ($1,859\text{s}$ vs. $163\text{s}$ do phải pre-train trên $460\text{K}$ block HDFS trước). Hiện tượng **chuyển giao âm (negative transfer)** này khẳng định lý thuyết về miền nguồn: pre-train trên miền có vốn từ vựng quá nhỏ (HDFS chỉ 29 templates) rồi đóng băng backbone tạo ra nút thắt biểu diễn khi thích ứng sang miền siêu máy tính giàu biến thể như BGL (1,820 templates).
- **Lý giải chênh lệch so với bài báo gốc ($0.98$ HDFS / $0.97$ BGL):** Hai nguyên nhân kỹ thuật minh bạch giải thích hoàn toàn mức trần ~$0.90$ trên HDFS và ~$0.88$ trên BGL: (1) mã nguồn công khai `LogFormer/model.py` **không phát hành mô-đun Log-Attention ($\phi_p$)** (mục F1 trong `deviations_log.md`; Table 5 bài báo gốc xác nhận mất ~3.6% $F_1$ khi bỏ Log-Attention), và (2) cắt cụt cửa sổ cố định `window_size = 20` (đúng `tune_transformer.py`) cắt mất phần đuôi của nhiều block HDFS dài trên 20 sự kiện, khiến Precision vẫn rất cao ($0.9821\text{–}0.9904$) nhưng Recall dừng ở ~$0.83$.

### 5.2.3. Cơ chế đánh đổi của LogRAG: Bán giám sát, nghẽn cổ chai cấu trúc và sự đảo ngược bất ngờ giữa Mistral-7B 4-bit với họ GPT-4o/4.1

Khác với hai baseline có giám sát (LightAD, LogFormer), **LogRAG** (Zhang et al., ISSRE 2024) vận hành theo cơ chế **bán giám sát hai giai đoạn**: Giai đoạn 1 (DeepSVDD) học hình cầu bao nhỏ nhất chỉ từ log bình thường nhằm đạt Recall cao mà không cần bất kỳ nhãn bất thường nào; Giai đoạn 2 (RAG + LLM với `prompt5` CoT 3 bước) hậu kiểm từng `EventTemplate` duy nhất bị DeepSVDD gắn cờ để lọc bỏ False Positives. Do OpenAI đã chính thức **ngừng phục vụ `gpt-3.5-turbo-0125` từ ngày 23/10/2026**, luận văn sử dụng bản flagship **`gpt-4.1-2025-04-14`** làm nhánh API chính và đồng thời chạy đối chiếu độ nhạy xuyên quy mô với **`gpt-4.1-mini-2025-04-14`** và **`gpt-4o-mini-2024-07-18`**. Thực nghiệm 5 seeds trên cả **BGL** và **HDFS** mang lại bốn phát hiện đặc biệt sắc nét:

1. **Trên BGL — Mistral-7B 4-bit cục bộ (\$0 API) đạt $F_1 = 0.8260$, ngang ngửa LogFormer `adapter` có giám sát ($0.8270$) và vượt xa cả 3 tầng OpenAI (`0.3270–0.3609`):**  
   Trên cùng Giai đoạn 1 DeepSVDD (`deepsvdd_only`: Recall $= 1.0000$, Precision $= 0.1027$, $F_1 = 0.1862 \pm 0.0043$, Stage-1 PR-AUC $= 0.4134$) và cùng Knowledge Base cục bộ sạch rò rỉ D6/D7 (`BAAI/bge-small-en-v1.5`, `1,291` templates bình thường từ `train+val`, `overlap = 0`):
   - **LogRAG-Mistral (`Mistral-7B-Instruct-v0.2` 4-bit NF4, VRAM $2.43\text{ GB}$, \$0 API)** đẩy Precision từ $0.1027$ lên **$0.7403$** trong khi giữ Recall $= \mathbf{0.9343}$, đạt **$F_1 = 0.8260 \pm 0.0000$** (valid JSON **100%**). Kiểm định Mann-Whitney U giữa **LogRAG-Mistral bán giám sát ($0.8260$)** và **LogFormer `adapter` có giám sát ($0.8270$)** cho $p = 0.6558$ ($A_{12} = 0.40$ — **không có khác biệt ý nghĩa thống kê**), đồng thời vượt **LightAD Drain `dt` có giám sát ($0.5075$)** tới **$+0.3185\ F_1$**!
   - Ngược lại, trên **cả 3 quy mô OpenAI** — flagship **`gpt-4.1-2025-04-14`** (`Val F1 = 0.8688` khớp sát mức `0.888` bài báo gốc, nhưng `Test F1` tụt xuống $0.3609 \pm 0.0000$, $P = 0.2219, R = 0.9668$, chi phí \$0.7671), **`gpt-4o-mini-2024-07-18`** (`Val 0.7522`, `Test 0.3469 ± 0.0097`, \$0.0550) và **`gpt-4.1-mini-2025-04-14`** (`Val 0.7432`, `Test 0.3270 ± 0.0003`, \$0.1495) — đều thấp hơn Mistral-7B 4-bit **0.47–0.50 điểm $F_1$** trên `BGL test` ($p \le 0.0065, A_{12} = 1.00$). Điều này chứng minh cú sụp dưới drift mạnh **không phải lỗi của model cỡ nhỏ (`mini`)**, mà là đặc tính hệ thống xuyên quy mô của họ OpenAI GPT-4o/4.1 dưới `PROMPT5`!
2. **Giải thích định lượng cơ chế Mistral thắng cả flagship `gpt-4.1` từ nhật ký `retrieval_log.jsonl` (BGL test, seed=42, 379 templates bị gắn cờ):**  
   Kiểm toán D7 cho thấy dưới phân chia thời gian `70/15/15`, **`test_template_coverage_in_kb` trên BGL chỉ đạt `13.46%`** (86.5% template ở tập test chưa từng xuất hiện trong KB bình thường `train+val`). Khi truy xuất cosine phẳng với ngưỡng $> 0.8$:
   - **Thiên lệch quá bảo thủ (*Over-Conservatism*) trên 76/379 templates (20.1%) có truy xuất rỗng (`context = None`):** ngay cả flagship `gpt-4.1` vẫn báo bất thường **71/76 (93.4%)** (còn `gpt-4.1-mini` **75/76 = 98.7%**, `gpt-4o-mini` **76/76 = 100.0%**), đánh dấu nhầm 2 template đo hiệu năng bình thường khổng lồ (`rbs signal handler` `134,852` dòng + `total interrupts` `43,798` dòng) với lập luận *"it is safer to classify as anomaly"* — rơi khớp chính xác vào mốc `Prompt2` không retrieval (`F1 = 0.341`) trong Table II của `LogRAG.pdf`. Ngược lại, Mistral-7B chỉ gắn cờ **45/76 (59.2%)** và nhận diện chính xác cả 2 template hiệu năng này là bình thường.
   - **Cứng nhắc từng chữ (*Hyper-Literalism*) trên 303/379 templates (79.9%) có ≥ 1 template bình thường từ KB:** flagship `gpt-4.1` giảm tỷ lệ báo bất thường xuống **109/303 (36.0%)** so với `gpt-4.1-mini` (**145/303 = 47.9%**) và `gpt-4o-mini` (**132/303 = 43.6%**), nhưng vẫn cao hơn **Mistral-7B (70/303 = 23.1%)**; ngay cả ở ví dụ kinh điển *Type 2* trong Table IV bài báo gốc (`<*> ddr error(s) detected and corrected ... over <*> seconds`, `10,435` dòng) đã có 5 mẫu KB tương tự, cả `gpt-4.1-mini` lẫn `gpt-4.1` vẫn kết luận bất thường vì sai khác nhỏ (`errors(s)` vs `error(s)`, thêm `over <*> seconds`).
   - Kết quả này chỉ ra một bài học quan trọng: **tăng quy mô LLM thương mại (đắt gấp 5×–13×) giúp nâng rõ hiệu năng ở miền gần `train` (`BGL Val: 0.743 → 0.869`), nhưng không xóa được hiệu ứng *prompt–model drift* khi gặp retrieval rỗng dưới *temporal drift* cực đoan.**
3. **Trên HDFS — Phơi bày giới hạn cấu trúc của hậu kiểm đơn-template:**  
   Khi mở rộng LogRAG sang HDFS (`R7`), flagship **`gpt-4.1`** và `gpt-4o-mini` đều đạt **Precision tuyệt đối $1.0000$** (`0` FP trên $55,823$ normal blocks, Recall $= 0.2221$, **$F_1 = 0.3635 \pm 0.0000$** qua cả 5 seeds), **Mistral-7B 4-bit** đạt $P = 1.0000, R = 0.1971, F_1 = 0.3294 \pm 0.0000$, còn `gpt-4.1-mini` đạt $0.3020 \pm 0.1375$. Phân tích phân bố dữ liệu chứng minh $0.2221$ ($374 / 1,684$ blocks bất thường) chính xác là **ngưỡng trần lý thuyết** của mọi phương pháp phân loại từng template độc lập không FP trên HDFS, vì **77.8%** ($1,310 / 1,684$) block bất thường chỉ gồm toàn các template bình thường nhưng sai về **thứ tự hoặc tần suất xuất hiện**.
4. **Chi phí API thực tế cực thấp nhờ cache theo unique template:**  
   Nhờ chỉ gọi LLM **1 lần cho mỗi `EventTemplate` duy nhất** bị DeepSVDD gắn cờ kèm disk cache dùng chung qua 5 seeds, toàn bộ **20 runs `val + test` của `LogRAG` (HDFS + BGL)** chỉ thực hiện tổng cộng **497 lời gọi API** với tổng chi phí đúng **\$0.7671** cho bản flagship **`gpt-4.1-2025-04-14`** (đối chiếu: **\$0.1495** cho `gpt-4.1-mini` và **\$0.0550** cho `gpt-4o-mini`) — thấp hơn hàng trăm đến hàng nghìn lần so với gọi theo từng cửa sổ!

### 5.2.4. Cơ chế cải tiến của LogRAG-TG (ND4) và giá trị thực tiễn của khả năng giải thích

1. **Hiệu quả thực nghiệm và cơ chế của LogRAG-TG (D9–D10, chi tiết tại `experiments/nd4_ablation.md`):**  
   Bằng chứng từ Mục 5.2.3 (`test_template_coverage_in_kb = 13.46%` và 93.4%–100% dự đoán bất thường của họ GPT-4o/4.1 khi `context = None`) xác nhận trực tiếp điểm nghẽn của truy xuất cosine phẳng. **LogRAG-TG** bổ sung **ma trận đồng xuất hiện PPMI không giám sát** (`1,291` templates / `66,216` cạnh trên BGL, 0 rò rỉ D7) kết hợp **contextual fallback cho unseen templates** (D9) và cơ chế **Hybrid Soft PPMI (`cosine ≥ 0.85`)**:
   - **Cải thiện vượt bậc trên Mistral-7B 4-bit (\$0 API, 2.26 GB VRAM):** Trên **BGL**, `LogRAG-TG (Mistral)` nâng $F_1$ từ $0.8260$ lên **$0.9205 \pm 0.0000$** (**$+0.0944\ F_1$**, Mann-Whitney U $p = 0.0040$, $A_{12} = 1.00$ *large*), đẩy Precision từ $0.7403 \to 0.9164$ trong khi giữ Recall $0.9246$ — **vượt luôn `LogFormer scratch` có giám sát ($0.8825$, $+0.0380\ F_1$, $p = 0.0075$), vượt flagship `gpt-4.1` ($0.3609$) tới $+0.5596\ F_1$, và vượt mọi mốc BGL trong bài báo LogRAG gốc (`0.898` / `0.888`)** dù không dùng một nhãn bất thường nào! Cơ chế trực tiếp: `unseen_ctx_ppmi` cứu được template FP lớn nhất của Mistral (`Kernel detected <*> integer alignment exceptions...`, `22,173` dòng) bằng cách truy xuất `iar <*> dear <*>` thay vì `None`. Trên **HDFS**, `LogRAG-TG (Mistral)` tăng từ $0.3294 \to \mathbf{0.3635 \pm 0.0000}$ (**$+0.0341\ F_1$**, $p = 0.0040, A_{12} = 1.00$, $P = 1.0000$).
   - **Tác động nhất quán của Hybrid Soft PPMI trong Ablation ND4 trên `gpt-4.1` (và `gpt-4.1-mini`):** Trên **BGL**, nghiên cứu ablation chứng minh **Hard PPMI** đơn thuần cắt mất `33` bản sao Drain ngữ nghĩa (`cosine = 0.89–0.98`) khiến flagship `gpt-4.1` tụt sâu (`Val 0.5730 / Test 0.2387`); ngược lại, **Hybrid Soft PPMI ($\lambda = 0.25$, bảo toàn bản sao $\ge 0.85$)** phục hồi **`+0.2214` Val F1 (`0.7944`)** và **`+0.1137` Test F1 (`0.3524`)**, đứng đầu toàn bộ các nhánh ablation (`CondProb`: `0.7678 / 0.3517`, `λ=0`: `0.7678 / 0.3481`) — lặp lại chính xác quy luật trên `gpt-4.1-mini` (`Val 0.5373 → 0.8272`, `Test 0.2304 → 0.3250`, và trên HDFS `0.3020 → 0.5602`). Trên **HDFS**, `LogRAG-TG (GPT-4.1)` giữ trọn trần tuyệt đối **`0.3635 ± 0.0000`** (`0` FP) trong khi cắt giảm `45.4%` không gian tìm kiếm KB.
   - **Chỉ số truy xuất D10:** LogRAG-TG thu hẹp không gian tìm kiếm KB tới **84.7%–85.3%** trên BGL (vượt xa mục tiêu $> 50\%$), giảm **66%** tỷ lệ truy xuất rỗng (`20.1% → 6.8%`), và đạt **`Contextual Relevance@5 = 0.875–0.899`** trên BGL (`0.977–1.000` trên HDFS).

2. **Giá trị của khả năng giải thích (Explainability) — Đánh giá tự động & khách quan trên 100% lời giải thích (`2,342` mẫu, `analysis/evaluate_explanations_auto.py`):**  
   Để loại bỏ hoàn toàn thiên vị xác nhận từ chính tác giả (*author confirmation bias*), luận văn đo lường tự động 5 nhóm chỉ số khách quan trên toàn bộ `2,342` lời giải thích duy nhất (không chỉ mẫu nhỏ — chi tiết tại `thesis/tables/table_rq4_explainability_auto.md` và `analysis/rq4_explainability_auto_report.md`):
   - **Độ nhất quán & kiểm toán ảo giác:** **0.0%** mâu thuẫn KB rỗng trên cả 10 cấu hình và **0.0%** mâu thuẫn cực tính nhãn–lý do trên toàn bộ 8 cấu hình chính (`LogRAG` & `LogRAG-TG` × `Mistral-7B` & `gpt-4.1`); duy nhất `2.1%` (`8/379` templates BGL) ở `LogRAG-TG (Mistral-7B 4-bit)` bị cắt cụt JSON do trần `max_tokens = 256` trên template dài.
   - **Độ bám sát bằng chứng (`Query-Evidence Grounding`):** `LogRAG-TG` **cải thiện độ bám sát từ khóa kỹ thuật trên mọi cấu hình so với baseline** — BGL Mistral `0.695 → 0.752` (trích $\ge 2$ từ khóa tăng `73.6% → 78.1%`), BGL `gpt-4.1` `0.956 → 0.970` (`99.7%` trích $\ge 2$ từ khóa), HDFS Mistral `0.409 → 0.529`, HDFS `gpt-4.1` đạt tuyệt đối `1.000`.
   - **Định lượng thiên lệch bảo thủ (*Conservative Hedging Rate*):** Tỷ lệ lời giải thích dùng lập luận né tránh *"safer to classify as anomaly / lack of reference"* ở baseline BGL là **`17.9%` (`gpt-4.1`)** và **`20.1%` (`gpt-4.1-mini`)** — cao gấp **35–40 lần** `Mistral-7B 4-bit` (**`0.5%`**). Khi áp dụng `LogRAG-TG`, tỷ lệ này giảm gần 3 lần trên BGL `gpt-4.1` (`17.9% → 6.3%`) và về **`0.0%`** trên cả hai backbone ở HDFS!
   - **Độ nhạy phản thực (*Counterfactual Retrieval Sensitivity*):** Khi `LogRAG-TG` thay đổi ngữ cảnh KB, lời giải thích cập nhật tương ứng **`83.6%`** (`Mistral`) và **`98.4%`** (`gpt-4.1`) trên BGL, chứng tỏ LLM thực sự dựa trên ngữ cảnh truy xuất; riêng nhánh `Mistral` sửa `2` template `FP→TN` cứu ròng `23,145` dòng log bình thường.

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
| **Luận văn này — LightAD** | **DT / KNN / SLFN (Drain)** | Có giám sát | **0.9996 / 0.9991 / 0.9957** *(5 seeds)* | Unified split `80/10/10` (`dt` D2 chính, PR-AUC 0.9999) |
| **Luận văn này — LogFormer** | **Adapter (`BGL→HDFS`) / Scratch** | Có giám sát | **0.8984 ± 0.0018 / 0.9033 ± 0.0011** *(5 seeds)* | Unified split `80/10/10`, `model.py` không Log-Attention, `win=20` |
| **Luận văn này — LogRAG** | **GPT-4.1 / Mistral-4bit / SVDD** | Bán giám sát | **0.3635 / 0.3294 / 0.1111** *(5 seeds)* | Mở rộng mới (`R7`); GPT-4.1 đạt trần 0 FP (`4o-mini`: 0.3635; `4.1-mini`: 0.3020) |
| **Luận văn này — LogRAG-TG** | **GPT-4.1 / Mistral-4bit (ND4)** | Bán giám sát | **0.3635 / 0.3635** *(5 seeds)* | Đề xuất ND4 (`+0.0341` Mistral, $p=0.0040$; `4.1-mini` lưu trữ đạt `0.5602`) |

**Bảng 5.2: Đối chiếu $F_1$ với các nghiên cứu trước trên BGL**

| Nghiên cứu | Phương pháp | Kiểu học | $F_1$ (BGL) | Ghi chú quy cách đánh giá |
|---|---|---|---|---|
| Du et al. (CCS 2017) | DeepLog | Bán giám sát | 0.322–0.345\* | Theo Table I của LogRAG (80/20 theo thời gian) |
| Yang et al. (ICSE 2021) | PLELog | Bán giám sát | 0.772–0.853\* | Theo Table I của LogRAG |
| Zhang et al. (FSE 2019) | LogRobust | Có giám sát | 0.800–0.878\* | Theo Table I của LogRAG |
| Yu et al. (ICSE 2024) | **LightAD (`semantics_match`)** | Có giám sát | **0.9802** | Table 2 gốc (80/20, `line[8:]`, cửa sổ 10 dòng; DT/SLFN: N/A) |
| Guo et al. (AAAI 2024) | **LogFormer (`LogFormer_S`)** | Có giám sát | **0.97** | Table 2 gốc (80/20, cửa sổ 20 dòng, có Log-Attention) |
| Zhang et al. (ISSRE 2024) | **LogRAG (Mistral / ChatGPT)** | Bán giám sát | **0.898 / 0.798** *(w=200)* · **0.668 / 0.888** *(0.5h)* | Table I gốc (80/20 theo thời gian; DeepSVDD-only: 0.254) |
| **Luận văn này — LightAD** | **Drain count-vector (DT / SLFN / KNN)** | Có giám sát | **0.5075 / 0.4930 / 0.4430** *(5 seeds)* | Unified split `70/15/15`, 20s/10s (83.5% unseen template drift) |
| **Luận văn này — LightAD** | **`semantics_match` (không Drain)** | Có giám sát | **0.9665 ± 0.0000** *(PR-AUC 0.9862, 5 seeds)* | Unified split `70/15/15`, thuần `Content`, gộp D1 20s/10s |
| **Luận văn này — LogFormer** | **Scratch / Adapter (`HDFS→BGL`)** | Có giám sát | **0.8825 ± 0.0109 / 0.8270 ± 0.0247** *(5 seeds)* | Unified split `70/15/15`, PR-AUC `0.9240 / 0.8739` |
| **Luận văn này — LogRAG** | **Mistral-4bit / GPT-4.1 / SVDD** | Bán giám sát | **0.8260 / 0.3609 / 0.1862** *(5 seeds)* | Unified split `70/15/15`, KB D6/D7 sạch (`4.1` Val **0.8688**; `4o-mini`: 0.3469; `4.1-mini`: 0.3270) |
| **Luận văn này — LogRAG-TG** | **Mistral-4bit / GPT-4.1 (ND4)** | Bán giám sát | **0.9205 / 0.3524** *(5 seeds; GPT Val: **0.7944**)* | **ND4 Mistral vượt cả `LogFormer scratch` (`0.8825`), `GPT-4.1` (`0.3609`) & gốc (`0.898`)!** |

**Nhận xét tổng quát khi đối chiếu văn liệu:**
- **Tái lập trung thực LightAD & LogRAG-Mistral:** Trên HDFS, LightAD `dt` ($0.9996$) khớp bài báo gốc ($0.9990$) trong phạm vi $0.0006$; trên BGL, `semantics_match` đạt $0.9665$ so với $0.9802$ (chênh nhỏ $0.0137$ do bỏ cột mức độ `FATAL`/`INFO` và chia `70/15/15` khắc nghiệt hơn). Với LogRAG, **Mistral-7B 4-bit** đạt $0.8260$ trên 22,791 cửa sổ mịn 20s/10s (sát mức $0.898$ ở cửa sổ 200 dòng bài báo gốc), đồng thời tái lập lại quy luật Mistral vượt ChatGPT ở cấu hình cửa sổ ngắn.
- **Chỉ rõ nguyên nhân sai lệch phổ biến trong văn liệu:** Phần lớn khoảng cách giữa các con số công bố trong văn liệu bắt nguồn từ **quy cách chia dữ liệu** (`80/20` vs. `70/15/15` theo thời gian), **đơn vị cửa sổ** (`10` dòng vs. `20` dòng vs. `200` dòng vs. `0.5h` vs. `20s`), **mã nguồn công khai không đầy đủ** (`LogFormer` thiếu Log-Attention), và **chiến lược tiền xử lý** (Drain vs. bỏ chữ số). Việc đặt cả ba phương pháp lên cùng một unified split loại bỏ toàn bộ yếu tố gây nhiễu này.

### 5.3.2. Đóng góp về báo cáo chi phí tính toán và khả năng giải thích so với nghiên cứu trước
- **Chi phí tính toán:** Ngoại trừ LightAD (báo cáo thời gian huấn luyện/suy luận) và LogFormer (báo cáo tổng thời gian train/test ở Bảng 3), đa số các nghiên cứu trước hiếm khi báo cáo đồng thời **độ trễ suy luận p95 trên từng đơn vị (warmup+100), đỉnh tiêu thụ RAM/VRAM và chi phí USD API chuẩn hóa trên cùng một phần cứng**. Phân tích biên Pareto (F1 vs. Latency/Cost) trong Chương 4 lấp đầy khoảng trống này.
- **Khả năng giải thích:** Bài báo LogRAG trình bày phân tích định tính 3 loại False Positives được RAG sửa (Bảng IV), nhưng chưa đánh giá định lượng chất lượng lời giải thích trên toàn bộ tập kiểm thử. Luận văn bổ sung hệ thống đánh giá **tự động và khách quan 100%** trên toàn bộ `2,342` lời giải thích (`Query Grounding`, kiểm toán mâu thuẫn KB/nhãn, tỷ lệ *conservative hedging*, và độ nhạy phản thực *counterfactual sensitivity*) cùng phân rã định lượng 6 nhóm lỗi `E1–E6` ở RQ4.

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
- **L9 — Đánh giá khả năng giải thích tự động thay vì khảo sát SRE quy mô lớn:** Để tránh thiên vị chủ quan từ chính tác giả (*author confirmation bias*), luận văn sử dụng bộ chỉ số định lượng tự động trên 100% lời giải thích (`Query Grounding`, kiểm toán mâu thuẫn KB/nhãn, *conservative hedging* và *counterfactual sensitivity*), đồng thời chuẩn bị sẵn bộ 60 mẫu phân tầng (`analysis/rq4_explainability_rubric.csv`) và script `compute_kappa.py` cho nghiên cứu đánh giá mù bởi nhiều kỹ sư SRE độc lập trong tương lai.
- **L10 — Môi trường thí nghiệm ngoại tuyến:** Toàn bộ thí nghiệm thực hiện trên Kaggle Notebooks (2× T4, 29 GB RAM) ở chế độ offline, chưa đo đạc độ ổn định vận hành dài hạn (streaming online drift, retraining định kỳ) trong môi trường production thực tế.

---

## 5.6. CÁC ĐE DỌA TÍNH HỢP LỆ (THREATS TO VALIDITY)

Phân tích theo 4 nhóm chuẩn của ACM SIGSOFT Empirical Standards, liên kết trực tiếp với nhật ký kiểm toán [experiments/deviations_log.md](file:///Users/ruby/dev/code-papers-main/experiments/deviations_log.md):

### 5.6.1. Internal Validity (Tính hợp lệ nội tại)
- **T1 — Lỗi cài đặt hoặc khác biệt với mã nguồn gốc:** Có nguy cơ tái lập sai bản chất phương pháp.  
  *Biện pháp giảm thiểu:* Đọc đối chiếu trực tiếp từng tệp mã nguồn gốc (`LightAD/`, `LogFormer/`, `LogRAG/`); sửa có kiểm chứng các lỗi thực tế trong repo gốc (bug tie-break `L2`, lỗi OOM lưu vector `F2`/`R1`, lỗi chọn checkpoint trên `test` `F3`, lỗi cắt từ đầu dòng `R2`) và công khai toàn bộ mã sai lệch **L1–L5, F1–F4, R1–R7** trong `experiments/deviations_log.md`.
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
- **T8 — Khai tử phiên bản cũ & biến động giá API thương mại:** `gpt-3.5-turbo-0125` (dùng trong `LogRAG.pdf`) đã bị OpenAI chính thức ngừng phục vụ từ 23/10/2026 (`404 NotFoundError`), và biểu giá API có thể thay đổi theo thời gian.  
  *Biện pháp giảm thiểu:* Cố định snapshot flagship **`gpt-4.1-2025-04-14`** kèm 2 tầng đối chiếu lưu trữ (`gpt-4.1-mini-2025-04-14`, `gpt-4o-mini-2024-07-18`), báo cáo đồng thời **số token đầu vào/đầu ra** (bất biến theo thời gian) và chi phí USD quy đổi theo `env/pricing.json`, đồng thời ưu tiên nhánh mã nguồn mở cục bộ **`Mistral-7B 4-bit` (\$0 API)** đảm bảo tính tái lập dài hạn.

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
  │   │   ├─ Hệ thống chủ yếu gặp bất thường ở mức thông điệp / từ khóa (kiểu BGL)?
  │   │   │   ├─ Yêu cầu bảo mật nội bộ 100%, $0 API, có 1× GPU (≥ 4 GB VRAM)
  │   │   │   │   → LogRAG / LogRAG-TG (Mistral-7B 4-bit NF4)
  │   │   │   │     [BGL F1 = 0.8260, VRAM 2.43 GB, $0 API, có lời giải thích]
  │   │   │   └─ Dùng API nhẹ & cần nâng chất lượng retrieval khi KB phủ thấp
  │   │   │       → LogRAG-TG (GPT-4o-mini)  [tránh LogRAG gốc khi KB phủ < 20%
  │   │   │         vì GPT-4o-mini thiên lệch báo động giả khi context = None]
  │   │   └─ Hệ thống chủ yếu gặp bất thường chuỗi/tần suất (kiểu HDFS)?
  │   │       → KHÔNG dùng LogRAG đơn-template đơn lẻ (Recall tối đa ~22%);
  │   │         cần kết hợp mô hình chuỗi bán giám sát (DeepLog/LogBERT) ở Giai đoạn 1.
  │   │
  │   └─ CÓ (huấn luyện có giám sát)
  │       │
  │       ├─ [Q2] Yêu cầu độ trễ siêu thấp (< 1 ms/đơn vị), CPU-only, chi phí $0?
  │       │   ├─ Hệ thống có tập template ổn định (kiểu HDFS)
  │       │   │   → LightAD (DT / KNN k=1 trên event-count vector) [F1 = 0.9996, 0.30 ms]
  │       │   └─ Hệ thống có template drift mạnh theo thời gian (kiểu BGL)
  │       │       → LightAD (`semantics_match` trên tập từ bỏ chữ số) [F1 = 0.9665, 0.03 ms]
  │       │         (TRÁNH dùng Drain count-vector đơn thuần khi unseen template drift cao!)
  │       │
  │       ├─ [Q3] Có GPU (~1.5 GB VRAM) và bắt buộc dùng đầu vào Drain templates?
  │       │   ├─ Có đủ nhãn ở miền đích (BGL/HDFS) → LogFormer `scratch` [F1 = 0.8825–0.9033, ~2 ms]
  │       │   └─ Chuyển giao từ miền nguồn ĐA DẠNG sang miền đích ít nhãn (BGL→HDFS)
  │       │       → LogFormer `adapter` (chỉ 2.87% tham số; tránh chuyển từ miền nhỏ sang miền lớn!)
  │       │
  │       └─ [Q4] Cần lời giải thích ngôn ngữ tự nhiên cho đội vận hành (Human-in-the-Loop)?
  │           → Kiến trúc lai: tầng phát hiện nhanh (LightAD / LogFormer) + tầng hậu kiểm/giải thích
  │             LogRAG / LogRAG-TG gọi theo unique flagged template (~$0.055 API hoặc $0 Mistral 4-bit).
```

### 5.7.2. Ma trận so sánh ra quyết định theo tiêu chí triển khai

**Bảng 5.3: Ma trận đánh đổi lựa chọn phương pháp theo kịch bản thực tế (dựa trên kết quả 5 seeds)**

| **Tiêu chí triển khai** | LightAD (Drain `dt`) | LightAD (`semantics_match`) | LogFormer (`adapter` / `scratch`) | **LogRAG-TG (Mistral 4-bit)** | **LogRAG-TG (GPT-4.1 full)** |
|---|---|---|---|---|---|
| **Yêu cầu nhãn bất thường** | Có (Supervised) | Có (Supervised) | Có (Supervised) | **Không (Semi-supervised)** | **Không (Semi-supervised)** |
| **$F_1$ trên HDFS (ổn định)** | ✅ **0.9996** | N/A *(chỉ BGL)* | ✅ 0.8984 / 0.9033 | ⚠️ 0.3635 *(+0.034, P=1.0)* | ⚠️ 0.3635 *(P=1.0, 0 FP)* |
| **$F_1$ trên BGL (drift mạnh)** | ❌ 0.5075 | ✅ **0.9665** | ✅ 0.8270 / 0.8825 | ✅ **0.9205** *(vượt LogFormer!)* | ❌ 0.3524 *(Val **0.7944**; base **0.8688**)* |
| **Yêu cầu phần cứng** | ✅ CPU (~1.0–1.6 GB RAM) | ✅ CPU (~1.26 GB RAM) | ⚠️ 1× T4 (1.4–1.5 GB VRAM) | ⚠️ 1× T4 (**2.26–2.52 GB VRAM**) | ⚠️ GPU nhẹ (0.44–0.77 GB) + API |
| **Độ trễ suy luận** | ✅ **0.30 ms/đơn vị** | ✅ **0.03 ms/đơn vị** | ✅ **1.95–2.82 ms/đơn vị** | ⚠️ ~2.0–8.5 s/tpl mới *(cache)* | ⚠️ ~0.30–1.04 s/tpl mới *(cache)* |
| **Chi phí API** | ✅ \$0 | ✅ \$0 | ✅ \$0 | ✅ **\$0 (100% nội bộ)** | ⚠️ Thấp (**\$0.88** / 20 runs chính) |
| **Khả năng giải thích** | ❌ Hộp đen (luật cây) | ⚠️ Trung bình (1-NN) | ❌ Hộp đen | ✅ Có (`reason`, 98–100% JSON) | ✅ Có (`reason`, 100% JSON) |
| **Kịch bản phù hợp nhất** | Hệ thống ổn định (HDFS), real-time | Log drift mạnh (BGL), real-time | Dùng Drain + có GPU (`scratch` / `BGL→HDFS`) | **Thiếu nhãn + nội bộ 100% + drift cao (BGL)** | API flagship, độ phủ KB vừa phải (`Val 0.87`) |

---

## 5.8. TÓM TẮT CHƯƠNG 5

Chương 5 đã giải thích cơ chế đằng sau toàn bộ kết quả thực nghiệm chính thức 5 seeds của ba thế hệ baseline và đề xuất cải tiến **LogRAG-TG (ND4)**, làm sáng tỏ năm phát hiện trụ cột: (1) vai trò mang tính quyết định của biểu diễn dữ liệu trước *template drift* ($+0.4590\ F_1$ giữa `semantics_match` và Drain `dt` trên BGL), (2) sức mạnh chống drift của nhúng Sentence-BERT kết hợp đánh đổi *negative transfer* trong LogFormer (`HDFS → BGL` giảm $-0.0555\ F_1$), (3) đột phá của đề xuất **`LogRAG-TG (Mistral-7B 4-bit, \$0 API, 2.26 GB VRAM)`** đạt **$F_1 = 0.9205$ trên BGL** (`+0.0944` so với baseline, **vượt cả `LogFormer scratch` có giám sát `0.8825` lẫn flagship `gpt-4.1` `0.3609`** nhờ `unseen_ctx_ppmi` giảm 85.3% không gian KB và giảm 66% retrieval rỗng), (4) bài học kiến trúc nhất quán từ ablation **Hybrid Soft PPMI** (phục hồi `+0.2214` BGL Val F1 và `+0.1137` BGL Test F1 cho `gpt-4.1` so với Hard PPMI), và (5) bằng chứng xuyên 3 quy mô OpenAI (`gpt-4o-mini`, `gpt-4.1-mini`, `gpt-4.1` full) rằng hiệu ứng quá bảo thủ (*over-conservatism*) & cứng nhắc từng chữ (*hyper-literalism*) dưới `PROMPT5` khi gặp retrieval rỗng là đặc tính hệ thống chứ không chỉ do cỡ mô hình nhỏ.

---

**[END OF CHAPTER 5 DRAFT v2.3 — 100% COMPLETE, 0 TBD]**
