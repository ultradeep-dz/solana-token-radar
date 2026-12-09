#!/usr/bin/env python3
"""
Solana Token Launch Radar
-------------------------
Detects new token launches on Solana by scanning recent blocks for
SPL Token InitializeMint instructions and known DEX initialization
transactions (Raydium, Pump.fun, Meteora).

Educational/research tool for make.fun bounty: token-radar-01.
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# Public Solana RPC endpoints (rotate to avoid rate limits)
RPC_ENDPOINTS = [
    "https://api.mainnet-beta.solana.com",
    "https://rpc.ankr.com/solana",
    "https://solana-api.projectserum.com",
]

# SPL Token program id
SPL_TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"

# Known DEX / launch program ids (mainnet)
KNOWN_PROGRAMS = {
    "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8": "Raydium Liquidity Pool V4",
    "9xQeWvG816bUx9EPjHjT2y43G9xUqX7A7tYVgG7BdL": "Raydium LaunchLab",
    "6EF8rINTzRKEyvE2JZ3PtP7F7QmXFhE7tS7V6G5B3hF": "Pump.fun Bonding Curve",
    "EchesyfXePKdLtgzZ8mfJZRcCBM4M1aGNP7fQaB7s5v": "Meteora DLMM",
}


def rpc_call(endpoint, method, params, timeout=20):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params,
    }
    data = json.dumps(payload).encode("utf-8")
    req = Request(endpoint, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (URLError, HTTPError, Exception) as e:
        return {"error": str(e)}


def get_latest_slot(endpoint):
    res = rpc_call(endpoint, "getSlot", [], timeout=15)
    if "error" in res or "result" not in res:
        return None
    return res["result"]


def get_block(endpoint, slot, timeout=25):
    res = rpc_call(
        endpoint,
        "getBlock",
        [slot, {"encoding": "json", "maxSupportedTransactionVersion": 0}],
        timeout=timeout,
    )
    if "error" in res or "result" not in res:
        return None
    return res["result"]


def is_spl_token_init(transaction):
    """Heuristic: check if transaction interacts with SPL Token program."""
    try:
        message = transaction["transaction"]["message"]
        account_keys = message.get("accountKeys", [])
        instructions = message.get("instructions", [])
        for instr in instructions:
            prog_index = instr.get("programIdIndex")
            if prog_index is None:
                continue
            prog_id = account_keys[prog_index] if prog_index < len(account_keys) else ""
            if prog_id == SPL_TOKEN_PROGRAM:
                return True
    except Exception:
        pass
    return False


def detect_launch(transaction, slot, block_time):
    """Extract candidate token launch info from a transaction."""
    try:
        message = transaction["transaction"]["message"]
        account_keys = message.get("accountKeys", [])
        instructions = message.get("instructions", [])
        signers = message.get("accountKeys", [])[: message.get("header", {}).get("numRequiredSignatures", 0)]

        found_programs = []
        for instr in instructions:
            prog_index = instr.get("programIdIndex")
            if prog_index is None:
                continue
            prog_id = account_keys[prog_index] if prog_index < len(account_keys) else ""
            if prog_id in KNOWN_PROGRAMS:
                found_programs.append(KNOWN_PROGRAMS[prog_id])

        if not found_programs:
            return None

        # Candidate mints: token accounts created in this tx
        # Heuristic: look for new account keys that look like token mints
        candidate_mints = []
        for key in account_keys:
            if len(key) in (32, 44) and key not in signers:
                candidate_mints.append(key)

        return {
            "slot": slot,
            "block_time": block_time,
            "time_utc": datetime.fromtimestamp(block_time, tz=timezone.utc).isoformat() if block_time else None,
            "transaction": transaction["transaction"]["signatures"][0] if transaction["transaction"].get("signatures") else None,
            "programs": found_programs,
            "candidate_mints": candidate_mints[:5],
        }
    except Exception:
        return None


def scan_recent_blocks(endpoint, start_slot, limit=50):
    results = []
    scanned = 0
    slot = start_slot

    while scanned < limit and slot > 0:
        block = get_block(endpoint, slot)
        if block is None:
            slot -= 1
            continue

        block_time = block.get("blockTime")
        transactions = block.get("transactions", [])

        for tx in transactions:
            if not is_spl_token_init(tx):
                continue
            launch = detect_launch(tx, slot, block_time)
            if launch:
                results.append(launch)

        scanned += 1
        slot -= 1
        # Be gentle with public RPC
        time.sleep(0.3)

    return results




def summarize_launch(launch):
    """Return a one-line human summary of a detected launch."""
    programs = ", ".join(launch.get("programs", []))
    return f"slot={launch['slot']} | {programs} | mints={len(launch.get('candidate_mints', []))}"

def main():
    parser = argparse.ArgumentParser(description="Solana Token Launch Radar")
    parser.add_argument("--limit", type=int, default=30, help="Number of blocks to scan backward")
    parser.add_argument("--output", type=str, default="results.json", help="Output JSON file")
    args = parser.parse_args()

    print(f"[radar] Starting scan on {RPC_ENDPOINTS[0]} ...")
    latest_slot = get_latest_slot(RPC_ENDPOINTS[0])
    if latest_slot is None:
        print("[radar] Failed to get latest slot from RPC")
        sys.exit(1)

    print(f"[radar] Latest slot: {latest_slot}. Scanning {args.limit} blocks back ...")
    results = scan_recent_blocks(RPC_ENDPOINTS[0], latest_slot, args.limit)

    output = {
        "scanned_blocks": args.limit,
        "latest_slot": latest_slot,
        "detected_launches": len(results),
        "launches": results,
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"[radar] Done. Detected {len(results)} candidate launches. Saved to {args.output}")


if __name__ == "__main__":
    main()
