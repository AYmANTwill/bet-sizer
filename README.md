# Bet Sizer

Compares three bet sizing strategies using Kelly Criterion mathematics. Demonstrates why **fractional Kelly (25%)** is the academic consensus for optimal bankroll growth under uncertainty.

## Strategies Compared

| Strategy | How It Works | Pros | Cons |
|----------|-------------|------|------|
| Fixed Stake | Always bet the same amount | Simple, predictable | Ignores edge size and bankroll |
| Full Kelly | Bet Kelly-optimal fraction | Maximum growth rate | Too aggressive, ruin risk |
| Fractional Kelly 25% | 25% of Full Kelly | Best risk/reward balance | Slightly slower growth |

## The Kelly Formula

```
fraction = (p * odds - 1) / (odds - 1)
```

- `p` = your model's estimated probability
- `odds` = bookmaker decimal odds
- If fraction is negative, don't bet (no edge)

## Quick Start

```bash
pip install -r requirements.txt
python simulator.py
```

## Key Findings

- Full Kelly grows fastest BUT has extreme drawdowns (can lose 50%+ of bankroll)
- Fractional Kelly at 25% captures most of the growth with much less risk
- Fixed stake is safe but leaves money on the table
- Over-betting relative to Kelly is ALWAYS worse than under-betting

## What I Learned

- Kelly Criterion mathematics and derivation
- Expected Value (+EV) as the foundation of profitable betting
- Risk management and bankroll preservation
- The relationship between edge, variance, and bet sizing
- Monte Carlo simulation for strategy comparison

## References

- Kelly (1956) — Original Kelly Criterion paper
- Uhrin et al. (2021) — Adaptive fractional Kelly as most robust choice
- Baker & McHale (2013) — Shrunken Kelly for parameter uncertainty

## License

MIT
