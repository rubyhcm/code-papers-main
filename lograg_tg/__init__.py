"""LogRAG-TG (ND4): Template-Guided Retrieval via Unsupervised PPMI Co-occurrence."""

from .cooccurrence import CooccurrenceMatrix
from .template_filter import (
    TemplateGuidedKB,
    DiagnosticLabeledIndex,
    compute_contextual_relevance_at_k,
    extract_window_contexts,
)

__all__ = [
    'CooccurrenceMatrix',
    'TemplateGuidedKB',
    'DiagnosticLabeledIndex',
    'compute_contextual_relevance_at_k',
    'extract_window_contexts',
]
