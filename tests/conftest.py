import numpy as np
import pandas as pd
import pytest


def make_bars(rows, start="2026-01-05 00:00"):
    """rows: list of (open, high, low, close); volume constant."""
    idx = pd.date_range(start, periods=len(rows), freq="1min", tz="UTC", name="time")
    a = np.array(rows, dtype=float)
    return pd.DataFrame({"open": a[:, 0], "high": a[:, 1], "low": a[:, 2], "close": a[:, 3],
                         "volume": 10.0, "taker_buy_volume": 5.0, "trades": 100.0}, index=idx)


def make_signals(df, at: dict, sl=0.005):
    sig = pd.DataFrame({"signal": 0, "sl_pct": sl}, index=df.index)
    for i, s in at.items():
        sig.iloc[i, 0] = s
    return sig


@pytest.fixture
def flat_bars():
    return make_bars([(100_000, 100_010, 99_990, 100_000)] * 50)
