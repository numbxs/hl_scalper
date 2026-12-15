import sys
from pathlib import Path

import pandas as pd

from hl_scalper.venues.nobitex.costs import TIER_FLOORS_RIALS, default_costs, fee_rates, tier_costs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_vip2_fee_rates_match_public_schedule():
    # https://nobitex.ir/pricing/ and GET /v2/options tradingFees, checked 2026-12-15
    assert TIER_FLOORS_RIALS["VIP2"] == 3_000_000_000  # 300M toman
    assert fee_rates("BTCIRT", TIER_FLOORS_RIALS["VIP2"]) == (0.0015, 0.0019)
    assert fee_rates("BTCUSDT", TIER_FLOORS_RIALS["VIP2"]) == (0.0009, 0.0011)


def test_tier_costs_base_equals_default_and_vip2_only_changes_fees():
    for m in ("BTCIRT", "BTCUSDT"):
        assert tier_costs(m, 2.0) == default_costs(m, 2.0)
        v, b = tier_costs(m, 2.0, "VIP2"), default_costs(m, 2.0)
        assert v.maker < b.maker and v.taker <= b.taker
        assert (v.half_spread, v.slippage, v.stop_slippage, v.margin_daily, v.pool_share_per_day) == \
            (b.half_spread, b.slippage, b.stop_slippage, b.margin_daily, b.pool_share_per_day)
        assert v.stressed(1.5).taker == v.taker * 1.5


def test_n5_labels_and_strict_folds():
    import run_n5 as R
    assert R.label("base", "taker") == "nobitex_taker"
    assert R.label("VIP2", "maker") == "nobitex_vip2_maker"
    m = {"fold_rows": [{"total_r": 1.0, "trades": 1}, {"total_r": 0.0, "trades": 0}, {"total_r": -1.0, "trades": 2},
                       {"total_r": 0.5, "trades": 1}]}
    assert R.strict_folds(m) == 0.5
    assert R.strict_folds({"fold_rows": []}) == 0.0


def test_n5_side_trials_include_vip2_rows_of_same_side(tmp_path, monkeypatch):
    import run_n5 as R
    idx = tmp_path / "index.csv"
    pd.DataFrame({
        "experiment": ["a", "b", "c", "d"],
        "variant": ["x", "x", "x", "x"],
        "fee_model": ["nobitex_taker", "nobitex_vip2_taker", "nobitex_maker", "hl_taker"],
        "t_stat": [2.0, 4.0, 1.0, 1.0],
        "trades": [100, 100, 100, 100],
    }).to_csv(idx, index=False)
    monkeypatch.setattr(R, "INDEX", idx)
    s = R.side_trials("nobitex_vip2_taker")
    assert len(s) == 2 and set(s.round(3)) == {0.2, 0.4}
