# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU

> **Bản thảo hoàn chỉnh v1.0** — 2026-12-19 (đồng bộ 100% với 32 công trình Q1/Q2 trong `literature/02_papers.bib`, 3 bài báo gốc `LightAD.pdf` / `LogFormer.pdf` / `LogRAG.pdf`, Chương 3 và Chương 5)

---

## 2.1. CƠ SỞ LÝ THUYẾT VỀ PHÂN TÍCH LOG VÀ PHÁT HIỆN BẤT THƯỜNG

### 2.1.1. Bản chất và cấu trúc của dữ liệu log hệ thống

**Log hệ thống (System Logs)** là các bản ghi sự kiện bán cấu trúc có gắn dấu thời gian được sinh tự động bởi mã nguồn phần mềm (thông qua các câu lệnh ghi nhật ký như `LOG.info(...)`, `syslog`, `printk`) trong quá trình vận hành hệ thống phân tán, dịch vụ đám mây và siêu máy tính. Khác với số liệu định lượng (*metrics*) hay dấu vết phân tán (*traces*), log chứa thông tin ngữ nghĩa phong phú mô tả trực tiếp trạng thái thực thi, ngoại lệ phần mềm và sự cố phần cứng.

Một dòng log thô điển hình trong hệ thống lưu trữ phân tán **HDFS** (Xu et al., SOSP 2009) hoặc siêu máy tính **Blue Gene/L — BGL** (Oliner & Stearley, DSN 2007) có cấu trúc hai phần rõ rệt:

```text
[HDFS] 081109 203518 143 INFO dfs.DataNode$DataXceiver: Receiving block blk_-1608999687919862906 src: /10.250.19.102:54106 dest: /10.250.19.102:50010
[BGL]  - 1119859191 2005.06.27 R16-M1-N2-C:J17-U01 2005-06-27-00.59.51.127175 R16-M1-N2-C:J17-U01 RAS KERNEL INFO CE sym 0, at 0x1b8594e0, mask 0x40
```

- **Phần tiêu đề (*Header*):** gồm nhãn cảnh báo (trên BGL: `'-'` là bình thường, còn lại là mã cảnh báo), dấu thời gian (*timestamp*), mã tiến trình (*PID*) hoặc tọa độ nút phần cứng (*Node*), mức độ nghiêm trọng (*Level*: `INFO`, `WARN`, `ERROR`, `FATAL`), và tên thành phần (*Component*).
- **Phần nội dung (*Content*):** là văn bản bán cấu trúc kết hợp giữa **phần hằng (*Log Template / Event Key*)** cố định từ câu lệnh ghi log trong mã nguồn (ví dụ: `Receiving block <*> src: <*> dest: <*>`) và **phần biến (*Parameters*)** thay đổi theo thời gian chạy (như `BlockId`, địa chỉ IP, thanh ghi hex `0x1b8594e0`, mã lỗi).

### 2.1.2. Phân tích cú pháp log (*Log Parsing*) và thuật toán Drain

Vì số lượng giá trị biến trong log là vô hạn, đưa trực tiếp log thô vào các mô hình thống kê truyền thống dễ gây bùng nổ từ vựng (*Out-of-Vocabulary — OOV*). **Log Parsing** là bước tiền xử lý chuyển đổi các dòng log thô thành chuỗi các **mẫu sự kiện (*Event Templates*)** kèm danh sách tham số trích xuất.

Trong các công cụ phân tích cú pháp (như SLCT, IPLoM, Spell [Du & Li, ICDM 2016]), **Drain** (He et al., ICWS 2017) được cộng đồng xem là chuẩn thực tế (*de facto standard*) nhờ độ chính xác cao (0.90–0.98) và tốc độ xử lý trực tuyến độ phức tạp $O(\log n)$ thông qua **cây phân tích độ sâu cố định (*Fixed-Depth Parse Tree*)**:
1. **Tiền xử lý bằng biểu thức chính quy (*Regex*):** thay thế các mẫu biến điển hình (địa chỉ IP, `blk_*`, số hex) bằng ký hiệu đại diện `<*>`.
2. **Duyệt cây độ sâu cố định (`depth = 4`):** tầng 1 phân nhánh theo độ dài chuỗi token; tầng 2–3 phân nhánh theo các token đầu tiên (nếu token chứa chữ số sẽ đi vào nhánh ký tự đại diện `*`); tầng lá lưu danh sách các nhóm log (*log groups*).
3. **So khớp độ tương đồng token (`st = 0.5`):** tại nút lá, Drain tính độ tương đồng vị trí giữa thông điệp mới và template đại diện của từng nhóm:
   $$\text{simSeq}(s_1, s_2) = \frac{1}{L}\sum_{i=1}^{L}\mathbb{I}\!\left(s_1[i] = s_2[i]\right)$$
   Nếu $\max \text{simSeq} \ge st$, dòng log được gộp vào nhóm tương ứng và các vị trí khác nhau được thay bằng `<*>`; ngược lại tạo một nhóm template mới.

