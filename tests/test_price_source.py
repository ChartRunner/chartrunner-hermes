"""Price source and the chartrunner_price_check handler against a sample answer. No internet."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chartrunner_plugin.client import ApiError  # noqa: E402
from chartrunner_plugin.price_source import (  # noqa: E402
    DEMO_BASE,
    KEYLESS_BASE,
    PRO_BASE,
    PriceSource,
    build_url,
    endpoint,
)
from chartrunner_plugin.tools import price_check  # noqa: E402

REC = json.loads((ROOT / "tests" / "fixtures" / "coingecko" / "simple_token_price.recorded.json").read_text())
SAMPLE = REC["body"]
UNKNOWN = json.loads((ROOT / "tests" / "fixtures" / "coingecko" / "simple_token_price_unknown.recorded.json").read_text())["body"]
SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
NOW = float(REC["read_at_unix"])


class Recorder:
    def __init__(self, body=SAMPLE, error=None):
        self.body, self.error, self.calls = body, error, []

    def __call__(self, url, headers):
        self.calls.append((url, dict(headers)))
        if self.error:
            raise self.error
        return self.body


def source(rec, env=None, clock=lambda: NOW):
    return PriceSource(fetch=rec, env=env or {}, clock=clock)


def check(rec, **args):
    base = {"token_in": SOL, "token_out": USDC, "amount_in": "1", "offered_out": "62.8"}
    return json.loads(price_check({**base, **args}, source=source(rec)))


class Endpoints(unittest.TestCase):
    def test_key_pairing(self):
        self.assertEqual(endpoint({}).base, KEYLESS_BASE)
        self.assertEqual(endpoint({}).headers, {})
        demo = endpoint({"COINGECKO_API_KEY": "k"})
        self.assertEqual((demo.base, list(demo.headers)), (DEMO_BASE, ["x-cg-demo-api-key"]))
        pro = endpoint({"COINGECKO_API_KEY": "k", "COINGECKO_KEY_TYPE": "pro"})
        self.assertEqual((pro.base, list(pro.headers)), (PRO_BASE, ["x-cg-pro-api-key"]))

    def test_paths(self):
        pro = endpoint({"COINGECKO_API_KEY": "k", "COINGECKO_KEY_TYPE": "pro"})
        self.assertTrue(build_url(pro, "solana", [SOL]).startswith(f"{PRO_BASE}/onchain/simple/networks/solana/token_price/{SOL}?"))
        self.assertTrue(build_url(endpoint({}), "solana", [SOL]).startswith(f"{KEYLESS_BASE}/simple/networks/solana/token_price/"))
        self.assertIn("include_total_reserve_in_usd=true", build_url(endpoint({}), "solana", [SOL]))
        self.assertIn("include_inactive_source=true", build_url(endpoint({}), "solana", [SOL]))

    def test_key_never_in_url_or_answer(self):
        rec = Recorder()
        env = {"COINGECKO_API_KEY": "secret-value-123", "COINGECKO_KEY_TYPE": "pro"}
        out = price_check({"token_in": SOL, "token_out": USDC, "amount_in": "1", "offered_out": "62.8"}, source=source(rec, env))
        self.assertNotIn("secret-value-123", rec.calls[0][0])
        self.assertNotIn("secret-value-123", out)


class Handler(unittest.TestCase):
    def test_ok_warn_block(self):
        self.assertEqual(check(Recorder())["verdict"], "ok")
        self.assertEqual(check(Recorder(), offered_out="62.0")["verdict"], "warn")   # about -1.3 %
        self.assertEqual(check(Recorder(), offered_out="60.5")["verdict"], "block")  # about -3.7 %

    def test_ages_from_last_trade(self):
        r = check(Recorder())
        self.assertEqual(r["prices_usd"]["in"]["last_trade_age_s"], 963)
        self.assertEqual(r["prices_usd"]["out"]["last_trade_age_s"], 5979)
        self.assertAlmostEqual(r["reserve_usd"], 305477726.87, places=1)
        self.assertAlmostEqual(r["prices_usd"]["in"]["value"], 62.7687, places=3)
        self.assertEqual(r["attribution"], "Data provided by CoinGecko")

    def test_missing_fields_are_unknown(self):
        body = json.loads(json.dumps(SAMPLE))
        del body["data"]["attributes"]["last_trade_timestamp"]
        self.assertEqual(check(Recorder(body))["verdict"], "unknown")
        body = json.loads(json.dumps(SAMPLE))
        del body["data"]["attributes"]["total_reserve_in_usd"]
        self.assertEqual(check(Recorder(body))["verdict"], "unknown")
        self.assertEqual(check(Recorder({"data": None}))["verdict"], "unknown")
        self.assertEqual(check(Recorder(UNKNOWN))["verdict"], "unknown")  # recorded answer for a mint without pools

    def test_stale_trade_is_unknown(self):
        rec = Recorder()
        out = json.loads(price_check({"token_in": SOL, "token_out": USDC, "amount_in": "1", "offered_out": "62.8"},
                                     source=source(rec, clock=lambda: NOW + 7 * 3600)))
        self.assertEqual(out["verdict"], "unknown")

    def test_bad_input(self):
        self.assertEqual(check(Recorder(), token_in="not-a-mint")["error"], "bad_input")
        self.assertEqual(check(Recorder(), token_out=SOL)["error"], "bad_input")
        self.assertEqual(check(Recorder(), amount_in="-1")["error"], "bad_input")
        self.assertEqual(check(Recorder(), network="eth")["error"], "bad_input")
        self.assertEqual(check(Recorder(), warn_pct=-5, block_pct=-1)["error"], "bad_input")

    def test_upstream_error_is_reported_not_guessed(self):
        r = check(Recorder(error=ApiError(429, "rate_limited", "wait")))
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "rate_limited")
        self.assertNotIn("verdict", r)

    def test_cache_30s(self):
        rec = Recorder()
        t = [NOW]
        src = source(rec, clock=lambda: t[0])
        src.prices("solana", [SOL, USDC])
        t[0] += 10
        src.prices("solana", [USDC, SOL])
        self.assertEqual(len(rec.calls), 1)
        t[0] += 25
        src.prices("solana", [SOL, USDC])
        self.assertEqual(len(rec.calls), 2)


if __name__ == "__main__":
    unittest.main()
