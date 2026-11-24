# EUR/USD & ECB Policy Rate Tracker

`Rate_Tracker.py` pulls daily EUR/USD spot rates, ECB policy rates, and US 2-year Treasury yields from FRED from `2010-01-01` onward, caches the raw series locally, computes rate spreads and rolling correlations, and outputs a three-panel chart (`eur_usd_ecb_tracker.png`).

## Overview

- `fetch_fred_series` pulls FRED CSV series with retry backoff and configurable timeouts, writing to `fred_cache/` so repeated runs don't re-hit FRED or stall on transient network hiccups.
- `build_tracker_dataset` aligns `DEXUSEU` (EUR/USD), `ECBDFR` (ECB deposit facility rate), `ECBMRRFR` (ECB MRO rate), and `DGS2` (US 2Y yield), forward-fills step/holiday gaps, and calculates US 2Y minus ECB DFR differentials, MRO-DFR spreads, EUR/USD log returns, spread changes, and 126-day rolling correlations.
- `plot_tracker` renders a three-panel summary (`eur_usd_ecb_tracker.png`) covering EUR/USD spot, policy rates alongside the US 2Y minus ECB DFR spread, and the 126-day rolling correlation.

## Setup

Requires Python 3.10+ with `numpy`, `pandas`, and `matplotlib`:

```bash
pip install numpy pandas matplotlib
```

## Run

```bash
python Rate_Tracker.py
```

Sample snapshot format:

```text
Latest Date          : 2026-11-18
EUR/USD              : 1.0840
ECB Deposit Rate     : 2.50%
ECB MRO Rate         : 2.65%
US 2Y Yield          : 4.15%
US 2Y - ECB DFR      : +1.65 pp
Full-Sample Corr     : -0.642
Saved chart to: eur_usd_ecb_tracker.png
```
