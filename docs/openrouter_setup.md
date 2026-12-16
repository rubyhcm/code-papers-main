# OpenRouter Setup Guide

## 🎯 Tại sao dùng OpenRouter?

**Ưu điểm:**
- ✅ **Free models:** Nhiều model mạnh miễn phí (Gemini Flash 1.5, Llama 3.1 8B, Mistral 7B)
- ✅ **API tương thích OpenAI:** Dùng code như OpenAI, chỉ đổi base_url
- ✅ **Context window lớn:** Gemini Flash 1.5 có 1M tokens (tốt cho log dài)
- ✅ **Testing không tốn tiền:** Test đầy đủ trước khi dùng paid models

**So sánh:**
| Provider | Free Models | Paid Model Price | Context Window |
|----------|-------------|------------------|----------------|
| OpenAI | ❌ Không | $0.15/$0.60 per 1M | 128K |
| OpenRouter | ✅ Nhiều | $0.15/$0.60 per 1M | Lên đến 1M |

---

## 📝 Setup (5 phút)

### Bước 1: Tạo tài khoản OpenRouter
1. Truy cập: https://openrouter.ai/
2. Click **Sign In** → Chọn Google/GitHub hoặc Email
3. Xác nhận email (nếu dùng email)

### Bước 2: Tạo API Key
1. Vào: https://openrouter.ai/settings/keys
2. Click **Create Key**
3. Đặt tên: `LogAD-Thesis-Testing`
4. **Giới hạn credits (tùy chọn):** Để trống nếu chỉ dùng free models
5. Click **Create** → Copy key ngay (chỉ hiện 1 lần!)

### Bước 3: Lưu vào Kaggle Secrets
1. Vào Kaggle Settings: https://www.kaggle.com/settings
2. Scroll xuống **Secrets** → Click **Add a new secret**
3. Name: `OPENROUTER_API_KEY`
4. Value: Paste API key vừa copy
5. Click **Add**

### Bước 4: Enable trong Kaggle Notebook
1. Mở notebook
2. Góc phải → **Add-ons**
3. Bật **Internet**: ON
4. Bật **Secrets**: ON
5. Chọn: ☑️ `OPENROUTER_API_KEY`

---

## 🧪 Test

Chạy script: `notebooks/kaggle/test_openrouter.py`

Script sẽ test 3 free models:
- **Gemini Flash 1.5** (1M context)
- **Llama 3.1 8B** (128K context)
- **Mistral 7B** (32K context)

**Kết quả mong đợi:**
```
🎉 ALL TESTS PASSED!
✅ OpenRouter free models ready to use
💰 Total cost: $0.00
```

---

## 💡 Dùng trong code

```python
from openai import OpenAI
from kaggle_secrets import UserSecretsClient

# Get API key
user_secrets = UserSecretsClient()
openrouter_key = user_secrets.get_secret("OPENROUTER_API_KEY")

# Initialize client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=openrouter_key,
)

# Call API (giống OpenAI)
response = client.chat.completions.create(
    model="google/gemini-flash-1.5",  # Free model
    messages=[
        {"role": "user", "content": "Your prompt here"}
    ],
    max_tokens=1000
)

print(response.choices[0].message.content)
```

---

## 🎓 Recommendation cho Luận văn

### Free Models hiện tại (Dec 2026)

**Top 3 cho LogRAG:**

1. **nvidia/nemotron-3-ultra-550b-a55b:free** ⭐ RECOMMENDED
   - 55B active / 550B total MoE
   - Context: 1M tokens
   - Hybrid Transformer-Mamba architecture
   - Best for: Complex reasoning, long logs

2. **nvidia/nemotron-3.5-super-vl:free**
   - 12B active / 120B MoE
   - Context: 1M tokens
   - Multimodal (text + image + video)
   - Best for: If you need vision understanding

3. **google/gemma-4-26b-a4b-it:free**
   - 3.8B active / 25.2B MoE
   - Context: 256K tokens
   - Function calling support
   - Best for: General testing, faster responses

**Auto-router:**
- Use `openrouter/free` - OpenRouter picks best free model automatically

---

### Phase 1: Testing (Tháng 1-2)
Dùng **OpenRouter free models** để:
- Test pipeline LogRAG
- Debug code
- Smoke test với dataset nhỏ

**Model đề xuất:** `google/gemini-flash-1.5`
- Context 1M tokens → xử lý được log dài
- Free → không lo ngại chi phí
- Performance tốt

### Phase 2: Ablation (Tháng 3-5)
Chuyển sang **OpenRouter paid** hoặc **OpenAI** cho reproducibility:
- `openai/gpt-4o-mini` qua OpenRouter
- Hoặc OpenAI direct

### Phase 3: Production Run (Tháng 5-6)
Dùng **OpenAI GPT-4o-mini** cho official results:
- Giá rõ ràng, stable
- Dễ cite trong paper
- Reproducible

---

## 📊 So sánh chi phí

**Giả định:** LogRAG xử lý 100 unique templates, mỗi template ~2K tokens

| Scenario | Model | Input Tokens | Output Tokens | Cost |
|----------|-------|--------------|---------------|------|
| Testing (100 runs) | Gemini Flash Free | 200K | 50K | **$0.00** |
| Ablation (1000 runs) | GPT-4o-mini | 2M | 500K | **$0.60** |
| Production (5000 runs) | GPT-4o-mini | 10M | 2.5M | **$3.00** |

**Total estimated:** ~$5-10 (rất xa dưới budget $30)

---

## ⚠️ Lưu ý

1. **Free models có rate limit:** Nếu gặp lỗi 429, chờ vài giây rồi retry
2. **Response time:** Free models có thể chậm hơn paid ~2-5s
3. **Availability:** Free models thỉnh thoảng bảo trì, nên có backup plan
4. **Trích dẫn trong luận văn:** Ghi rõ đã test với free models, official results dùng paid

---

## 🔗 Resources

- OpenRouter Homepage: https://openrouter.ai/
- API Docs: https://openrouter.ai/docs
- Model List: https://openrouter.ai/models
- Pricing: https://openrouter.ai/models?order=price-ascending

---

**Updated:** 2026-12-16  
**Status:** Ready for testing
