# SETUP CHECKLIST — TASK 1.0

> **Mục đích:** Chuẩn bị hạ tầng và kiểm soát phiên bản trước khi bắt đầu thực hiện luận văn.
> 
> **Thời gian ước lượng:** 3-4 giờ  
> **Khởi tạo:** 2026-12-16  
> **Trạng thái:** 🟡 Đang thực hiện

---

## 📋 CHECKLIST TỔNG THỂ

### ✅ Hoàn tất
- [x] Tạo file `TRACKING.md`
- [x] Tạo cấu trúc thư mục dự án
- [x] Tạo file `docs/setup_checklist.md`

### ⬜ Cần thực hiện

#### 1. Kaggle Setup
- [ ] **Xác thực số điện thoại Kaggle**
  - Truy cập: https://www.kaggle.com/settings
  - Xác thực số điện thoại để bật GPU và Internet
  - Kiểm tra GPU quota (Settings → Accelerator)
  - Mục tiêu: ~30 giờ GPU/tuần
  
- [ ] **Kiểm tra GPU T4 × 2**
  - Tạo notebook test: `Test GPU`
  - Chạy lệnh: `!nvidia-smi`
  - Xác nhận: 2× Tesla T4, mỗi GPU 16 GB VRAM
  - Xác nhận: 4 vCPU, 29 GB RAM
  
- [ ] **Tạo Kaggle Secrets**
  - Truy cập: https://www.kaggle.com/settings → Add-ons → Secrets
  - Thêm `HF_TOKEN` (sẽ điền sau khi có từ HuggingFace)
  - Thêm `OPENAI_API_KEY` (sẽ điền sau khi có từ OpenAI)
  - ⚠️ **KHÔNG BAO GIỜ commit secrets vào git**

---

#### 2. HuggingFace Setup
- [ ] **Tạo HuggingFace Account** (nếu chưa có)
  - Đăng ký: https://huggingface.co/join
  
- [ ] **Tạo Read Token**
  - Truy cập: https://huggingface.co/settings/tokens
  - Tạo token mới (Read access)
  - Lưu token vào nơi an toàn
  
- [ ] **Chấp nhận license Mistral-7B-Instruct-v0.2**
  - Truy cập: https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2
  - Click "Agree and access repository"
  - Xác nhận có thể xem model card
  
- [ ] **Lưu HF_TOKEN vào Kaggle Secrets**
  - Copy token từ HuggingFace
  - Paste vào Kaggle Secrets với tên `HF_TOKEN`

---

#### 3. OpenAI Setup
- [ ] **Tạo OpenAI Account** (nếu chưa có)
  - Đăng ký: https://platform.openai.com/signup
  
- [ ] **Tạo API Key**
  - Truy cập: https://platform.openai.com/api-keys
  - Tạo key mới với tên: `LogAD-Thesis-2027`
  - Lưu key vào nơi an toàn (chỉ hiện 1 lần!)
  
- [ ] **Đặt Spending Limit**
  - Truy cập: https://platform.openai.com/account/billing/limits
  - Đặt hard limit: **$30** (đủ cho toàn bộ luận văn)
  - Đặt soft limit: $20 (cảnh báo sớm)
  
- [ ] **Xác minh giá GPT-4o-mini hiện tại**
  - Truy cập: https://openai.com/api/pricing/
  - Ghi nhận giá hiện tại vào `env/pricing.json`:
    - Input: $... / 1M tokens
    - Output: $... / 1M tokens
    - Ngày xác minh: 2026-12-16
  
- [ ] **Lưu OPENAI_API_KEY vào Kaggle Secrets**
  - Copy API key từ OpenAI
  - Paste vào Kaggle Secrets với tên `OPENAI_API_KEY`

---

#### 4. Git Version Control
- [ ] **Cập nhật .gitignore**
  - Giữ ignore cho `data/raw/`, `data/parsed/`, `runs/`
  - **Quyết định:** Có muốn track 3 repo baseline không?
    - Option A: Giữ ignore (clean, dùng patches/)
    - Option B: Gỡ ignore (theo dõi trực tiếp sửa đổi)
  - Khuyến nghị: **Option A** (tạo `patches/` cho các sửa đổi)
  
- [ ] **Khởi tạo git tracking** (nếu chưa có)
  ```bash
  git init
  git add .
  git commit -m "Initial commit: Project structure and planning docs v2"
  ```
  
- [ ] **Tạo thư mục patches**
  ```bash
  mkdir -p patches/{lightad,logformer,lograg}
  ```

---

#### 5. Thư viện tài liệu tham khảo
- [ ] **Quyết định công cụ quản lý tài liệu**
  - Option A: Zotero (GUI, miễn phí, tích hợp LaTeX)
  - Option B: BibTeX thuần (file text, nhẹ)
  - Khuyến nghị: **Option B** cho dự án này
  
- [ ] **Khởi tạo file bibliography**
  - Tạo: `literature/02_papers.bib`
  - Thêm 3 bài báo gốc:
    - LightAD (ICSE 2024)
    - LogFormer (AAAI 2024)
    - LogRAG (ISSRE 2024)

---

## 🧪 KIỂM TRA HOÀN THÀNH

