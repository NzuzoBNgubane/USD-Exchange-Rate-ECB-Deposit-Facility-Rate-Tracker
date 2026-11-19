# EUR/USD & ECB Policy Rate Tracker

A Python script (`Rate_Tracker.py`) that pulls daily EUR/USD spot rates, ECB policy rates, and US 2-year Treasury yields from FRED, caches series locally on disk, computes rate differentials and rolling correlations, and plots a three-panel macro chart.

## What It Does

* **Resilient FRED Ingestion (`fetch_fred_series`):** Downloads daily CSV series from FRED with retry backoff, configurable timeouts, and local caching in `fred_cache/` so repeated runs don't re-hit FRED or stall on transient timeouts.

* **Series Alignment & Feature Engineering (`build_tracker_dataset`):** Pulls `DEXUSEU` (EUR/USD), `ECBDFR` (ECB deposit facility rate), `ECBMRRFR` (ECB MRO rate), and `DGS2` (US 2-year yield), aligns dates, forward-fills step/holiday gaps, and calculates US 2Y minus ECB DFR differentials, MRO-DFR spreads, EUR/USD log returns, differential changes, and 126-day rolling correlations.

* **Three-Panel Visualization (`plot_tracker`):** Saves `eur_usd_ecb_tracker.png` showing EUR/USD spot, policy rates alongside the US 2Y minus ECB DFR differential, and the 126-day rolling correlation.

## Requirements

* Python 3.10+

* `numpy`

* `pandas`

* `matplotlib`

Install dependencies via:

```
pip install numpy pandas matplotlib

```

## Usage

Run the script directly to build the dataset from `2010-01-01` onward, print the latest snapshot, and save the chart:

```
python Rate_Tracker.py

```

### Example Output

```
Latest Date          : 2026-11-18
EUR/USD              : 1.0840
ECB Deposit Rate     : 2.50%
ECB MRO Rate         : 2.65%
US 2Y Yield          : 4.15%
US 2Y - ECB DFR      : +1.65 pp
Full-Sample Corr     : -0.642
Saved chart to: eur_usd_ecb_tracker.png

```

## Assumptions & Limitations

* **Forward-Filled Rates & Holidays:** Uses forward-filling on policy rates and US 2Y yields to align with EUR/USD trading dates, which carries forward the prior observation across non-trading days or publication lags.

* **Descriptive Co-Movement Only:** Tracks levels, spreads, and rolling correlations rather than a causal FX model or trading signal, since EUR/USD responds to growth expectations, risk sentiment, and flows beyond interest rate spreads.

* **Static Local Cache:** Once a series is saved in `fred_cache/`, subsequent runs read from disk unless you delete or refresh the cached CSV files.
