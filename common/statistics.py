"""
Statistical analysis functions for comparing anomaly detection methods.

Implements tests recommended by ACM SIGSOFT empirical standards:
- Mann-Whitney U test (non-parametric comparison)
- Holm-Bonferroni correction (multiple comparison correction)
- Vargha-Delaney A12 effect size (magnitude of difference)
- Bootstrap confidence intervals (95% CI for metrics)

Usage:
    from common.statistics import mannwhitneyu_test, holm_correction, vargha_delaney_a12, bootstrap_ci
    
    # Compare two methods
    result = mannwhitneyu_test(method1_scores, method2_scores)
    print(f"p-value: {result['p_value']}, significant: {result['significant']}")
    
    # Effect size
    a12 = vargha_delaney_a12(method1_scores, method2_scores)
    print(f"A12: {a12:.3f}")  # 0.5 = no difference, >0.5 = method1 better
"""

from typing import List, Dict, Tuple
import numpy as np
from scipy import stats


def mannwhitneyu_test(sample1: np.ndarray, sample2: np.ndarray, 
                     alpha: float = 0.05, alternative: str = 'two-sided') -> Dict:
    """
    Perform Mann-Whitney U test (non-parametric).
    
    Tests whether two independent samples have different distributions.
    Does not assume normality, suitable for small samples (n=5 seeds typical).
    
    Args:
        sample1: First sample (e.g., F1 scores from method 1)
        sample2: Second sample (e.g., F1 scores from method 2)
        alpha: Significance level (default: 0.05)
        alternative: 'two-sided', 'less', or 'greater'
        
    Returns:
        Dict with:
        - statistic: U statistic
        - p_value: Two-sided p-value
        - significant: Whether difference is significant at alpha level
        - alpha: Significance level used
        
    Example:
        >>> method1_f1 = np.array([0.95, 0.96, 0.94, 0.97, 0.95])
        >>> method2_f1 = np.array([0.85, 0.87, 0.86, 0.88, 0.85])
        >>> result = mannwhitneyu_test(method1_f1, method2_f1)
        >>> print(f"Significant: {result['significant']}")
    """
    sample1 = np.asarray(sample1)
    sample2 = np.asarray(sample2)
    
    # Perform Mann-Whitney U test
    statistic, p_value = stats.mannwhitneyu(
        sample1, sample2, 
        alternative=alternative
    )
    
    return {
        'statistic': float(statistic),
        'p_value': float(p_value),
        'significant': p_value < alpha,
        'alpha': alpha
    }


def holm_correction(p_values: List[float], alpha: float = 0.05) -> Dict:
    """
    Apply Holm-Bonferroni correction for multiple comparisons.
    
    More powerful than Bonferroni while controlling family-wise error rate.
    Use when comparing multiple methods (e.g., 3 methods = 3 pairwise comparisons).
    
    Args:
        p_values: List of p-values from multiple tests
        alpha: Family-wise error rate (default: 0.05)
        
    Returns:
        Dict with:
        - corrected_alpha: List of corrected alpha thresholds
        - significant: List of booleans indicating significance
        - rejected: Number of rejected null hypotheses
        - method: 'holm'
        
    Example:
        >>> p_vals = [0.001, 0.02, 0.08]  # 3 pairwise comparisons
        >>> result = holm_correction(p_vals)
        >>> print(result['significant'])  # [True, True, False]
    """
    p_values = np.asarray(p_values)
    n = len(p_values)
    
    # Sort p-values and track original indices
    sorted_indices = np.argsort(p_values)
    sorted_p = p_values[sorted_indices]
    
    # Holm correction: alpha / (n - i + 1) for i-th smallest p-value
    corrected_alpha = np.array([alpha / (n - i) for i in range(n)])
    
    # Test each p-value against corrected threshold
    # Stop at first non-significant result (sequential testing)
    significant_sorted = np.zeros(n, dtype=bool)
    for i in range(n):
        if sorted_p[i] <= corrected_alpha[i]:
            significant_sorted[i] = True
        else:
            break  # Holm: stop at first non-rejection
    
    # Restore original order
    significant = np.zeros(n, dtype=bool)
    corrected_alpha_original = np.zeros(n)
    for i, idx in enumerate(sorted_indices):
        significant[idx] = significant_sorted[i]
        corrected_alpha_original[idx] = corrected_alpha[i]
    
    return {
        'corrected_alpha': corrected_alpha_original.tolist(),
        'significant': significant.tolist(),
        'rejected': int(np.sum(significant)),
        'method': 'holm'
    }


