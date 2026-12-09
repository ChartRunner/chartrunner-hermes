import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chartrunner_plugin.price_check import Price, verdict  # noqa: E402

SRC = "coingecko/onchain/simple/token_price"
SOL = Price(usd=200.0, source=SRC, last_trade_age_s=10)
TOK = Price(usd=0.5, source=SRC, last_trade_age_s=20)  # 1 SOL = 400 TOK


def run(offered, reserve=10_000_000.0, p_in=SOL, p_out=TOK):
    return verdict(amount_in=1, offered_out=offered, price_in=p_in, price_out=p_out, reserve_usd=reserve)


class PriceCheck(unittest.TestCase):
    def test_ok_at_market(self):
        assert run(400)["verdict"] == "ok"

    def test_warn_and_block_at_thresholds(self):
        assert run(396)["verdict"] == "warn"   # -1 %
        assert run(388)["verdict"] == "block"  # -3 %
        assert run(397)["verdict"] == "ok"     # -0.75 %

    def test_missing_price_is_unknown_never_ok(self):
        r = run(400, p_out=Price(usd=None, source=SRC, last_trade_age_s=5))
        assert r["verdict"] == "unknown"

    def test_stale_trade_is_unknown(self):
        r = run(400, p_in=Price(usd=200.0, source=SRC, last_trade_age_s=7 * 3600))
        assert r["verdict"] == "unknown"

    def test_thin_pool_blocks(self):
        assert run(400, reserve=3_000.0)["verdict"] == "block"

    def test_never_claims_to_trade(self):
        assert "never trades" in run(400)["note"]


if __name__ == "__main__":
    unittest.main()