### Test Kaggle
```python
# Chạy trong Kaggle Notebook để kiểm tra
import torch
import os

# 1. Kiểm tra GPU
print("CUDA available:", torch.cuda.is_available())
print("GPU count:", torch.cuda.device_count())
if torch.cuda.is_available():
    for i in range(torch.cuda.device_count()):
        print(f"GPU {i}: {torch.cuda.get_device_name(i)}")
        print(f"  Memory: {torch.cuda.get_device_properties(i).total_memory / 1e9:.2f} GB")

# 2. Kiểm tra Secrets
hf_token = os.environ.get('HF_TOKEN', 'NOT_SET')
openai_key = os.environ.get('OPENAI_API_KEY', 'NOT_SET')
print(f"\nHF_TOKEN: {'✅ Set' if hf_token != 'NOT_SET' else '❌ Not set'}")
print(f"OPENAI_API_KEY: {'✅ Set' if openai_key != 'NOT_SET' else '❌ Not set'}")

# 3. Kiểm tra RAM
import psutil
ram_gb = psutil.virtual_memory().total / 1e9
print(f"\nTotal RAM: {ram_gb:.1f} GB")

# Expected output:
# - 2× Tesla T4 (16 GB each)
# - ~29 GB RAM
# - Both secrets set
```

### Test HuggingFace Access
```python
# Chạy trong Kaggle Notebook để kiểm tra
from huggingface_hub import login
import os

hf_token = os.environ.get('HF_TOKEN')
login(token=hf_token)

# Thử load model info (không download model)
from transformers import AutoConfig
config = AutoConfig.from_pretrained("mistralai/Mistral-7B-Instruct-v0.2")
print("✅ HuggingFace access working!")
print(f"Model config: {config.hidden_size} hidden size")
```

### Test OpenAI Access
```python
# Chạy trong Kaggle Notebook để kiểm tra
from openai import OpenAI
import os

client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

# Test call (chi phí ~$0.0001)
response = client.chat.completions.create(
    model="gpt-4o-mini-2024-07-18",
    messages=[{"role": "user", "content": "Say 'test'"}],
    max_tokens=5
)
print("✅ OpenAI access working!")
print(f"Response: {response.choices[0].message.content}")
print(f"Tokens: {response.usage.total_tokens}")
```

---

## 📂 CẤU TRÚC THƯ MỤC ĐÃ TẠO

```
code-papers-main/
├── common/                  # Thư viện dùng chung
├── scripts/                 # Scripts tiền xử lý & phân tích
├── runners/                 # Wrappers chuẩn hóa
├── lograg_tg/              # Module cải tiến ND4
├── notebooks/kaggle/        # Kaggle notebooks
├── env/                     # Requirements & versions
├── data/
│   ├── raw/
│   │   ├── hdfs_v1/
│   │   └── bgl/
│   ├── parsed/
│   └── splits/
├── runs/                    # Kết quả từng lần chạy
├── results/                 # Bảng tổng hợp
├── analysis/                # Báo cáo phân tích
├── literature/              # Tài liệu tham khảo
├── methodology/             # Taxonomy, RQs
├── experiments/             # Smoke test, ablation
├── reviews/                 # Biên bản họp GVHD
└── thesis/                  # Luận văn
    ├── chapters/
    ├── tables/
    └── figures/
```

---

## ✅ ACCEPTANCE CRITERIA (TASK 1.0)

- [x] Kaggle GPU T4 ×2 chạy được `nvidia-smi`
- [ ] `HF_TOKEN` đọc được từ Kaggle Secrets (không trong git)
- [ ] `OPENAI_API_KEY` đọc được từ Kaggle Secrets (không trong git)
- [x] Thư mục dự án khớp mục 2.1 của `ke_hoach_agent_executable.md`

---

## 🔐 BẢO MẬT

### ⚠️ TUYỆT ĐỐI KHÔNG làm:
- ❌ Commit API keys vào git
- ❌ Push secrets lên GitHub/GitLab
- ❌ Share keys trong code/screenshots
- ❌ Hardcode keys trong notebooks

### ✅ PHẢI làm:
- ✅ Dùng Kaggle Secrets cho keys
- ✅ Dùng `os.environ.get()` trong code
- ✅ Thêm `*.key`, `*.env` vào `.gitignore`
- ✅ Quét git history trước khi công khai: `git log -S "sk-"`

---

## 📝 GHI CHÚ

### Kaggle Quota GPU
- Miễn phí: ~30 giờ GPU/tuần
- Phiên tối đa: 12 giờ liên tục
- Cần checkpoint để chạy tiếp qua nhiều phiên
- Monitor tại: https://www.kaggle.com/settings

### OpenAI Pricing (kiểm tra lại vào ngày chạy)
- GPT-4o-mini thường: $0.15/1M input, $0.60/1M output (12/2024)
- Budget $30 đủ cho ~20M tokens
- LogRAG gọi LLM ít (1 lần/unique template)

### HuggingFace
- Mistral-7B-Instruct-v0.2: ~14 GB full precision
- 4-bit quantized: ~4.5 GB (vừa 1 T4)
- Cần accept license trước khi dùng

---

**Trạng thái:** 🟡 Đang thực hiện  
**Cập nhật:** 2026-12-16  
**Hoàn thành:** [ ] Chưa  
**Người thực hiện:** [Tên]
