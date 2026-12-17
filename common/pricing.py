"""
API pricing calculator for LLM inference costs.

Calculates USD costs based on token usage following OpenAI's pricing model
(separate rates for input/output tokens).

Usage:
    from common.pricing import calculate_cost, load_pricing
    
    pricing = load_pricing()
    cost = calculate_cost(
        model="gpt-4o-mini-2024-07-18",
        prompt_tokens=1000,
        completion_tokens=500,
        pricing_config=pricing
    )
"""

import json
from pathlib import Path
from typing import Dict, Optional


def load_pricing(pricing_file: Optional[str] = None) -> Dict:
    """
    Load pricing configuration from JSON file.
    
    Args:
        pricing_file: Path to pricing.json. If None, uses env/pricing.json
        
    Returns:
        Dictionary with pricing configuration
        
    Raises:
        FileNotFoundError: If pricing file doesn't exist
        json.JSONDecodeError: If pricing file is invalid JSON
    """
    if pricing_file is None:
        # Default to env/pricing.json relative to this file
        pricing_file = Path(__file__).parent.parent / "env" / "pricing.json"
    
    with open(pricing_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def calculate_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    pricing_config: Optional[Dict] = None
) -> float:
    """
    Calculate API cost in USD for given token usage.
    
    Args:
        model: Model identifier (e.g., "gpt-4o-mini-2024-07-18")
        prompt_tokens: Number of input/prompt tokens
        completion_tokens: Number of output/completion tokens
        pricing_config: Pricing configuration dict. If None, loads from env/pricing.json
        
    Returns:
        Total cost in USD (rounded to 6 decimal places)
        
    Raises:
        KeyError: If model not found in pricing config
        ValueError: If token counts are negative
        
    Example:
        >>> pricing = load_pricing()
        >>> cost = calculate_cost("gpt-4o-mini-2024-07-18", 1000, 500, pricing)
        >>> print(f"${cost:.4f}")
        $0.0004  # (1000 * $0.15/1M + 500 * $0.60/1M)
    """
    if prompt_tokens < 0 or completion_tokens < 0:
        raise ValueError("Token counts must be non-negative")
    
    if pricing_config is None:
        pricing_config = load_pricing()
    
    # Look up model pricing
    if model not in pricing_config.get('models', {}):
        raise KeyError(f"Model '{model}' not found in pricing config")
    
    model_pricing = pricing_config['models'][model]
    input_rate = model_pricing['input_per_1m_tokens']
    output_rate = model_pricing['output_per_1m_tokens']
    
    # Calculate cost (rates are per 1M tokens)
    input_cost = (prompt_tokens / 1_000_000) * input_rate
    output_cost = (completion_tokens / 1_000_000) * output_rate
    total_cost = input_cost + output_cost
    
    return round(total_cost, 6)


def estimate_total_cost(
    model: str,
    n_samples: int,
    avg_prompt_tokens: float,
    avg_completion_tokens: float,
    pricing_config: Optional[Dict] = None
) -> Dict[str, float]:
    """
    Estimate total cost for a batch of inferences.
    
    Args:
        model: Model identifier
        n_samples: Number of samples/inferences
        avg_prompt_tokens: Average prompt tokens per sample
        avg_completion_tokens: Average completion tokens per sample
        pricing_config: Pricing configuration dict
        
    Returns:
        Dictionary with cost breakdown:
        - 'per_sample_usd': Cost per sample
        - 'total_usd': Total cost for all samples
        - 'input_usd': Total input cost
        - 'output_usd': Total output cost
        
    Example:
        >>> pricing = load_pricing()
        >>> cost = estimate_total_cost("gpt-4o-mini-2024-07-18", 10000, 500, 200, pricing)
        >>> print(f"Total: ${cost['total_usd']:.2f}")
        Total: $1.95  # For 10k samples with avg 500 input, 200 output tokens
    """
    if pricing_config is None:
        pricing_config = load_pricing()
    
    model_pricing = pricing_config['models'][model]
    input_rate = model_pricing['input_per_1m_tokens']
    output_rate = model_pricing['output_per_1m_tokens']
    
    # Calculate costs
    total_input_tokens = n_samples * avg_prompt_tokens
    total_output_tokens = n_samples * avg_completion_tokens
    
    input_cost = (total_input_tokens / 1_000_000) * input_rate
    output_cost = (total_output_tokens / 1_000_000) * output_rate
    total_cost = input_cost + output_cost
    per_sample_cost = total_cost / n_samples if n_samples > 0 else 0
    
    return {
        'per_sample_usd': round(per_sample_cost, 6),
        'total_usd': round(total_cost, 2),
        'input_usd': round(input_cost, 2),
        'output_usd': round(output_cost, 2)
    }


if __name__ == '__main__':
    # Test pricing calculations
    pricing = load_pricing()
    
    print("=== Pricing Configuration ===")
    print(f"Last updated: {pricing['pricing_date']}")
    print(f"\nGPT-4o-mini rates:")
    model_config = pricing['models']['gpt-4o-mini-2024-07-18']
    print(f"  Input:  ${model_config['input_per_1m_tokens']}/1M tokens")
    print(f"  Output: ${model_config['output_per_1m_tokens']}/1M tokens")
    
    print("\n=== Single Inference Example ===")
    cost = calculate_cost("gpt-4o-mini-2024-07-18", 1000, 500, pricing)
    print(f"1000 input + 500 output tokens = ${cost:.6f}")
    
    print("\n=== Batch Estimation (40 runs × 57,507 test samples) ===")
    # LogRAG test set: 57,507 samples per dataset
    batch_cost = estimate_total_cost(
        "gpt-4o-mini-2024-07-18",
        n_samples=40 * 57_507,  # 40 runs × test size
        avg_prompt_tokens=600,   # Typical LogRAG prompt
        avg_completion_tokens=100,  # Typical JSON response
        pricing_config=pricing
    )
    print(f"Per sample: ${batch_cost['per_sample_usd']:.6f}")
    print(f"Total cost: ${batch_cost['total_usd']:.2f}")
    print(f"  Input:  ${batch_cost['input_usd']:.2f}")
    print(f"  Output: ${batch_cost['output_usd']:.2f}")
