"""
TASK 1.0 Verification Tests
Run these tests in Kaggle Notebook to verify setup
"""

print("="*60)
print("TEST 1: GPU and Secrets Check")
print("="*60)

import torch
from kaggle_secrets import UserSecretsClient

# GPU check
print("\n🔍 GPU Information:")
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU count: {torch.cuda.device_count()}")

if torch.cuda.is_available():
    for i in range(torch.cuda.device_count()):
        print(f"\nGPU {i}: {torch.cuda.get_device_name(i)}")
        props = torch.cuda.get_device_properties(i)
        print(f"  Memory: {props.total_memory / 1e9:.2f} GB")
        print(f"  Compute Capability: {props.major}.{props.minor}")
else:
    print("❌ CUDA not available!")

# Secrets check using Kaggle Secrets API
print("\n🔑 Secrets Check:")
user_secrets = UserSecretsClient()

try:
    hf_token = user_secrets.get_secret("HF_TOKEN")
    hf_ok = len(hf_token) > 20
    print(f"HF_TOKEN: ✅ Set ({len(hf_token)} chars)")
except Exception as e:
    hf_ok = False
    hf_token = None
    print(f"HF_TOKEN: ❌ Not set or invalid - {str(e)}")

try:
    openai_key = user_secrets.get_secret("OPENAI_API_KEY")
    openai_ok = openai_key.startswith('sk-')
    print(f"OPENAI_API_KEY: ✅ Set (starts with 'sk-')")
except Exception as e:
    openai_ok = False
    openai_key = None
    print(f"OPENAI_API_KEY: ❌ Not set or invalid - {str(e)}")

# RAM check
import psutil
ram_gb = psutil.virtual_memory().total / 1e9
print(f"\n💾 Total RAM: {ram_gb:.1f} GB")

# Summary
print("\n" + "="*60)
test1_pass = (
    torch.cuda.is_available() and 
    torch.cuda.device_count() >= 2 and
    hf_ok and openai_ok and
    ram_gb >= 25
)
print(f"TEST 1: {'✅ PASS' if test1_pass else '❌ FAIL'}")
print("="*60)

# ============================================================

print("\n" + "="*60)
print("TEST 2: HuggingFace Access")
print("="*60)

try:
    from huggingface_hub import login
    from transformers import AutoConfig
    from kaggle_secrets import UserSecretsClient
    
    # Get token from Kaggle Secrets
    user_secrets = UserSecretsClient()
    hf_token = user_secrets.get_secret("HF_TOKEN")
    
    login(token=hf_token)
    print("✅ HuggingFace login successful")
    
    # Load model config (không download model)
    print("\n🔍 Testing Mistral-7B access...")
    config = AutoConfig.from_pretrained("mistralai/Mistral-7B-Instruct-v0.2")
    print(f"✅ Mistral-7B-Instruct-v0.2 accessible")
    print(f"   Hidden size: {config.hidden_size}")
    print(f"   Num layers: {config.num_hidden_layers}")
    print(f"   Vocab size: {config.vocab_size}")
    
    test2_pass = True
    print("\n" + "="*60)
    print("TEST 2: ✅ PASS")
    print("="*60)
    
except Exception as e:
    test2_pass = False
    print(f"\n❌ Error: {str(e)}")
    print("\n" + "="*60)
    print("TEST 2: ❌ FAIL")
    print("="*60)

# ============================================================

print("\n" + "="*60)
print("TEST 3: LLM API Access (OpenAI or OpenRouter)")
print("="*60)

from openai import OpenAI
from kaggle_secrets import UserSecretsClient

user_secrets = UserSecretsClient()

# Try OpenRouter first (free models), fallback to OpenAI
test3_pass = False
llm_provider = None

# Option 1: OpenRouter (recommended for testing)
print("\n🔍 Trying OpenRouter (free models)...")
try:
    openrouter_key = user_secrets.get_secret("OPENROUTER_API_KEY")
    
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=openrouter_key,
    )
    
    print("✅ OPENROUTER_API_KEY found")
    print("⚠️  Testing with free model (cost: $0.00)...")
    
    response = client.chat.completions.create(
        model="nvidia/nemotron-3-ultra-550b-a55b:free",  # Free model, 1M context
        messages=[{"role": "user", "content": "Say 'test'"}],
        max_tokens=5,
        temperature=0.0
    )
    
    print(f"✅ OpenRouter API working!")
    print(f"   Model: nvidia/nemotron-3-ultra-550b-a55b:free (FREE)")
    print(f"   Response: {response.choices[0].message.content}")
    print(f"   Tokens: {response.usage.total_tokens}")
    print(f"   Cost: $0.00")
    
    test3_pass = True
    llm_provider = "OpenRouter"
    
except Exception as e:
    print(f"❌ OpenRouter not available: {str(e)}")
    print("   Falling back to OpenAI...")

# Option 2: OpenAI (if OpenRouter not available)
if not test3_pass:
    print("\n🔍 Trying OpenAI...")
    try:
        openai_key = user_secrets.get_secret("OPENAI_API_KEY")
        
        client = OpenAI(api_key=openai_key)
        
        print("✅ OPENAI_API_KEY found")
        print("⚠️  Testing with GPT-4o-mini (cost: ~$0.0001)...")
        
        response = client.chat.completions.create(
            model="gpt-4o-mini-2024-07-18",
            messages=[{"role": "user", "content": "Say 'test'"}],
            max_tokens=5
        )
        
        print(f"✅ OpenAI API working!")
        print(f"   Model: {response.model}")
        print(f"   Response: {response.choices[0].message.content}")
        print(f"   Tokens: {response.usage.total_tokens}")
        
        # Estimate cost
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens
        cost = (input_tokens * 0.150 / 1_000_000) + (output_tokens * 0.600 / 1_000_000)
        print(f"   Estimated cost: ${cost:.6f}")
        
        test3_pass = True
        llm_provider = "OpenAI"
        
    except Exception as e:
        print(f"❌ OpenAI error: {str(e)}")

if not test3_pass:
    print("\n❌ No LLM API available!")
    print("\n⚠️  Setup at least one:")
    print("   Option A (Recommended): OpenRouter → docs/openrouter_setup.md")
    print("   Option B: OpenAI → docs/setup_checklist.md")

print("\n" + "="*60)
if test3_pass:
    print(f"TEST 3: ✅ PASS ({llm_provider})")
else:
    print("TEST 3: ❌ FAIL")
print("="*60)

# ============================================================

print("\n" + "="*60)
print("FINAL SUMMARY")
print("="*60)

all_pass = test1_pass and test2_pass and test3_pass

print(f"\nTest 1 (GPU + Secrets): {'✅ PASS' if test1_pass else '❌ FAIL'}")
print(f"Test 2 (HuggingFace):   {'✅ PASS' if test2_pass else '❌ FAIL'}")
print(f"Test 3 (LLM API):       {'✅ PASS' if test3_pass else '❌ FAIL'}")

print("\n" + "="*60)
if all_pass:
    print("🎉 ALL TESTS PASSED!")
    print("✅ TASK 1.0 ACCEPTANCE CRITERIA MET")
    print(f"\n📋 LLM Provider: {llm_provider}")
    if llm_provider == "OpenRouter":
        print("   💡 Tip: Free models perfect for testing. See docs/openrouter_setup.md")
    print("\n📋 Next: Proceed to TASK 1.1")
else:
    print("❌ SOME TESTS FAILED")
    print("⚠️  Please review errors above and fix issues")
print("="*60)
