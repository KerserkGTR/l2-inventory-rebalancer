"""Across v1 API client for restock quotes (read-only: nothing is signed or sent).

The bot restocks inventory after each trade: WBTC moves Optimism -> Arbitrum, USDC moves back.
This module asks the Across v1 API (api.across.to/v1) for quotes on those routes and prints the cost
next to the legacy suggested-fees endpoint, which the bot uses today and which is being deprecated.

The API key is read from the environment variable ACROSS_API_KEY. It is never printed or written to disk.

Run:  python across_client.py          quotes for the restock routes at three sizes
      python across_client.py caps     which rails (across / cctp / oft) serve WBTC from Optimism
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.across.to/v1"
LEGACY = "https://app.across.to/api/suggested-fees"
PLACEHOLDER = "0x1111111111111111111111111111111111111111"  # quotes only: no funds, no signature
WBTC = {10: "0x68f180fcCe6836688e9084f035309E29Bf0A2095", 42161: "0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f",
        1: "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599"}
USDC = {10: "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85", 42161: "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
        1: "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"}
ROUTES = [("WBTC", 10, 42161), ("WBTC", 10, 1), ("USDC", 42161, 10), ("USDC", 1, 10)]
SIZES = (330, 1000, 3000)
NAMES = {10: "optimism", 42161: "arbitrum", 1: "ethereum"}


def key() -> str:
    k = os.environ.get("ACROSS_API_KEY", "").strip()
    if not k:
        sys.exit("ACROSS_API_KEY is not set.")
    return k


def call(method: str, url: str, body: dict | None = None, auth: bool = True):
    headers = {"User-Agent": "l2-rebalancer", "Accept": "application/json"}
    if auth:
        headers["Authorization"] = f"Bearer {key()}"
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return {"_error": e.code, **json.load(e)}
        except Exception:  # noqa: BLE001
            return {"_error": e.code}


def btc_price() -> float:
    d = call("GET", "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd", auth=False)
    return float(d["bitcoin"]["usd"])


def amount(asset: str, usd: float, btc: float) -> int:
    return int(usd / btc * 1e8) if asset == "WBTC" else int(usd * 1e6)


def legacy_pct(asset: str, o: int, d: int, amt: int) -> float | None:
    tok = WBTC if asset == "WBTC" else USDC
    q = urllib.parse.urlencode(dict(inputToken=tok[o], outputToken=tok[d], originChainId=o, destinationChainId=d, amount=amt))
    r = call("GET", f"{LEGACY}?{q}", auth=False)
    return int(r["totalRelayFee"]["pct"]) / 1e16 if "totalRelayFee" in r else None


def quotes() -> int:
    btc = btc_price()
    print(f"BTC ${btc:,.0f}. Cost = 1 - received/sent (fees included). Nothing is signed or sent.")
    print(f"{'asset':5} {'from':9}->{'to':9} {'size':>6} {'v1 cost %':>9} {'v1 $':>7} {'legacy %':>8}  note")
    for asset, o, d in ROUTES:
        tok = WBTC if asset == "WBTC" else USDC
        for usd in SIZES:
            amt = amount(asset, usd, btc)
            body = {"origin": {"token": {"chainId": o, "address": tok[o]}, "amount": str(amt), "depositor": PLACEHOLDER},
                    "destination": {"token": {"chainId": d, "address": tok[d]}, "recipient": PLACEHOLDER},
                    "amountType": "exact_input"}
            r = call("POST", f"{API}/quotes", body)
            leg = legacy_pct(asset, o, d, amt)
            leg_s = f"{leg:8.4f}" if leg is not None else "       -"
            if "_error" in r:
                print(f"{asset:5} {NAMES[o]:9}->{NAMES[d]:9} {usd:6} {'-':>9} {'-':>7} {leg_s}  HTTP {r['_error']} {str(r.get('message', ''))[:70]}")
                continue
            got = int((r.get("destination") or {}).get("amount") or 0)
            pct = (1 - got / amt) * 100 if got else None
            fee_usd = ((r.get("fee") or {}).get("totalFee") or {}).get("amountUsd")
            fill = r.get("expectedFillTimeMs")
            print(f"{asset:5} {NAMES[o]:9}->{NAMES[d]:9} {usd:6} {pct if pct is not None else float('nan'):9.4f} "
                  f"{(pct or 0) / 100 * usd:7.3f} {leg_s}  fee ${fee_usd} fill {fill} ms")
    return 0


def caps() -> int:
    for rail in ("across", "cctp", "oft"):
        q = urllib.parse.urlencode({"originChainId": 10, "originToken": WBTC[10], "rails": rail, "reachableOnly": "true", "limit": 50})
        r = call("GET", f"{API}/capabilities?{q}")
        if "_error" in r:
            print(rail, "HTTP", r["_error"], str(r.get("message", ""))[:80])
            continue
        print(rail, json.dumps(r)[:600])
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(caps() if len(sys.argv) > 1 and sys.argv[1] == "caps" else quotes())