Áp dụng Drain lên hai tập dữ liệu chuẩn của luận văn thu được **`29` templates** duy nhất cho **HDFS_v1** (`11,175,629` dòng / `575,061` blocks) và **`1,820` EventId** duy nhất cho **BGL** (`4,713,479` dòng). Tuy nhiên, nhiều nghiên cứu thực nghiệm gần đây (Le & Zhang, ASE 2021; Khan et al., EMSE 2024; Yu et al., ICSE 2024) chỉ ra rằng **lỗi phân tích cú pháp (parsing errors)** — như gộp nhầm từ khóa lỗi vào `<*>` hoặc tách một sự kiện thành nhiều biến thể template khi hệ thống tiến hóa — có thể làm giảm 5%–15% $F_1$ (thậm chí hơn 45% với bộ phân loại cổ điển dưới *template drift* mạnh).

### 2.1.3. Gom nhóm (*Log Grouping*) và 4 phương thức biểu diễn log

Tùy theo cấu trúc sinh log, các dòng log được gom thành **đơn vị đánh giá (*log units / sessions*)** theo 3 cơ chế:
- **Cửa sổ phiên (*Session Window*):** gom theo định danh thực thể (ví dụ `BlockId` trong HDFS).
- **Cửa sổ cố định (*Fixed Window*):** gom theo từng khối $W$ dòng liên tiếp hoặc khung thời gian $\Delta t$ không chồng lấp.
- **Cửa sổ trượt (*Sliding Window*):** gom theo khung kích thước $W$ và bước trượt $S < W$ (ví dụ cửa sổ 20 giây / bước trượt 10 giây trên BGL trong luận văn) nhằm hạn chế cắt đôi chuỗi sự cố ở biên cửa sổ.

Từ các dòng hoặc cửa sổ log, các phương pháp trong văn liệu sử dụng **4 dạng biểu diễn chính**:
1. **Vector đếm sự kiện (*Event-Count Vector*):** $\mathbf{v} \in \mathbb{N}^{V}$ với $v_j$ là số lần xuất hiện của template $j$ trong phiên ($V = 29$ trên HDFS, $V = 1,820$ trên BGL). Rất nhẹ, nhanh, phù hợp cho học máy cổ điển (LightAD `knn`/`dt`/`slfn`), nhưng bỏ qua thứ tự sự kiện và mất khả năng tổng quát khi xuất hiện template chưa từng thấy trong tập huấn luyện.
2. **Tập từ loại bỏ chữ số (*Parsing-Free Token Set*):** tách dòng log theo khoảng trắng, loại các token chứa chữ số (giữ lại phần từ vựng mô tả hành vi hệ thống) rồi đo độ tương đồng trực tiếp bằng **khoảng cách Jaccard** (LightAD `semantics_match` trên BGL). Không phụ thuộc parser, chống chịu tốt trước *template drift*.
3. **Chuỗi chỉ số mẫu sự kiện (*Template Index Sequence*):** $(e_1, e_2, \dots, e_L)$ bảo toàn thứ tự thực thi, làm đầu vào cho mạng hồi quy (DeepLog, LogAnomaly) hoặc mạng nhúng ngữ nghĩa chuỗi (LogFormer).
4. **Biểu diễn ngữ nghĩa liên tục (*Dense Semantic Embeddings*):** ánh xạ nội dung log hoặc chuỗi template sang không gian vector $\mathbb{R}^d$ bằng các mô hình ngôn ngữ tiền huấn luyện như **Sentence-BERT** ($d=768$, LogFormer), **BERT / BigLog** ($d=768$, LogRAG Giai đoạn 1), hoặc **BGE** ($d=384$, truy xuất RAG cục bộ trong luận văn). Biểu diễn này giúp nắm bắt tương đồng ngữ nghĩa ngay cả khi xuất hiện template mới (*unseen templates*).

### 2.1.4. Định nghĩa hình thức bài toán và 4 thách thức cốt lõi

Cho tập dữ liệu log gồm các đơn vị đánh giá $\mathcal{U} = \{u_1, u_2, \dots, u_N\}$, trong đó mỗi đơn vị $u_i$ có nhãn nhị phân $y_i \in \{0, 1\}$ ($0$: bình thường, $1$: bất thường; ở bài toán gom nhóm theo cửa sổ, $y_i = 1$ nếu tồn tại ít nhất một dòng log bất thường trong $u_i$). Bài toán phát hiện bất thường log nhằm học một hàm phân loại $f: \mathcal{U} \to \{0, 1\}$ (kèm điểm bất thường liên tục $s: \mathcal{U} \to \mathbb{R}$) theo một trong hai chế độ giám sát chính:
- **Học có giám sát (*Supervised*):** tập huấn luyện $\mathcal{D}_{\text{train}}$ chứa đầy đủ cả mẫu bình thường ($y=0$) và bất thường ($y=1$) — như LightAD và LogFormer.
- **Học bán giám sát (*Semi-Supervised / One-Class*):** tập huấn luyện $\mathcal{D}_{\text{train}}^{\text{norm}}$ **chỉ chứa các mẫu bình thường ($y=0$)**, mô hình học biên phân bố hành vi chuẩn và coi mọi lệch pha vượt biên là bất thường — như DeepLog, LogBERT và LogRAG.

