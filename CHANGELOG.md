# Changelog

## 0.4.0

Built from 1 December 2026.

- Added: `chartrunner_price_check` in its own toolset `chartrunner_guard`. Before a Solana swap it compares the offered
  amount with CoinGecko's on-chain price and liquidity and answers `ok`, `warn`, `block` or `unknown`, with sources and
  the age of the last trade. Checks only: no quote, no swap, no signature.
- Added: the `desk` skill calls the price check before any swap suggestion and does not suggest a swap on `block`.
- Added: tests against recorded CoinGecko answers (`tests/fixtures/coingecko/`) and a demo session
  (`demo/agent_session.md`).

## 0.3.0

ChartRunner as what it is: a paper-money trading game with a leaderboard your agent cannot fake.

- Removed: `chartrunner_radar` (lists of new, trending and graduated Solana launches). The plugin no longer reads the
  radar feed.
- Added: `chartrunner_markets`, the 20 largest established coins (no stablecoins) with a practice-chart link each. A
  fixed list per release, no prices.
- Changed: `chartrunner_link` `practice_chart` takes any of the 20 coins. BTC, ETH and SOL open their Binance perps,
  the others Hyperliquid's market (`hl:<coin>`). Before, HYPE and DOGE links opened BTC, because the app no longer lists
  those Binance perps.
- Changed: tools are listed cup and verify first; README, manifest and skill lead with checkable results.
- Added: `requires_hermes: ">=0.21.6"`, the first SemVer release of Hermes. The plugin needs `ctx.register_skill` and `emoji=` on
  `register_tool`, which 0.21.6 has (they are older; 0.21.6 is the floor most catalog entries use).

## 0.2.0

The tools read ChartRunner's versioned public feed and nothing that touches real money.

- Changed: every read goes to `https://app.chartrunner.xyz/api/public/v1/` (radar, anchors, cup results). The old app
  routes are no longer called; ChartRunner's bot protection blocked them for server-side clients since 2026-11-08.
- Changed: the default origin is `https://app.chartrunner.xyz`; `CHARTRUNNER_ORIGIN` accepts only that host or localhost.
- Removed: `chartrunner_spot` (the buy verdict and swap link). ChartRunner is paper money only.
- Removed: `chartrunner_perps`, `chartrunner_room`, `chartrunner_battle`. Replaced by `chartrunner_link`
  (`practice_chart`, `room`, `battle`) in its own toolset `chartrunner_links`. Chart links open practice mode, never
  real mode.
- Added: `chartrunner_anchors` (published anchor records) and `chartrunner_status` (is the feed reachable, which versions).
- Added: third-party text (token, player, and cup names) is cleaned and returned only as `*_untrusted` fields.
- Added: errors carry a class (`blocked_by_edge`, `rate_limited`, `not_final`, `schema_mismatch`, ...), `retryable`, and
  `retryAfterSeconds`; HTML pages never reach the agent. An unknown `schemaVersion` is refused as `schema_mismatch`.
- Changed: `chartrunner_cup` reads the standings from the hashed `resultsJson`, so the hash and the anchor check cover
  what is shown; it reports `anchorChecked: "api-record"`.
- Added: contract fixtures shared with the app, HTTP tests against a local server, CI, and a scheduled live check
  against production.

## 0.1.0

First release: verify, cup, radar, spot, perps, room, battle.
