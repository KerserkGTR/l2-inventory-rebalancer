# L2 Inventory Rebalancer

Automated cross-chain inventory management for BTC liquidity on Ethereum L2s.

## What it does

The bot keeps small inventories of WBTC and USDC on Optimism and Arbitrum. When WBTC is priced differently
on the two chains, it buys on the cheaper chain and sells on the more expensive one from inventory that is
already there. This moves the prices back toward each other.
Afterwards the inventory is moved back to where it is needed: WBTC one way, USDC the other way.

That rebalancing step is what Across is for. Every trade decision already includes the Across fee for
moving the inventory back, so a trade only happens when it still pays after the bridge.

## How it decides

- Prices from on-chain quotes.
- Each candidate trade is simulated as real transactions (`eth_call` on live chain state) before anything
  is sent, so quotes that would not execute are dropped.
- Net = sale proceeds - purchase - gas on both legs - bridge fee to restock.
- Fixed clip sizes (a few hundred dollars per trade at the start).

## Across usage

- Today: every restock goes through Across with direct SpokePool deposits, and costs are quoted with the
  legacy `suggested-fees` endpoint.
- Next: migrating to the v1 API (`POST /v1/quotes`) for quotes and execution, because the legacy API is
  deprecated. The client is in [`src/across_client.py`](src/across_client.py) and is waiting for an API key.
- Execution target: the Across V5 flow, with signed steps executed through the Gateway on Optimism, in
  place of direct SpokePool deposits. We restock after every trade, so the bridge fee is our main cost.
- Routes in use: WBTC Optimism -> Arbitrum, USDC Arbitrum -> Optimism.
- Planned as volume grows: WBTC Optimism -> Ethereum, USDC Ethereum -> Optimism, more L2s and assets.

## Status

Live since November 2026 with small capital, on Optimism and Arbitrum. Volume is under $100k per month at
the start and is meant to grow once restock costs allow larger and more frequent trades.

## Contact

The contact email is in the Across API key request form.