Bài toán đối mặt với **4 thách thức cốt lõi** quyết định hiệu năng trong thực tế:
1. **Mất cân bằng lớp nghiêm trọng (*Severe Class Imbalance*):** Tỷ lệ bất thường rất nhỏ (`2.93%` block trên HDFS; `6.34%` cửa sổ test trên BGL), khiến chỉ số *Accuracy* vô nghĩa và bắt buộc phải đánh giá bằng **Precision ($P$), Recall ($R$), $F_1$-Score, PR-AUC và FPR**.
2. **Trôi dạt mẫu sự kiện theo thời gian (*Temporal Concept / Template Drift*):** Khi hệ thống nâng cấp hoặc xuất hiện lỗi phần cứng mới, phần lớn template trong tập kiểm thử tương lai chưa từng có mặt trong tập huấn luyện (trên phân chia thời gian `70/15/15` của BGL, có tới **83.5%** cửa sổ bất thường chứa template mới và độ phủ KB bình thường chỉ còn **13.46%**).
3. **Đa dạng bản chất bất thường (*Message-Level vs. Sequence/Count Anomalies*):** Trên siêu máy tính (BGL), bất thường thường thể hiện trực tiếp qua từ khóa/mã lỗi ở từng thông điệp đơn lẻ; ngược lại, trên hệ thống phân tán (HDFS), **77.8%** block bất thường chỉ gồm toàn các template bình thường nhưng bị thiếu bước, lặp thừa hoặc sai thứ tự thực thi.
4. **Đánh đổi giữa hiệu năng, chi phí vận hành và khả năng giải thích (*Accuracy–Efficiency–Explainability Trade-off*):** Hệ thống vận hành thực tế cần cảnh báo độ trễ thấp, chi phí hạ tầng/API chấp nhận được, đồng thời cung cấp lý do minh bạch để kỹ sư SRE xử lý nhanh mà không bị ngập trong cảnh báo giả (*alert fatigue*).

---

## 2.2. PHÂN LOẠI CÁC PHƯƠNG PHÁP PHÁT HIỆN BẤT THƯỜNG LOG (TAXONOMY)

Dựa trên quá trình phát triển công nghệ giai đoạn 2015–2025 và khảo sát có hệ thống 32 công trình Q1/Q2, luận văn phân chia các phương pháp phát hiện bất thường log thành **3 thế hệ chính**:

```text
Phát hiện Bất thường dựa trên Dữ liệu Log (Log-based Anomaly Detection)
├── Thế hệ 1: Học máy cổ điển & So khớp ngữ nghĩa đơn giản (Classical ML)
│   ├── Không giám sát / Khai phá luật: PCA (Xu et al., 2009; TOSEM 2024), Invariants Mining, LogCluster
│   └── Có giám sát nhẹ: SVM, Decision Tree, KNN, SLFN, Parsing-free Jaccard → LightAD (ICSE 2024) ★
├── Thế hệ 2: Học sâu chuỗi, Biểu diễn ngữ nghĩa & Đồ thị (Deep Learning)
│   ├── Mạng hồi quy (RNN/LSTM/GRU): DeepLog (CCS 2017), LogAnomaly (IJCAI 2019), LogRobust (FSE 2019), PLELog (ICSE 2021)
│   ├── Autoencoder & Một lớp sâu: OC4Seq (KDD 2021), DeepSVDD (Ruff et al., ICML 2018), WAKE (TKDE 2023)
│   ├── Transformer & Tiền huấn luyện: LogBERT (IJCNN 2021), NeuralLog (ASE 2021), TransLog (ICDM 2022),
│   │                                   LogFiT (TSE 2024), LogSD (FSE 2024), LogFormer (AAAI 2024) ★
│   └── Mạng nơ-ron đồ thị (GNN): GAE-Log (TKDE 2023), Logs2Graphs (ICSE 2024), LogEntity-Graph (TSE 2025)
└── Thế hệ 3: Mô hình Ngôn ngữ Lớn & Tăng cường Truy xuất (LLM & RAG, 2024–nay)
    ├── Zero-shot / Prompt Engineering: LogGPT (2023), LogPrompt (ICSE 2024)
    └── Bán giám sát + RAG hậu kiểm: LogRAG (ISSRE 2024) ★  →  LogRAG-TG (Đề xuất ND4 của luận văn)
```

**Bảng 2.1: Đối chiếu tổng quan 3 thế hệ phương pháp và số liệu công bố trong bài báo gốc**

