# CoinGecko fixtures

Recorded answers of `GET /onchain/simple/networks/solana/token_price/{addresses}` (Pro API, 9 December 2026,
15:20 UTC), recorded in GitHub Actions with the key as a secret (ChartRunner/launchpad-survival,
`spike/price_fixture.py`). `path`, `params`, `status` and `read_at_unix` are the request; `body` is the raw answer.

- `simple_token_price.recorded.json`: SOL, USDC, JUP, BONK with all include flags.
- `simple_token_price_unknown.recorded.json`: a mint without pools; the answer has empty maps.

Measured: `last_trade_timestamp` only came back with the include flags set (`include_total_reserve_in_usd` alone
returned no timestamps), as strings of unix seconds. It is the last trade CoinGecko has for the token's price source,
not the last trade anywhere: at read time SOL showed 963 s and USDC 5,979 s.
