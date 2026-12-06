"""Event-driven backtester for single-position BTC perp scalping with attached TP/SL."""
from .config import ExecConfig, RiskConfig
from .engine import BacktestResult, run_backtest
from .fees import FEE_SCHEMES, FeeScheme

__all__ = ["ExecConfig", "RiskConfig", "FeeScheme", "FEE_SCHEMES", "run_backtest", "BacktestResult"]