| Thế hệ | Phương pháp đại diện | Hội nghị / Tạp chí | Kiểu học | Cần Parser? | $F_1$ gốc (HDFS) | $F_1$ gốc (BGL) | Giải thích tự nhiên |
|---|---|---|---|---:|---:|---:|:---:|
| **ML cổ điển** | **LightAD** (Yu et al.) ★ | ICSE 2024 | Có giám sát | Không (BGL) / Có | **0.9990** (DT) | **0.9802** (KNN Jaccard) | Không (luật cây / 1-NN) |
| **RNN (LSTM)** | DeepLog (Du et al.) | CCS 2017 | Bán giám sát | Có (Drain/Spell) | 0.960 | 0.780 *(0.32–0.35 theo thời gian)* | Không |
| **RNN (GRU)** | LogAnomaly (Meng et al.) | IJCAI 2019 | Bán giám sát | Có | 0.950 | 0.960 *(0.34–0.43 theo thời gian)* | Không |
| **Bi-LSTM** | LogRobust (Zhang et al.) | FSE 2019 | Có giám sát | Có | 0.987 | 0.752–0.878 | Không |
| **BERT MLM** | LogBERT (Guo et al.) | IJCNN 2021 | Bán giám sát | Có | 0.960 | 0.930 | Không |
| **BERT Parsing-free** | NeuralLog (Le & Zhang) | ASE 2021 | Có giám sát | Không | 0.996 | 0.964 | Không |
| **Transformer PEFT** | **LogFormer** (Guo et al.) ★ | AAAI 2024 | Có giám sát | Có (Drain) | **0.98** *(0.911 không Log-Attn)* | **0.97** *(0.943 không Log-Attn)* | Không (Attention) |
| **LLM + RAG** | **LogRAG** (Zhang et al.) ★ | ISSRE 2024 | **Bán giám sát** | Lai (Token + Drain) | *Chưa đánh giá* | **0.898** (Mistral w=200) / **0.888** (GPT 0.5h) | **Có** (`reason` JSON) |

*(Ghi chú: Các dấu ★ đánh dấu 3 phương pháp nền tảng được tái lập và đối chuẩn thống nhất trong luận văn này.)*

---

## 2.3. TỔNG QUAN CÁC NGHIÊN CỨU LIÊN QUAN (32 CÔNG TRÌNH Q1/Q2, 2016–2025)

Để bảo đảm tính bao quát và cập nhật, luận văn rà soát **32 công trình bình duyệt Q1/Q2** công bố tại các hội nghị và tạp chí hàng đầu trong lĩnh vực Kỹ nghệ phần mềm, An toàn hệ thống và Trí tuệ nhân tạo (ICSE, FSE, ASE, AAAI, ISSRE, IEEE TSE, IEEE TKDE, ACM TOSEM, CCS, IJCAI, KDD, ICDM, ICWS, EMSE), phân bố theo 4 giai đoạn chính:

### 2.3.1. Giai đoạn nền tảng: Parser và Học sâu chuỗi (2016–2019 — 5 công trình)

Giai đoạn này đặt nền móng cho toàn bộ quy trình phát hiện bất thường log hiện đại. Về tiền xử lý, **Spell** (Du & Li, ICDM 2016) sử dụng chuỗi con chung dài nhất (LCS) và **Drain** (He et al., ICWS 2017) sử dụng cây độ sâu cố định để trích xuất template trực tuyến ở tốc độ hàng chục nghìn dòng/giây.

Về mô hình phát hiện, **DeepLog** (Du et al., CCS 2017) là công trình tiên phong áp dụng mạng LSTM bán giám sát để dự đoán sự kiện kế tiếp trong chuỗi log bình thường; một dòng log bị coi là bất thường nếu không nằm trong top-$g$ dự đoán xác suất cao nhất. Tiếp nối hướng này, **LogAnomaly** (Meng et al., IJCAI 2019) đề xuất nhúng ngữ nghĩa *Template2Vec* kết hợp mạng GRU để phát hiện đồng thời cả bất thường thứ tự (*sequential*) lẫn bất thường tần suất (*quantitative*). Nhằm đối phó với tính bất ổn của log khi phần mềm cập nhật, **LogRobust** (Zhang et al., FSE 2019) chuyển template thành vector ngữ nghĩa TF-IDF kết hợp FastText rồi đưa qua Bi-LSTM có cơ chế chú ý (*attention*). Tuy nhiên, các nghiên cứu kiểm chứng độc lập sau này (Le & Zhang, ICSE 2022; Zhang et al., ISSRE 2024) chỉ ra rằng nhóm RNN/LSTM bán giám sát thường sụt Precision nghiêm trọng khi chia dữ liệu theo thứ tự thời gian chặt chẽ.

### 2.3.2. Giai đoạn Transformer, biểu diễn ngữ nghĩa và nghiên cứu thực nghiệm phản biện (2020–2023 — 12 công trình)

Sự bùng nổ của các mô hình ngôn ngữ tiền huấn luyện đã chuyển dịch bài toán sang khai thác ngữ nghĩa sâu. Các nghiên cứu tiên phong áp dụng Masked Language Modeling cho log gồm mô hình dựa trên MLM (ECML-PKDD 2020) và **LogBERT** (Guo et al., IJCNN 2021), kết hợp mục tiêu dự đoán token bị che với ràng buộc hình cầu siêu cầu (*hypersphere*) để nén biểu diễn chuỗi bình thường. **NeuralLog** (Le & Zhang, ASE 2021) lần đầu loại bỏ hoàn toàn bước log parsing bằng cách mã hóa trực tiếp thông điệp log thô qua BERT và phân loại bằng Transformer, tránh sai số từ Drain. Ở nhánh giảm phụ thuộc nhãn, **PLELog** (Yang et al., ICSE 2021) dùng ước lượng nhãn xác suất kết hợp GRU có chú ý, **OC4Seq** (Han et al., KDD 2021) áp dụng học một lớp trên chuỗi sự kiện, **LogOnline** (Wang et al., ASE 2023) bổ sung cơ chế cập nhật trực tuyến, còn **TransLog** (Guo et al., ICDM 2022) xây dựng khung Transformer hợp nhất cho chuyển giao miền (tiền thân trực tiếp của LogFormer).

