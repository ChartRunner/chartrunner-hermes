"""Builds demo/agent_session.md: real tool answers against the recorded CoinGecko answers, no network.

Run: python3 demo/make_session.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chartrunner_plugin.price_source import PriceSource  # noqa: E402
from chartrunner_plugin.tools import price_check  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "coingecko"
REC = json.loads((FIX / "simple_token_price.recorded.json").read_text())
UNK = json.loads((FIX / "simple_token_price_unknown.recorded.json").read_text())
SOL, USDC = "So11111111111111111111111111111111111111112", "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
JUP, BONK = "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN", "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"
NOPOOL = "11111111111111111111111111111112"
NOW = float(REC["read_at_unix"])


def answer(body, args):
    src = PriceSource(fetch=lambda url, headers: body, env={"COINGECKO_API_KEY": "stub", "COINGECKO_KEY_TYPE": "pro"}, clock=lambda: NOW)  # stub: no request is made
    return json.loads(price_check(args, source=src))


def p(mint):
    return float(REC["body"]["data"]["attributes"]["token_prices"][mint])


CASES = [
    ("Swap 1 SOL to USDC. The quote says 62.70 USDC.", REC["body"],
     {"token_in": SOL, "token_out": USDC, "amount_in": "1", "offered_out": "62.70"},
     "The offer is within 0.2 % of CoinGecko's price. You can go ahead; I don't place the swap myself."),
    ("Swap 2 SOL to JUP. The quote says {jup_warn} JUP.", REC["body"],
     {"token_in": SOL, "token_out": JUP, "amount_in": "2", "offered_out": None},
     "This offer is {gap} % below the market price. That is above my warning threshold of 1 %. Compare another route before you accept."),
    ("Swap 50 SOL to BONK. The quote says {bonk_block} BONK.", REC["body"],
     {"token_in": SOL, "token_out": BONK, "amount_in": "50", "offered_out": None},
     "I won't suggest this swap: {reason}."),
    # The recorded answer for a mint without pools has empty maps (UNK); the SOL answer simply lacks that key, so the
    # SOL answer stands in for a combined request.
    ("Swap 1 SOL to the token 1111…1112.", REC["body"],
     {"token_in": SOL, "token_out": NOPOOL, "amount_in": "1", "offered_out": "1000"},
     "I can't check this one: CoinGecko has no price for that token. That is not the same as safe."),
]


def main():
    jup_expected = 2 * p(SOL) / p(JUP)
    bonk_expected = 50 * p(SOL) / p(BONK)
    CASES[1][2]["offered_out"] = f"{jup_expected * 0.982:.1f}"
    CASES[2][2]["offered_out"] = f"{bonk_expected * 0.954:.0f}"
    out = ["# Demo session: chartrunner_price_check", "",
           "Each tool answer below is the real output of `chartrunner_price_check`, computed by "
           "`demo/make_session.py` against CoinGecko answers recorded on 9 December 2026 at "
           f"{__import__('time').strftime('%H:%M', __import__('time').gmtime(NOW))} UTC "
           "(`tests/fixtures/coingecko/`). The quotes are example numbers chosen to show each verdict; "
           "the agent's lines are an example of what the `desk` skill asks for. Nothing here trades or signs.", ""]
    for user, body, args, agent in CASES:
        res = answer(body, args)
        user = user.format(jup_warn=CASES[1][2]["offered_out"], bonk_block=CASES[2][2]["offered_out"])
        agent = agent.format(gap=abs(res.get("gap_pct", 0)), reason=res.get("reason", ""))
        out += [f"## {res.get('verdict', res.get('error'))}", "", f"**User:** {user}", "",
                "**Tool call:** `chartrunner_price_check`", "", "```json", json.dumps(args, indent=1), "```", "",
                "**Tool answer:**", "", "```json", json.dumps(res, indent=1), "```", "", f"**Agent:** {agent}", ""]
    (ROOT / "demo" / "agent_session.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
