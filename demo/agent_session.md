# Demo session: chartrunner_price_check

Each tool answer below is the real output of `chartrunner_price_check`, computed by `demo/make_session.py` against CoinGecko answers recorded on 9 December 2026 at 15:20 UTC (`tests/fixtures/coingecko/`). The quotes are example numbers chosen to show each verdict; the agent's lines are an example of what the `desk` skill asks for. Nothing here trades or signs.

## ok

**User:** Swap 1 SOL to USDC. The quote says 62.70 USDC.

**Tool call:** `chartrunner_price_check`

```json
{
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
 "amount_in": "1",
 "offered_out": "62.70"
}
```

**Tool answer:**

```json
{
 "ok": true,
 "kind": "price_check",
 "network": "solana",
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
 "amount_in": 1.0,
 "offered_out": 62.7,
 "reserve_basis": "smaller total_reserve_in_usd of the two tokens, all pools",
 "attribution": "Data provided by CoinGecko",
 "thresholds": {
  "warn": -1.0,
  "block": -3.0,
  "reserve_multiple": 20.0
 },
 "prices_usd": {
  "in": {
   "value": 62.76870899509946,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 963
  },
  "out": {
   "value": 0.9993619268076434,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 5979
  }
 },
 "note": "check only, not advice; this tool never trades or signs",
 "expected_out": 62.808785597433655,
 "gap_pct": -0.17,
 "order_usd": 62.77,
 "reserve_usd": 305477726.8724887,
 "verdict": "ok",
 "reason": "offer is within the thresholds"
}
```

**Agent:** The offer is within 0.2 % of CoinGecko's price. You can go ahead; I don't place the swap myself.

## warn

**User:** Swap 2 SOL to JUP. The quote says 592.8 JUP.

**Tool call:** `chartrunner_price_check`

```json
{
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
 "amount_in": "2",
 "offered_out": "592.8"
}
```

**Tool answer:**

```json
{
 "ok": true,
 "kind": "price_check",
 "network": "solana",
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
 "amount_in": 2.0,
 "offered_out": 592.8,
 "reserve_basis": "smaller total_reserve_in_usd of the two tokens, all pools",
 "attribution": "Data provided by CoinGecko",
 "thresholds": {
  "warn": -1.0,
  "block": -3.0,
  "reserve_multiple": 20.0
 },
 "prices_usd": {
  "in": {
   "value": 62.76870899509946,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 963
  },
  "out": {
   "value": 0.20796851897819105,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 442
  }
 },
 "note": "check only, not advice; this tool never trades or signs",
 "expected_out": 603.6366398481858,
 "gap_pct": -1.8,
 "order_usd": 125.54,
 "reserve_usd": 3265279.6789334295,
 "verdict": "warn",
 "reason": "offer is 1.8 % below the market price"
}
```

**Agent:** This offer is 1.8 % below the market price. That is above my warning threshold of 1 %. Compare another route before you accept.

## block

**User:** Swap 50 SOL to BONK. The quote says 1540344886 BONK.

**Tool call:** `chartrunner_price_check`

```json
{
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
 "amount_in": "50",
 "offered_out": "1540344886"
}
```

**Tool answer:**

```json
{
 "ok": true,
 "kind": "price_check",
 "network": "solana",
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
 "amount_in": 50.0,
 "offered_out": 1540344886.0,
 "reserve_basis": "smaller total_reserve_in_usd of the two tokens, all pools",
 "attribution": "Data provided by CoinGecko",
 "thresholds": {
  "warn": -1.0,
  "block": -3.0,
  "reserve_multiple": 20.0
 },
 "prices_usd": {
  "in": {
   "value": 62.76870899509946,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 963
  },
  "out": {
   "value": 1.9437643128334085e-06,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 105
  }
 },
 "note": "check only, not advice; this tool never trades or signs",
 "expected_out": 1614617281.032443,
 "gap_pct": -4.6,
 "order_usd": 3138.44,
 "reserve_usd": 1310417.3832486428,
 "verdict": "block",
 "reason": "offer is 4.6 % below the market price"
}
```

**Agent:** I won't suggest this swap: offer is 4.6 % below the market price.

## unknown

**User:** Swap 1 SOL to the token 1111…1112.

**Tool call:** `chartrunner_price_check`

```json
{
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "11111111111111111111111111111112",
 "amount_in": "1",
 "offered_out": "1000"
}
```

**Tool answer:**

```json
{
 "ok": true,
 "kind": "price_check",
 "network": "solana",
 "token_in": "So11111111111111111111111111111111111111112",
 "token_out": "11111111111111111111111111111112",
 "amount_in": 1.0,
 "offered_out": 1000.0,
 "reserve_basis": "smaller total_reserve_in_usd of the two tokens, all pools",
 "attribution": "Data provided by CoinGecko",
 "thresholds": {
  "warn": -1.0,
  "block": -3.0,
  "reserve_multiple": 20.0
 },
 "prices_usd": {
  "in": {
   "value": 62.76870899509946,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": 963
  },
  "out": {
   "value": null,
   "source": "coingecko/onchain/simple/token_price (pro)",
   "last_trade_age_s": null
  }
 },
 "note": "check only, not advice; this tool never trades or signs",
 "verdict": "unknown",
 "reason": "no market price for the out token"
}
```

**Agent:** I can't check this one: CoinGecko has no price for that token. That is not the same as safe.