Ở nhánh học biểu diễn đồ thị và bán/yếu giám sát, **GAE-Log** (Liu et al., IEEE TKDE 2023) kết hợp bộ mã hóa tự động đối nghịch với dung hợp đồ thị, **WAKE** (Liu et al., IEEE TKDE 2023) phát triển autoencoder yếu giám sát, **ASGNet** (Wang et al., IEEE TSE 2023) dùng mạng cổng ngữ nghĩa, **MLog** (IEEE TSE 2023) kết hợp Mogrifier LSTM, và **Interpretable UAD** (Zhao et al., IEEE BigData 2023) tiên phong tạo giải thích mức thời gian và thông điệp cho mô hình không giám sát.

Đáng chú ý nhất trong giai đoạn này là **nghiên cứu thực nghiệm phản biện của Le & Zhang (ICSE 2022 — *LogADEmpirical*)**: các tác giả chỉ ra rằng các sai sót trong thiết kế thực nghiệm — đặc biệt là **xáo trộn dữ liệu ngẫu nhiên trước khi chia train/test trên tập log có trục thời gian** (gây rò rỉ dữ liệu tương lai) — đã thổi phồng $F_1$ của nhiều mô hình học sâu tới 10%–20%. Phát hiện này trở thành nền tảng phương pháp luận trực tiếp cho giao thức chia dữ liệu không rò rỉ (`D1`, `D7`) trong luận văn của chúng tôi.

### 2.3.3. Giai đoạn hiện đại: Phản biện Học máy cổ điển, Chuyển giao, Đồ thị và LLM/RAG (2024–2025 — 15 công trình)

Giai đoạn 2024–2025 chứng kiến **4 xu hướng nghiên cứu nổi bật** định hình trực tiếp bối cảnh của luận văn:

1. **Sự trở lại của phản biện Học máy cổ điển và kiểm toán phương pháp luận:**  
   **LightAD** (Yu et al., ICSE 2024) chứng minh các thuật toán cực kỳ đơn giản (KNN $k=1$, Decision Tree, SLFN, so khớp Jaccard không parser) vượt mặt CNN, LogRobust và NeuralLog về cả $F_1$ lẫn tốc độ (nhanh hơn tới 1,000×) trên 5 tập dữ liệu công khai. Song song đó, công trình cải tiến PCA trên ACM TOSEM 2024 cũng xác nhận phương pháp tuyến tính vẫn rất cạnh tranh; **Khan et al. (EMSE 2024)** định lượng tác hại 5%–15% $F_1$ của lỗi log parsing; và **Landauer et al. (FSE 2024 — *Critical Review*)** chỉ trích các thiên lệch cấu trúc sẵn có trong các tập dữ liệu chuẩn như HDFS và BGL.
2. **Học chuyển giao tiết kiệm tham số, học tự giám sát và tự động hóa:**  
   **LogFormer** (Guo et al., AAAI 2024) đề xuất quy trình tiền huấn luyện + tinh chỉnh *Adapter* (chỉ cập nhật ~3%–5% tham số) để chuyển giao tri thức giữa các hệ thống; **MetaLog** (Zhang et al., ICSE 2024) áp dụng học siêu cấp MAML cho phát hiện đa hệ thống ít nhãn; **LogFiT** (Singh et al., IEEE TSE 2024) tinh chỉnh BERT chỉ trên dữ liệu bình thường; **LogSD** (Liu et al., FSE 2024) dùng che tần suất tự giám sát; **LogCraft** (Zhang et al., ASE 2024) áp dụng AutoML không giám sát; và **SpikeLog** (Zhao et al., IEEE TKDE 2024) thử nghiệm mạng nơ-ron xung yếu giám sát.
3. **Khai phá cấu trúc đồ thị cho log đan xen:**  
   **Logs2Graphs** (Li et al., ICSE 2024 Companion) chuyển chuỗi log thành đồ thị để phát hiện bất thường cấp đồ thị bằng GNN; và mới nhất là **LogEntity-Graph** (Chu et al., IEEE TSE 2025) mô hình hóa quan hệ liên kết ngữ nghĩa giữa sự kiện log và thực thể dịch vụ nhằm giải quyết bài toán log đan xen đa luồng (*interleaved logs*) trong kiến trúc microservice.
