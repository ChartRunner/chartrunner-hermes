"""Live check: call ChartRunner's public feed the way the plugin does and fail loudly if anything changed.

Runs on a schedule in GitHub Actions (.github/workflows/live.yml) and by hand:

    python3 scripts/live_check.py                     # production, https://app.chartrunner.xyz
    python3 scripts/live_check.py --origin http://localhost:3000

It also asks Hyperliquid (api.hyperliquid.xyz, public, no key) whether every top-20 coin linked as `hl:<coin>` is
still listed, because ChartRunner shows another chart for a market Hyperliquid no longer lists.

Exit 0 = every tool path answered in the v1 contract and every hl: coin is listed. Exit 1 = at least one failed; the report says which and why.
It only reads. It prints status codes, error classes, and counts, never full bodies.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chartrunner_plugin.client import Client  # noqa: E402
from chartrunner_plugin.links import TOP_COINS, market_chart  # noqa: E402
from chartrunner_plugin.tools import list_anchors, read_cup, status  # noqa: E402


HYPERLIQUID_INFO = "https://api.hyperliquid.xyz/info"


def hyperliquid_gaps(meta: object) -> dict[str, str]:
    """The top-20 coins whose practice link opens a Hyperliquid market, mapped to what is wrong with it there."""
    universe = meta.get("universe") if isinstance(meta, dict) else None
    if not isinstance(universe, list):
        return {"*": "meta has no universe"}
    listed = {u.get("name"): u for u in universe if isinstance(u, dict)}
    gaps = {}
    for coin in TOP_COINS:
        chart = market_chart(coin)
        if chart is None or not chart[1].startswith("hl:"):
            continue
        entry = listed.get(coin)
        if entry is None:
            gaps[coin] = "missing"
        elif entry.get("isDelisted"):
            gaps[coin] = "delisted"
    return gaps


def check_hyperliquid(results: list[dict]) -> None:
    """Every hl: practice link needs its coin on Hyperliquid's main dex; otherwise ChartRunner shows another chart."""
    request = urllib.request.Request(HYPERLIQUID_INFO, data=b'{"type":"meta"}', headers={"content-type": "application/json", "User-Agent": "chartrunner-hermes-live-check"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310 (fixed https URL)
            meta = json.loads(response.read())
    except (OSError, ValueError) as exc:
        results.append({"check": "hyperliquid:top-markets", "ok": False, "error": "network_error", "message": str(exc)[:200]})
        return
    gaps = hyperliquid_gaps(meta)
    results.append({"check": "hyperliquid:top-markets", "ok": not gaps, **({"error": "market_gap", "gaps": gaps} if gaps else {})})


def check(name: str, raw: str, results: list[dict]) -> dict:
    body = json.loads(raw)
    entry = {"check": name, "ok": bool(body.get("ok"))}
    if not entry["ok"]:
        entry.update({k: body.get(k) for k in ("error", "message", "status", "retryable", "retryAfterSeconds")})
    results.append(entry)
    return body


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin", default=None)
    args = parser.parse_args()
    client = Client(args.origin)
    results: list[dict] = []

    check("status", status({}, client=client), results)
    anchors = check("anchors:cup", list_anchors({"kind": "cup", "limit": 1}, client=client), results)
    newest = (anchors.get("anchors") or [None])[0] if anchors.get("ok") else None
    if newest and newest.get("id"):
        cup = check("cup:newest-anchored", read_cup({"code": newest["id"]}, client=client), results)
        if cup.get("ok"):
            results[-1]["resultsHashMatches"] = cup.get("resultsHashMatches")
            results[-1]["anchorMatched"] = (cup.get("anchor") or {}).get("matched")
            if cup.get("resultsHashMatches") is not True or (cup.get("anchor") or {}).get("matched") is not True:
                results[-1]["ok"] = False
                results[-1]["error"] = "verification_failed"
    else:
        results.append({"check": "cup:newest-anchored", "ok": True, "skipped": "no published cup anchor yet"})

    check_hyperliquid(results)

    failed = [r for r in results if not r["ok"]]
    print(json.dumps({"origin": client.origin, "passed": len(results) - len(failed), "failed": len(failed), "results": results}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
