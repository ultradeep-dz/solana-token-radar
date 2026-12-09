# Solana Token Launch Radar

![make.fun badge](https://make.fun/badge/token-radar-01.svg)
![rank badge](https://make.fun/badge/token-radar-01/ultradeep-dz/solana-token-radar/rank.svg)
![reward badge](https://make.fun/badge/token-radar-01/ultradeep-dz/solana-token-radar/reward.svg)

[View bounty on make.fun](https://make.fun/bounty/token-radar-01)

Detects and tracks new token launches on Solana using public RPC endpoints and Dex program logs.

## What it does

- Polls Solana RPC for recent blocks and transactions
- Filters for token initialization instructions (SPL Token `InitializeMint`)
- Detects new liquidity pools on Raydium / Pump.fun / Meteora
- Outputs a ranked list of candidate new tokens with mint address, timestamp, and source program

## Why it exists

Entry for **make.fun bounty: token-radar-01** — "Build the best token launch radar"
- Reward: $1,325 USDC (top 20 places paid)
- Deadline: 14 December 2026

## Disclaimer

Educational / research tool. Not financial advice. Solana RPC public endpoints are rate-limited; for production use a dedicated RPC node.

## Usage

```bash
python3 radar.py --limit 50 --output results.json
```

## Repository structure

```
solana-token-radar/
├── radar.py          # Main detection logic
├── requirements.txt  # Python dependencies
├── README.md         # This file
├── LICENSE           # MIT
└── .gitignore        # Python / environment
```