4. **Kỷ nguyên Mô hình Ngôn ngữ Lớn (LLM) và Truy xuất Tăng cường (RAG):**  
   **LogPrompt** (Liu et al., ICSE 2024) thiết kế kỹ thuật prompt zero-shot giúp LLM vượt nhiều baseline có giám sát trong kịch bản không có dữ liệu huấn luyện nội miền, nhưng chi phí gọi GPT-4 trực tiếp cho từng dòng log rất cao. **LogRAG** (Zhang et al., ISSRE 2024) khắc phục điểm yếu chi phí và thiếu tri thức chuyên miền bằng kiến trúc 2 giai đoạn **DeepSVDD + RAG hậu kiểm trên từng template duy nhất**, vừa đạt $F_1$ cao trong chế độ bán giám sát vừa xuất kèm lời giải thích dạng JSON. Tuy vậy, LogRAG vẫn dùng truy xuất cosine phẳng trên toàn bộ kho tri thức, chưa thử nghiệm trên HDFS, và chưa giải quyết hiệu năng của LLM mở cục bộ dưới *template drift* mạnh.

**Bảng 2.2: Tổng hợp 32 công trình Q1/Q2 (2016–2025) phân loại theo năm và vai trò đối với luận văn**

| Giai đoạn | Số bài | Các công trình tiêu biểu (`literature/02_papers.bib`) | Đóng góp chính cho khung nghiên cứu luận văn |
|---|---:|---|---|
| **2016–2019** | 5 | Spell (ICDM'16), **Drain** (ICWS'17), DeepLog (CCS'17), LogAnomaly (IJCAI'19), LogRobust (FSE'19) | Bộ parser chuẩn Drain (`depth=4, st=0.5`); nền tảng bài toán bất thường chuỗi và định lượng |
| **2020–2022** | 8 | MLM-Log (ECML'20), LogBERT (IJCNN'21), NeuralLog (ASE'21), PLELog (ICSE'21), OC4Seq (KDD'21), **LogADEmpirical** (ICSE'22), TransLog (ICDM'22) | Biểu diễn BERT/parsing-free; cảnh báo rò rỉ dữ liệu thời gian (cơ sở cho D1, D7) |
| **2023** | 5 | GAE-Log (TKDE'23), WAKE (TKDE'23), Interpretable UAD (BigData'23), LogOnline (ASE'23), ASGNet & MLog (TSE'23) | Hướng khai thác quan hệ cấu trúc và yêu cầu đánh giá khả năng giải thích (RQ4) |
| **2024–2025** | 14 | **LightAD** (ICSE'24), **LogFormer** (AAAI'24), **LogRAG** (ISSRE'24), LogPrompt (ICSE'24), MetaLog (ICSE'24), LogSD (FSE'24), LogCraft (ASE'24), Logs2Graphs (ICSE'24), SpikeLog (TKDE'24), LogFiT (TSE'24), Parsing Impact (EMSE'24), Critical Review (FSE'24), PCA-based (TOSEM'24), **LogEntity-Graph** (TSE'25) | **3 baseline trực tiếp** đại diện 3 thế hệ công nghệ; động lực cho cải tiến **LogRAG-TG** dựa trên đồ thị đồng xuất hiện template (ND4) |

---

## 2.4. PHÂN TÍCH CHUYÊN SÂU 3 PHƯƠNG PHÁP NỀN TẢNG ĐƯỢC CHỌN

Để đánh giá công bằng và toàn diện ba thế hệ công nghệ, luận văn lựa chọn ba công trình tiêu biểu công bố cùng năm 2024 tại các hội nghị Q1 hàng đầu (**ICSE 2024**, **AAAI 2024**, **ISSRE 2024**) có mã nguồn công khai để tái lập:

### 2.4.1. LightAD (Yu et al., ICSE 2024) — Đại diện Thế hệ 1 (Học máy cổ điển)

LightAD đặt câu hỏi phản biện căn bản: *Liệu các mô hình học sâu đắt đỏ có thực sự cần thiết cho bài toán phân loại nhị phân trên log?* Thay vì xây mạng sâu, LightAD áp dụng hai chiến lược tối giản tương ứng với đặc thù từng loại dữ liệu:
- **Cho dữ liệu mức phiên (HDFS):** biểu diễn mỗi block bằng vector tần suất sự kiện $\mathbf{v} \in \mathbb{N}^{V}$ rồi huấn luyện trực tiếp 3 bộ phân loại cổ điển có giám sát:
  1. **KNN ($k=1$):** tìm láng giềng gần nhất theo khoảng cách Euclid sau khi khử trùng lặp vector huấn luyện.
  2. **Decision Tree (DT):** cây quyết định tiêu chuẩn Gini không giới hạn độ sâu (`max_depth=None`).
  3. **SLFN:** mạng nơ-ron truyền thẳng 1 tầng ẩn (`hidden_layer_sizes=(25,)`).
- **Cho dữ liệu mức thông điệp (BGL — biến thể `semantics_match`):** bỏ qua hoàn toàn Drain parser, tách dòng log theo khoảng trắng, loại mọi token chứa chữ số thành tập từ $A$ và tìm dòng huấn luyện gần nhất $B^*$ theo **khoảng cách Jaccard**:
  $$d_{\text{Jaccard}}(A, B) = 1 - \frac{|A \cap B|}{|A \cup B|}$$
  Nhãn dự đoán của thông điệp kiểm thử được gán theo số phiếu đa số của nhãn tại $B^*$.

**Điểm mạnh & hạn chế:** Tốc độ huấn luyện/suy luận cực nhanh (chạy hoàn toàn trên CPU, độ trễ dưới 1 ms), chính xác rất cao khi có đầy đủ nhãn; nhưng **bắt buộc cần nhãn bất thường (supervised)**, phụ thuộc mạnh vào biểu diễn đầu vào (nhánh Drain count-vector rất yếu trước *template drift*), và không sinh lời giải thích ngôn ngữ tự nhiên.

### 2.4.2. LogFormer (Guo et al., AAAI 2024) — Đại diện Thế hệ 2 (Transformer chuyển giao)

LogFormer giải quyết bài toán tổng quát hóa đa miền và chi phí huấn luyện lại toàn mạng bằng **quy trình 2 giai đoạn Tiền huấn luyện – Tinh chỉnh Adapter (*Pre-train and Adapter-based Tuning*)**:
- **Trích xuất đặc trưng ngữ nghĩa:** Mỗi chuỗi gồm $l = 20$ template được mã hóa qua mô hình **Sentence-BERT** đóng băng (`distilbert-base-nli-mean-tokens`) thành ma trận $\mathbf{X}_E \in \mathbb{R}^{20 \times 768}$, cộng với mã hóa vị trí hình sin (*sinusoidal positional encoding*).
- **Kiến trúc Encoder 4 lớp & Bottleneck Adapter:** Xếp chồng $N = 4$ lớp Transformer Encoder (`nhead = 8`, `d_ff = 3072`, kích hoạt GELU). Ở giai đoạn 1 (*Pre-training*), toàn bộ tham số encoder $\Theta$ được huấn luyện có giám sát trên miền nguồn (ví dụ BGL) bằng hàm mất mát Binary Cross-Entropy. Ở giai đoạn 2 (*Adapter Tuning*), toàn bộ $\Theta_f$ được **đóng băng**, chỉ chèn và huấn luyện các khối **Bottleneck Adapter** ($\theta_a$) có chiều nút cổ chai $m = 64 \ll d = 768$:
  $$\mathbf{h}' = \mathbf{W}_{\text{up}}\,\sigma\!\left(\mathbf{W}_{\text{down}}\,\mathbf{h}\right) + \mathbf{h}, \quad \mathbf{W}_{\text{down}} \in \mathbb{R}^{m \times d},\; \mathbf{W}_{\text{up}} \in \mathbb{R}^{d \times m}$$
  cùng lớp phân loại tuyến tính cuối `fc1(768 × 20 → 2)`, giúp giảm số tham số cần cập nhật xuống chỉ còn **2.87%** (`836,098 / 29,175,298` tham số).
- **Ghi nhận kỹ thuật về Log-Attention:** Trong bài báo gốc, tác giả đề xuất thêm bias mã hóa tham số $\phi_p$ vào phép chú ý ($\text{Softmax}(QK^\top/\sqrt{d/h} + \phi_p)V$), nhưng **kho mã nguồn công khai `HC-Guo/LogFormer` không phát hành mô-đun này** (dùng `nn.MultiheadAttention` chuẩn; theo Table 5 của chính bài báo gốc, bỏ Log-Attention làm $F_1$ giảm từ `0.952 → 0.911` trên HDFS và `0.974 → 0.943` trên BGL). Ngoài ra, việc chọn miền nguồn có ít template (như `HDFS → BGL`) tiềm ẩn rủi ro **chuyển giao âm (*negative transfer*)**.

### 2.4.3. LogRAG (Zhang et al., ISSRE 2024) — Đại diện Thế hệ 3 (Bán giám sát + LLM/RAG)

LogRAG là khung phát hiện bất thường log **bán giám sát** đầu tiên tích hợp **Retrieval-Augmented Generation (RAG)** vào giai đoạn hậu kiểm nhằm giảm cảnh báo giả mà không cần nhãn bất thường và không mô hình hóa thứ tự chuỗi:
- **Giai đoạn 1 — Phát hiện một lớp sâu (DeepSVDD trên Log Tokens):** Nhằm tránh sai số từ parser, mỗi dòng log được làm sạch thành tập *Log Tokens* (tách dấu phân cách, tách camelCase, bỏ chữ số, viết thường), mã hóa bằng BERT 768 chiều (BigLog trong bài báo gốc; `bert-base-uncased` theo D5 trong luận văn), rồi đưa qua mạng `MLP(768 → 128 → 128 → 32)` huấn luyện **chỉ trên log bình thường** theo hàm mục tiêu **Soft-Boundary DeepSVDD** (Ruff et al., ICML 2018):
  $$\min_{R, \mathcal{W}}\; R^2 + \frac{1}{\nu n}\sum_{i=1}^{n}\max\!\left\{0,\; \|\phi(\mathbf{x}_i; \mathcal{W}) - \mathbf{c}\|^2 - R^2\right\} + \frac{\lambda}{2}\sum_{\ell=1}^{L}\|\mathbf{W}^\ell\|_F^2$$
  Mọi dòng có điểm bất thường $s(\mathbf{x}) = \|\phi(\mathbf{x}; \mathcal{W}^*) - \mathbf{c}\|^2 - R^2 > 0$ bị gắn cờ nghi ngờ (Recall rất cao $\approx 1.0$, nhưng Precision thấp do mọi mẫu chưa gặp đều rơi ngoài hình cầu).
- **Giai đoạn 2 — Hậu kiểm bằng RAG + LLM trên từng Log Template duy nhất:** Với mỗi `EventTemplate` duy nhất bị Giai đoạn 1 gắn cờ, hệ thống truy xuất tối đa **`top_k = 5`** template bình thường lịch sử có độ tương đồng cosine **$> 0.8$** từ cơ sở tri thức vector (Knowledge Base — KB), ghép vào mẫu lệnh chuỗi suy luận 3 bước (**`PROMPT5`**, yêu cầu trả về JSON `{is_anomaly, reason}`): (1) so sánh với các mẫu bình thường đã biết; (2) nếu đồng nhất/tương đồng cao về cấu trúc và ngữ nghĩa thì phân loại Bình thường; (3) ngược lại tự phân tích từ khóa lỗi và bỏ qua `<*>`.

**Điểm nghẽn lý thuyết của LogRAG gốc:** (1) Truy xuất **cosine phẳng** trên toàn bộ KB dễ bị nhiễu khi nhiều mẫu có từ vựng gần nhau và đặc biệt **trả về rỗng (`None`)** khi *template drift* đẩy độ phủ KB xuống thấp (13.46% trên BGL test); (2) Khi `context = None`, các mô hình LLM hiện đại dễ rơi vào thiên lệch bảo thủ (*over-conservatism*) làm sụp Precision; (3) Vì đánh giá từng template độc lập, LogRAG không nắm bắt được bất thường thuần chuỗi trên HDFS.

---

## 2.5. TỔNG HỢP KHOẢNG TRỐNG NGHIÊN CỨU VÀ ĐỊNH VỊ LUẬN VĂN

Từ phân tích 32 công trình và kiểm toán chuyên sâu 3 baseline, luận văn xác định **5 khoảng trống nghiên cứu cụ thể** cần giải quyết:

1. **Khoảng trống 1 — Thiếu benchmark thống nhất, không rò rỉ giữa 3 thế hệ công nghệ:** Chưa có công trình Q1/Q2 nào đặt đồng thời **ML cổ điển mạnh (LightAD)**, **Transformer chuyển giao (LogFormer)** và **LLM+RAG bán giám sát (LogRAG)** lên đúng cùng phân chia dữ liệu (`80/10/10` HDFS; `70/15/15` theo thời gian BGL, 20s/10s), cùng 5 hạt giống cố định và kiểm định thống kê nghiêm ngặt (Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$).
2. **Khoảng trống 2 — Thiếu đánh giá đa chiều về chi phí thực tế (RQ2 & RQ3):** Phần lớn bài báo chỉ báo cáo $F_1$, bỏ qua độ trễ suy luận đơn mẫu, đỉnh tiêu thụ RAM/VRAM, chi phí USD thực tế của API thương mại và so sánh độ nhạy xuyên nhiều thế hệ/quy mô LLM (**Mistral-7B 4-bit cục bộ** vs. **GPT-4o-mini / GPT-4.1-mini / GPT-4.1**).
3. **Khoảng trống 3 — Bỏ ngỏ giới hạn cấu trúc của LogRAG trên dữ liệu bất thường chuỗi (HDFS) và dưới *drift* khắc nghiệt:** LogRAG chưa từng được đánh giá trên HDFS và chưa được kiểm chứng khả năng chịu đựng khi độ phủ KB sụt sâu dưới 15%.
4. **Khoảng trống 4 — Truy xuất RAG phẳng chưa tận dụng cấu trúc đồng xuất hiện không giám sát của hệ thống (động lực cho ND4 — `LogRAG-TG`):** Chưa có công trình nào tích hợp **ma trận đồng xuất hiện PPMI không giám sát** kết hợp **contextual fallback cho unseen templates** và **Hybrid Soft PPMI** vào đường ống RAG hậu kiểm log.
5. **Khoảng trống 5 — Thiếu đánh giá định lượng, khách quan về phân rã lỗi và khả năng giải thích của LLM (RQ4):** Chưa có kiểm toán tự động trên toàn bộ tập kiểm thử về độ bám sát bằng chứng (*Query Grounding*), ảo giác/mâu thuẫn logic kiểm chứng được, thiên lệch bảo thủ (*Conservative Hedging*) và độ nhạy phản thực khi thay đổi ngữ cảnh RAG.

Chương 3 tiếp theo sẽ trình bày chi tiết phương pháp nghiên cứu, hệ thống quyết định thiết kế chuẩn hóa (`D1–D11`), và kiến trúc đề xuất **LogRAG-TG** nhằm lấp đầy trọn vẹn cả 5 khoảng trống trên.

---

**[END OF CHAPTER 2 DRAFT v1.0]**
