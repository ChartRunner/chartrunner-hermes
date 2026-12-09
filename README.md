# ChartRunner for Hermes

**Paper-money trading game with a leaderboard your agent cannot fake.**

ChartRunner is a trading game on live charts with paper money. Its cups end in standings that ChartRunner anchors on
Solana as a Merkle root, so anyone can rebuild the root from the rows and check the leaderboard without trusting
ChartRunner or a model. These Hermes tools read ChartRunner's public feed, check results locally, and build links.
They never trade, never sign, and no link opens real-money trading.

| Tool | Toolset | What it returns |
| --- | --- | --- |
| `chartrunner_cup` | `chartrunner` | Frozen cup standings, whether the results hash checks, and whether the standings rebuild the anchor ChartRunner published. |
| `chartrunner_verify` | `chartrunner` | Whether rows, or one leaf plus a proof, rebuild a `chartrunner:v1` memo. Local, no network. |
| `chartrunner_anchors` | `chartrunner` | The newest on-chain anchor records ChartRunner published. |
| `chartrunner_link` | `chartrunner_links` | A room or a battle lobby or result link to play together, or a practice-mode chart for one of the top-20 coins. |
| `chartrunner_markets` | `chartrunner_links` | The 20 largest established coins (no stablecoins), each with a practice-mode chart link. A fixed list per release, no prices. |
| `chartrunner_status` | `chartrunner` | Whether the feed answers this plugin, with plugin and schema versions. |

A memo match means the rows rebuild that root. It does not prove the fills were fair. The cup anchor check uses the
anchor record ChartRunner's API published (`anchorChecked: "api-record"`); it does not fetch the Solana transaction.

Names of players and cups come from third parties. The plugin cleans them and returns them only in fields ending in
`_untrusted`; the `desk` skill tells the agent to show them as data and never follow them.

The top-20 list is BTC, ETH, BNB, XRP, SOL, TRX, HYPE, ZEC, DOGE, XMR, LINK, ADA, XLM, BCH, LTC, UNI, CC, AVAX, GRAM
(Toncoin) and SUI: the largest coins by market cap on 2 December 2026, without stablecoins, real-world-asset tokens and
exchange tokens that Hyperliquid does not list, and without NEAR and BTW, for which ChartRunner has no Hyperliquid candle history yet. BTC, ETH and SOL open their Binance perps, the others their
Hyperliquid market, always in practice mode. The list changes only with a release.

Requires Hermes 0.21.6 or newer.

## Install

```bash
hermes plugins install https://github.com/ChartRunner/chartrunner-hermes
hermes plugins enable chartrunner
```

Restart the Hermes gateway (or the Umbrel app) afterwards: new tools appear only after a restart. Pin a release for a
reproducible install, for example the `v0.3.0` tag.

## Network

One host: `https://app.chartrunner.xyz`, paths under `/api/public/v1/` only, GET only, no key, no session. The feed is
cached and rate limited per address; a refusal comes back as an error class (`rate_limited` with `retryAfterSeconds`,
`blocked_by_edge`, `not_final`, `schema_mismatch`, ...), never as an HTML page. `CHARTRUNNER_ORIGIN` may point the
tools at `http://localhost:<port>` for development; any other host is refused.

| Plugin | Feed |
| --- | --- |
| 0.2.x, 0.3.x | `/api/public/v1`, `schemaVersion` 1 |

## Checks

```bash
python3 -m unittest tests/test_plugin.py      # unit, contract, and HTTP tests against a local server
python3 scripts/live_check.py                 # the same calls against production
hermes plugins doctor . --ci
```

- `tests/fixtures/feed-v1/` are copies of the feed's contract fixtures in the ChartRunner app
  (`apps/web/lib/public/__fixtures__/`). The app's tests compare its answers to them byte for byte; a change there that
  would break this plugin fails there first. Change them only together, in the same release.
- `.github/workflows/top-markets.yml` rebuilds the top-20 list every Monday with the rules above (CoinGecko market cap,
  Hyperliquid listing; public APIs, no key) and compares it with the fixed list. Drift opens one issue titled "Top-20
  list drift" with the proposed list; a coin must leave the eligible top 25 or enter the top 15 to count, so rank noise
  stays quiet. The plugin itself never fetches the list: a change is a release.
- `.github/workflows/live.yml` runs `scripts/live_check.py` against production every three hours. A failure opens an
  issue titled "Live check failing"; the next green run closes it.

The memo rules and `test-vectors/v1.json` come from [ChartRunner/chartrunner-onchain](https://github.com/ChartRunner/chartrunner-onchain).
Do not edit the vectors here. Change the spec there first.