def vargha_delaney_a12(sample1: np.ndarray, sample2: np.ndarray) -> float:
    """
    Compute Vargha-Delaney A12 effect size.
    
    Non-parametric effect size measure. Probability that a random value from
    sample1 is greater than a random value from sample2.
    
    Interpretation:
    - A12 = 0.5: No difference
    - A12 > 0.5: sample1 tends to be larger (better if higher is better)
    - A12 < 0.5: sample2 tends to be larger
    - |A12 - 0.5| < 0.06: negligible effect
    - 0.06 <= |A12 - 0.5| < 0.14: small effect
    - 0.14 <= |A12 - 0.5| < 0.21: medium effect
    - |A12 - 0.5| >= 0.21: large effect
    
    Args:
        sample1: First sample
        sample2: Second sample
        
    Returns:
        A12 value (0 to 1)
        
    Example:
        >>> method1 = np.array([0.95, 0.96, 0.94, 0.97, 0.95])
        >>> method2 = np.array([0.85, 0.87, 0.86, 0.88, 0.85])
        >>> a12 = vargha_delaney_a12(method1, method2)
        >>> print(f"A12: {a12:.3f}")  # ~1.0 (method1 always better)
    """
    sample1 = np.asarray(sample1)
    sample2 = np.asarray(sample2)
    
    n1 = len(sample1)
    n2 = len(sample2)
    
    # Count pairs where sample1 > sample2
    more = 0
    for x1 in sample1:
        for x2 in sample2:
            if x1 > x2:
                more += 1
            elif x1 == x2:
                more += 0.5  # Ties count as 0.5
    
    # A12 = #(x1 > x2) / (n1 * n2)
    a12 = more / (n1 * n2)
    
    return float(a12)


def bootstrap_ci(data: np.ndarray, 
                n_bootstrap: int = 10000,
                confidence: float = 0.95,
                statistic_fn=np.mean) -> Dict:
    """
    Compute bootstrap confidence interval for a statistic.
    
    Uses percentile method for CI estimation. Useful when distribution
    is unknown or sample size is small.
    
    Args:
        data: Original sample
        n_bootstrap: Number of bootstrap samples (default: 10000)
        confidence: Confidence level (default: 0.95)
        statistic_fn: Function to compute statistic (default: mean)
        
    Returns:
        Dict with:
        - estimate: Point estimate on original data
        - ci_lower: Lower bound of CI
        - ci_upper: Upper bound of CI
        - confidence: Confidence level
        - n_bootstrap: Number of bootstrap samples used
        
    Example:
        >>> f1_scores = np.array([0.95, 0.96, 0.94, 0.97, 0.95])
        >>> ci = bootstrap_ci(f1_scores, n_bootstrap=10000)
        >>> print(f"Mean F1: {ci['estimate']:.3f} [{ci['ci_lower']:.3f}, {ci['ci_upper']:.3f}]")
    """
    data = np.asarray(data)
    n = len(data)
    
    # Compute point estimate
    estimate = statistic_fn(data)
    
    # Bootstrap resampling
    rng = np.random.default_rng(seed=42)  # Reproducible
    bootstrap_stats = np.zeros(n_bootstrap)
    
    for i in range(n_bootstrap):
        # Resample with replacement
        resample = rng.choice(data, size=n, replace=True)
        bootstrap_stats[i] = statistic_fn(resample)
    
    # Percentile method for CI
    alpha = 1 - confidence
    ci_lower = np.percentile(bootstrap_stats, 100 * alpha / 2)
    ci_upper = np.percentile(bootstrap_stats, 100 * (1 - alpha / 2))
    
    return {
        'estimate': float(estimate),
        'ci_lower': float(ci_lower),
        'ci_upper': float(ci_upper),
        'confidence': confidence,
        'n_bootstrap': n_bootstrap
    }


def effect_size_interpretation(a12: float) -> str:
    """
    Interpret Vargha-Delaney A12 effect size.
    
    Args:
        a12: A12 value
        
    Returns:
        String interpretation
    """
    diff = abs(a12 - 0.5)
    
    if diff < 0.06:
        return "negligible"
    elif diff < 0.14:
        return "small"
    elif diff < 0.21:
        return "medium"
    else:
        return "large"


if __name__ == '__main__':
    # Example usage
    print("=== Statistical Analysis Functions ===\n")
    
    # Mock data: 5 seeds for 2 methods
    method1_f1 = np.array([0.95, 0.96, 0.94, 0.97, 0.95])  # Better method
    method2_f1 = np.array([0.85, 0.87, 0.86, 0.88, 0.85])  # Worse method
    
    print("1. Mann-Whitney U Test")
    result = mannwhitneyu_test(method1_f1, method2_f1)
    print(f"   U statistic: {result['statistic']:.2f}")
    print(f"   p-value: {result['p_value']:.4f}")
    print(f"   Significant at α=0.05: {result['significant']}")
    
    print("\n2. Vargha-Delaney A12 Effect Size")
    a12 = vargha_delaney_a12(method1_f1, method2_f1)
    interpretation = effect_size_interpretation(a12)
    print(f"   A12: {a12:.3f}")
    print(f"   Interpretation: {interpretation}")
    print(f"   (0.5=no difference, 1.0=method1 always better)")
    
    print("\n3. Bootstrap 95% CI")
    ci = bootstrap_ci(method1_f1, n_bootstrap=10000)
    print(f"   Mean: {ci['estimate']:.4f}")
    print(f"   95% CI: [{ci['ci_lower']:.4f}, {ci['ci_upper']:.4f}]")
    
    print("\n4. Holm Correction (3 comparisons)")
    # Example: comparing 3 methods pairwise
    p_values = [0.001, 0.02, 0.08]
    holm = holm_correction(p_values)
    print(f"   Original p-values: {p_values}")
    print(f"   Corrected alpha: {[f'{a:.4f}' for a in holm['corrected_alpha']]}")
    print(f"   Significant: {holm['significant']}")
    print(f"   Rejected hypotheses: {holm['rejected']}/3")
