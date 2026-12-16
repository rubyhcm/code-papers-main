"""
Test OpenRouter API with free models
Chạy test này trước để xác nhận OpenRouter hoạt động
Chi phí: $0 (dùng free models)
"""

print("="*60)
print("OpenRouter Free Models Test")
print("="*60)

from openai import OpenAI
from kaggle_secrets import UserSecretsClient

# Get API key from Kaggle Secrets
print("\n🔑 Getting OpenRouter API key from Kaggle Secrets...")
user_secrets = UserSecretsClient()

try:
    openrouter_key = user_secrets.get_secret("OPENROUTER_API_KEY")
    print(f"✅ OPENROUTER_API_KEY loaded ({len(openrouter_key)} chars)")
except Exception as e:
    print(f"❌ Error: {str(e)}")
    print("\n⚠️  Hướng dẫn setup:")
    print("1. Tạo account tại: https://openrouter.ai/")
    print("2. Tạo API key tại: https://openrouter.ai/settings/keys")
    print("3. Thêm vào Kaggle Secrets với tên: OPENROUTER_API_KEY")
    print("4. Bật Secrets trong notebook settings")
    exit(1)

# Initialize OpenRouter client (OpenAI-compatible API)
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=openrouter_key,
)

# Test với các free models (updated Dec 2026)
free_models = [
    {
        "id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "name": "Nemotron 3 Ultra",
        "note": "55B active/550B total MoE, 1M context, best for reasoning"
    },
    {
        "id": "nvidia/nemotron-3.5-super-vl:free",
        "name": "Nemotron 3.5 Super VL",
        "note": "12B active/120B MoE, multimodal (text+image+video), 1M context"
    },
    {
        "id": "google/gemma-4-26b-a4b-it:free",
        "name": "Gemma 4 26B",
        "note": "3.8B active/25.2B MoE, multimodal, 256K context"
    },
    {
        "id": "liquid/lfm-3-1.7b:free",
        "name": "LFM3 1.7B",
        "note": "1.7B params, 256K context, good for simple tasks"
    },
]

print("\n" + "="*60)
print("Testing Free Models")
print("="*60)

results = []

for model_info in free_models:
    model_id = model_info["id"]
    print(f"\n📝 Testing: {model_info['name']}")
    print(f"   ID: {model_id}")
    print(f"   Note: {model_info['note']}")
    
    try:
        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {
                    "role": "user",
                    "content": "Say 'test' and nothing else"
                }
            ],
            max_tokens=10,
            temperature=0.0
        )
        
        output = response.choices[0].message.content
        tokens = response.usage.total_tokens
        
        print(f"   ✅ Response: {output}")
        print(f"   📊 Tokens: {tokens} (prompt: {response.usage.prompt_tokens}, completion: {response.usage.completion_tokens})")
        
        results.append({
            "model": model_info['name'],
            "status": "✅ Pass",
            "tokens": tokens
        })
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        results.append({
            "model": model_info['name'],
            "status": f"❌ Fail: {str(e)[:50]}",
            "tokens": 0
        })

# Summary
print("\n" + "="*60)
print("SUMMARY")
print("="*60)

pass_count = sum(1 for r in results if "✅" in r["status"])
total_count = len(results)

print(f"\nTests passed: {pass_count}/{total_count}")
print("\nDetailed results:")
for r in results:
    print(f"  {r['status']:<50} {r['model']}")

if pass_count == total_count:
    print("\n🎉 ALL TESTS PASSED!")
    print("✅ OpenRouter free models ready to use")
    print("\n📋 Recommendation for LogRAG testing:")
    print("   - Use 'nvidia/nemotron-3-ultra-550b-a55b:free' for reasoning (1M context)")
    print("   - Use 'nvidia/nemotron-3.5-super-vl:free' for multimodal tasks")
    print("   - Use 'google/gemma-4-26b-a4b-it:free' for general testing (256K context)")
    print("   - Or use 'openrouter/free' to auto-select best available free model")
else:
    print("\n⚠️  Some tests failed. Check errors above.")

print("\n💰 Total cost: $0.00 (all free models)")
print("="*60)
