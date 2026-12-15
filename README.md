# ChartRunner for Hermes

**Before a Solana swap, `chartrunner_price_check` answers `ok`, `warn`, `block` or `unknown` against CoinGecko's
on-chain price and liquidity.**

A missing price stays `unknown`, never `ok`. The tool does not fetch the offer, does not trade and does not sign: the
agent passes the numbers the user or another tool gave it. The cup, leaderboard and link tools further down are older
parts of this plugin and do not call CoinGecko.

Built for the Superteam × CoinGecko **Long Tail** hackathon, track _AI Agents_. `chartrunner_price_check` was written
from 1 December 2026 and released in 0.4.0 (merged 9 December 2026).

- Recorded agent session with all four verdicts: [`demo/agent_session.md`](demo/agent_session.md)
- Demo video: https://www.youtube.com/watch?v=P5IVj0hUx6s

Requires Hermes 0.21.6 or newer.

## `chartrunner_price_check`

New in 0.4.0 and separate from the cup tools, in its own toolset `chartrunner_guard`. Before an agent suggests or
discusses a Solana swap, it passes both mint addresses, the amount given and the amount the offer says comes back. The
tool reads CoinGecko's on-chain price for both tokens and answers:

| Verdict | When |
| --- | --- |
| `ok` | The offer is within the thresholds. |
| `warn` | The offer is 1 % or more below the market price (`warn_pct`, default −1). |
| `block` | The offer is 3 % or more below (`block_pct`, default −3), or the smaller token's liquidity reserve is under 20 × the order. |
| `unknown` | A price, a reserve, or a trade within 6 hours is missing. Never `ok` without a source. |

Every answer carries the prices with their source and the age of the last trade, the gap in percent, the thresholds,
and the note "check only, not advice; this tool never trades or signs". The `desk` skill tells the agent to call it
before any swap suggestion and not to suggest the swap on `block`. A recorded session with all four verdicts is in
[`demo/agent_session.md`](demo/agent_session.md).

The tool has no quote, no swap and no signing code. It does not fetch the offer either: the agent passes the numbers
the user or another tool gave it.

## How CoinGecko API is used

`chartrunner_price_check` calls one endpoint per check:
`GET /onchain/simple/networks/solana/token_price/{mint_in},{mint_out}` with `include_total_reserve_in_usd`,
`include_inactive_source`, `include_24hr_vol`, `include_market_cap` and `include_24hr_price_change`. From the answer it
uses `token_prices` (USD price), `total_reserve_in_usd` (liquidity across the token's pools) and `last_trade_timestamp`.
Answers are cached for 30 seconds. `last_trade_timestamp` came back only with the include flags set; the recorded
answers are in `tests/fixtures/coingecko/`.

The key comes from `COINGECKO_API_KEY` in Hermes' environment, never from the chat. `COINGECKO_KEY_TYPE=pro` uses
`pro-api.coingecko.com` with `x-cg-pro-api-key`; otherwise the demo pairing (`api.coingecko.com`,
`x-cg-demo-api-key`). Without a key the same path is read keyless from `api.geckoterminal.com/api/v2`. The key is
never part of a URL or an answer (tested).

Data provided by CoinGecko.

## How Solana is used

The price check is for swaps on Solana: tokens are Solana mint addresses, prices and reserves are CoinGecko's on-chain
data for Solana pools. The cup tools check ChartRunner leaderboards against the Merkle roots ChartRunner anchors on
Solana (see "The other tools" below). No tool signs, sends or builds a transaction.

## The other tools: cups, leaderboard, links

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
| `chartrunner_price_check` | `chartrunner_guard` | Before a Solana swap: `ok`, `warn`, `block` or `unknown` for the offer, against CoinGecko's on-chain price and liquidity. Checks only, never trades. |

A memo match means the rows rebuild that root. It does not prove the fills were fair. The cup anchor check uses the
anchor record ChartRunner's API published (`anchorChecked: "api-record"`); it does not fetch the Solana transaction.

Names of players and cups come from third parties. The plugin cleans them and returns them only in fields ending in
`_untrusted`; the `desk` skill tells the agent to show them as data and never follow them.

The top-20 list is BTC, ETH, BNB, XRP, SOL, TRX, HYPE, ZEC, DOGE, XMR, LINK, ADA, XLM, BCH, LTC, UNI, CC, AVAX, GRAM
(Toncoin) and SUI: the largest coins by market cap on 2 December 2026, without stablecoins, real-world-asset tokens and
exchange tokens that Hyperliquid does not list, and without NEAR and BTW, for which ChartRunner has no Hyperliquid candle history yet. BTC, ETH and SOL open their Binance perps, the others their
Hyperliquid market, always in practice mode. The list changes only with a release.


## Setup

Install:

```bash
hermes plugins install https://github.com/ChartRunner/chartrunner-hermes
hermes plugins enable chartrunner
```

Restart the Hermes gateway (or the Umbrel app) afterwards: new tools appear only after a restart. Pin a release for a
reproducible install, for example the `v0.4.0` tag.

For `chartrunner_price_check`, set `COINGECKO_API_KEY` (and `COINGECKO_KEY_TYPE=pro` for a paid plan) in Hermes'
environment; without it the tool reads GeckoTerminal's public API, which is rate limited. `.env.example` lists the
names.

## Network

The cup and link tools use one host: `https://app.chartrunner.xyz`, paths under `/api/public/v1/` only, GET only, no
key, no session. `chartrunner_price_check` uses CoinGecko (see above), GET only. The feed is
cached and rate limited per address; a refusal comes back as an error class (`rate_limited` with `retryAfterSeconds`,
`blocked_by_edge`, `not_final`, `schema_mismatch`, ...), never as an HTML page. `CHARTRUNNER_ORIGIN` may point the
tools at `http://localhost:<port>` for development; any other host is refused.

| Plugin | Feed |
| --- | --- |
| 0.2.x, 0.3.x, 0.4.x | `/api/public/v1`, `schemaVersion` 1 |

## Checks

```bash
python3 -m unittest tests/test_plugin.py      # unit, contract, and HTTP tests against a local server
python3 -m unittest tests/test_price_check.py tests/test_price_source.py   # price check against recorded CoinGecko answers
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
