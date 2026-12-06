"""Signal generators. Every generator is causal: the value at bar t uses data up to t's close."""
from .strategies import STRATEGIES, Strategy

__all__ = ["STRATEGIES", "Strategy"]
