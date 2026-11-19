from __future__ import annotations

import io
import time
import urllib.request
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
CACHE_DIR = Path("fred_cache")


def fetch_fred_series(
    series_id: str,
    start_date: str = "2010-01-01",
    timeout: int = 45,
    retries: int = 3,
    use_cache: bool = True,
) -> pd.Series:
    """Download a daily FRED series via CSV with retries and local disk caching."""
    CACHE_DIR.mkdir(exist_ok=True)
    cache_file = CACHE_DIR / f"{series_id}.csv"

    csv_text: str | None = None

    if use_cache and cache_file.exists():
        csv_text = cache_file.read_text(encoding="utf-8")
    else:
        url = FRED_CSV_URL.format(series_id=series_id)
        last_err: Exception | None = None

        for attempt in range(1, retries + 1):
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    csv_text = resp.read().decode("utf-8")

                if use_cache and csv_text:
                    cache_file.write_text(csv_text, encoding="utf-8")
                break
            except Exception as exc:
                last_err = exc
                if attempt < retries:
                    sleep_s = 2 ** attempt
                    print(f"[{series_id}] Attempt {attempt} failed ({exc}); retrying in {sleep_s}s...")
                    time.sleep(sleep_s)

        if csv_text is None:
            raise RuntimeError(f"Failed to fetch {series_id} after {retries} attempts.") from last_err

    df = pd.read_csv(io.StringIO(csv_text))
    date_col = df.columns[0]
    val_col = df.columns[1]

    df[date_col] = pd.to_datetime(df[date_col])
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    series = df.set_index(date_col)[val_col].sort_index()
    return series.loc[start_date:]


def build_tracker_dataset(start_date: str = "2010-01-01", use_cache: bool = True) -> pd.DataFrame:
    """Fetch, align, and engineer EUR/USD, ECB policy rates, and rate differential features."""
    eur_usd = fetch_fred_series("DEXUSEU", start_date=start_date, use_cache=use_cache).rename("eur_usd")
    ecb_dfr = fetch_fred_series("ECBDFR", start_date=start_date, use_cache=use_cache).rename("ecb_dfr")
    ecb_mro = fetch_fred_series("ECBMRRFR", start_date=start_date, use_cache=use_cache).rename("ecb_mro")
    us_2y = fetch_fred_series("DGS2", start_date=start_date, use_cache=use_cache).rename("us_2y")

    df = pd.concat([eur_usd, ecb_dfr, ecb_mro, us_2y], axis=1).sort_index()
    df[["ecb_dfr", "ecb_mro"]] = df[["ecb_dfr", "ecb_mro"]].ffill()

    df = df.dropna(subset=["eur_usd"]).copy()
    df["us_2y"] = df["us_2y"].ffill()

    df["us2y_minus_ecb_dfr"] = df["us_2y"] - df["ecb_dfr"]
    df["ecb_mro_minus_dfr_spread"] = df["ecb_mro"] - df["ecb_dfr"]

    df["eur_usd_log_ret"] = np.log(df["eur_usd"] / df["eur_usd"].shift(1))
    df["d_diff_2y"] = df["us2y_minus_ecb_dfr"].diff()
    df["rolling_corr_126d"] = (
        df["eur_usd"].rolling(126).corr(df["us2y_minus_ecb_dfr"])
    )

    return df


def plot_tracker(df: pd.DataFrame, output_path: str = "eur_usd_ecb_tracker.png") -> None:
    """Generate a 3-panel macro tracker chart."""
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(
        3, 1, figsize=(12, 9), sharex=True, gridspec_kw={"height_ratios": [1.2, 1.1, 0.9]}
    )

    axes[0].plot(df.index, df["eur_usd"], color="#1f4e78", linewidth=1.5, label="EUR/USD Spot (DEXUSEU)")
    axes[0].set_ylabel("USD per EUR")
    axes[0].set_title("EUR/USD vs. ECB Policy Rates & Rate Differentials", fontsize=13, fontweight="bold")
    axes[0].legend(loc="upper right")

    axes[1].step(
        df.index, df["ecb_dfr"], where="post", color="#2e7d32", linewidth=1.6, label="ECB Deposit Facility Rate (DFR)"
    )
    axes[1].step(
        df.index, df["ecb_mro"], where="post", color="#6a1b9a", linewidth=1.2, linestyle="--", label="ECB MRO Rate (Fixed Tender)"
    )
    axes[1].plot(
        df.index, df["us2y_minus_ecb_dfr"], color="#c62828", linewidth=1.3, alpha=0.85, label="US 2Y Yield − ECB DFR (pp)"
    )
    axes[1].axhline(0.0, color="black", linewidth=0.8, linestyle=":")
    axes[1].set_ylabel("Percent / pp")
    axes[1].legend(loc="upper left", ncol=2, fontsize=9)

    axes[2].plot(
        df.index, df["rolling_corr_126d"], color="#ef6c00", linewidth=1.4, label="126-Day Rolling Corr(EUR/USD, US2Y − ECB DFR)"
    )
    axes[2].axhline(0.0, color="black", linewidth=0.8, linestyle=":")
    axes[2].set_ylim(-1.05, 1.05)
    axes[2].set_ylabel("Correlation")
    axes[2].set_xlabel("Date")
    axes[2].legend(loc="lower left", fontsize=9)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)
    print(f"Saved chart to: {output_path}")


if __name__ == "__main__":
    data = build_tracker_dataset(start_date="2010-01-01", use_cache=True)
    latest = data.dropna(subset=["us2y_minus_ecb_dfr"]).iloc[-1]

    print(f"Latest Date          : {latest.name.date()}")
    print(f"EUR/USD              : {latest['eur_usd']:.4f}")
    print(f"ECB Deposit Rate     : {latest['ecb_dfr']:.2f}%")
    print(f"ECB MRO Rate         : {latest['ecb_mro']:.2f}%")
    print(f"US 2Y Yield          : {latest['us_2y']:.2f}%")
    print(f"US 2Y - ECB DFR      : {latest['us2y_minus_ecb_dfr']:+.2f} pp")
    print(f"Full-Sample Corr     : {data['eur_usd'].corr(data['us2y_minus_ecb_dfr']):.3f}")

    plot_tracker(data)