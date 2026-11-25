# L2 Inventory Rebalancer

Automated cross-chain inventory management for BTC and ETH liquidity on Ethereum L2s.

## What it does

The bot keeps small inventories of WBTC, WETH and USDC on several L2s (Optimism, Arbitrum, Polygon, Linea). When the same asset is priced differently on two chains, it buys on the cheaper chain and sells on
the more expensive one from inventory that is already there. This moves the prices back toward each other.
Afterwards the inventory is moved back to where it is needed: WBTC/WETH one way, USDC the other way.

That rebalancing step is what Across is for. Every trade decision already includes the Across fee for
moving the inventory back, so a trade only happens when it still pays after the bridge.

## How it decides

- Prices from on-chain quotes (DEX aggregators, oracle-priced pools).
- Each candidate trade is simulated as real transactions (`eth_call` on live chain state) before anything
  is sent, so quotes that would not execute are dropped.
- Net = sale proceeds - purchase - gas on both legs - bridge fee to restock.
- Fixed clip sizes ($300-1,000).

## Across usage

- Today: rebalancing costs are quoted with the legacy `suggested-fees` endpoint.
- Next: migrating to the v1 API (`POST /v1/quotes`) for quotes and execution, because the legacy API is
  deprecated. The client is written and waiting for an API key.
- Execution target: the Across V5 flow, with signed steps executed through the Gateway on Optimism, in
  place of direct SpokePool deposits. We rebalance after every trade, so the bridge fee is our main cost.
- Expected routes: WBTC Optimism -> Arbitrum / Ethereum, WETH between L2s, USDC Arbitrum / Ethereum -> Optimism.

## Status

Live since November 2026 with small capital. Volume is under $100k per month at the start and is meant to
grow as more chains and pools are added.

## Contact

Open an issue in this repository.
