"""
analyse.py — Sheffield air quality analysis: 2015–2024

Question: Is Sheffield's air getting cleaner, and does Tinsley
(M1 corridor) still lag the city centre?

Produces three figures in figures/:
  fig1_annual_trend.png  — annual mean NO2 + PM2.5 with WHO / UK limit lines
  fig2_seasonality.png   — monthly climatology, both sites, NO2 + PM2.5
  fig3_site_gap.png      — Tinsley minus Devonshire Green, annual delta NO2

Usage:
    python src/analyse.py

Reads:  data/daily_means.csv
Writes: figures/fig1_annual_trend.png
        figures/fig2_seasonality.png
        figures/fig3_site_gap.png
        data/annual_summary.csv   (key numbers table)
"""

from pathlib import Path
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

warnings.filterwarnings("ignore", category=FutureWarning)

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# WHO (2021) and UK statutory limits used as reference lines
# ---------------------------------------------------------------------------
LIMITS = {
    "NO2": {
        "WHO_annual": 10,   # WHO 2021 guideline: 10 µg/m³ annual mean
        "UK_annual": 40,    # UK legal limit: 40 µg/m³ annual mean
    },
    "PM25": {
        "WHO_annual": 5,    # WHO 2021 guideline: 5 µg/m³ annual mean
        "UK_annual": 20,    # UK objective: 20 µg/m³ (transitional target)
    },
}

SITE_LABELS = {
    "SHDG": "Devonshire Green (city centre)",
    "SHE": "Tinsley (M1 corridor)",
}

SITE_COLOURS = {
    "SHDG": "#1f77b4",
    "SHE": "#d62728",
}

# ---------------------------------------------------------------------------

def load_daily() -> pd.DataFrame:
    path = DATA_DIR / "daily_means.csv"
    df = pd.read_csv(path, parse_dates=["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    return df


def annual_means(df: pd.DataFrame) -> pd.DataFrame:
    """Annual mean per site, require ≥80% hourly completeness proxy
    (daily means already averaged; we just take mean of daily means per year)."""
    agg = (df.groupby(["site", "year"])
             .agg(
                 NO2_mean=("NO2_mean", "mean"),
                 PM25_mean=("PM25_mean", "mean"),
                 n_days=("NO2_mean", "count"),
             )
             .reset_index())
    # flag years with <270 valid days as low-completeness
    agg["completeness_ok"] = agg["n_days"] >= 270
    return agg


def monthly_climatology(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby(["site", "month"])
              .agg(NO2_mean=("NO2_mean", "mean"),
                   PM25_mean=("PM25_mean", "mean"))
              .reset_index())


# ---------------------------------------------------------------------------
# Figure 1 — Annual trend
# ---------------------------------------------------------------------------

def fig_annual_trend(ann: pd.DataFrame):
    fig, axes = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    fig.suptitle("Sheffield Air Quality Trend 2015–2024\n"
                 "Source: DEFRA AURN (Open Government Licence v3.0)",
                 fontsize=12, y=0.98)

    pollutants = [
        ("NO2_mean", "NO₂ (µg/m³)", LIMITS["NO2"]),
        ("PM25_mean", "PM2.5 (µg/m³)", LIMITS["PM25"]),
    ]

    for ax, (col, ylabel, lims) in zip(axes, pollutants):
        for site in ["SHDG", "SHE"]:
            sub = ann[ann["site"] == site].sort_values("year")
            # solid line for complete years, dotted for low-completeness
            ok = sub[sub["completeness_ok"]]
            low = sub[~sub["completeness_ok"]]
            ax.plot(ok["year"], ok[col],
                    marker="o", linewidth=2, markersize=5,
                    color=SITE_COLOURS[site], label=SITE_LABELS[site])
            if not low.empty:
                ax.plot(low["year"], low[col],
                        marker="x", linestyle=":", linewidth=1.5,
                        color=SITE_COLOURS[site], label=f"{SITE_LABELS[site]} (low data)")

        # limit lines
        ax.axhline(lims["WHO_annual"], color="darkorange", linestyle="--",
                   linewidth=1.2, label=f"WHO guideline ({lims['WHO_annual']} µg/m³)")
        ax.axhline(lims["UK_annual"], color="grey", linestyle=":",
                   linewidth=1.2, label=f"UK limit ({lims['UK_annual']} µg/m³)")
        ax.set_ylabel(ylabel, fontsize=10)
        ax.legend(fontsize=8, loc="upper right")
        ax.yaxis.set_minor_locator(mticker.AutoMinorLocator())
        ax.grid(which="major", alpha=0.3)
        ax.grid(which="minor", alpha=0.1)

    axes[-1].set_xlabel("Year", fontsize=10)
    axes[-1].set_xticks(sorted(ann["year"].unique()))
    axes[-1].tick_params(axis="x", rotation=45)

    fig.tight_layout()
    out = FIG_DIR / "fig1_annual_trend.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out.name}")


# ---------------------------------------------------------------------------
# Figure 2 — Monthly seasonality
# ---------------------------------------------------------------------------

def fig_seasonality(clim: pd.DataFrame):
    month_labels = ["Jan","Feb","Mar","Apr","May","Jun",
                    "Jul","Aug","Sep","Oct","Nov","Dec"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Monthly Climatology (2015–2024 average)\nSheffield AURN",
                 fontsize=12)

    polls = [("NO2_mean", "NO₂ (µg/m³)"), ("PM25_mean", "PM2.5 (µg/m³)")]
    for ax, (col, ylabel) in zip(axes, polls):
        for site in ["SHDG", "SHE"]:
            sub = clim[clim["site"] == site].sort_values("month")
            ax.plot(sub["month"], sub[col],
                    marker="o", linewidth=2, markersize=5,
                    color=SITE_COLOURS[site], label=SITE_LABELS[site])
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(month_labels, fontsize=9)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.legend(fontsize=9)
        ax.grid(alpha=0.3)

    fig.tight_layout()
    out = FIG_DIR / "fig2_seasonality.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out.name}")


# ---------------------------------------------------------------------------
# Figure 3 — Site gap (Tinsley − Devonshire Green), annual NO2
# ---------------------------------------------------------------------------

def fig_site_gap(ann: pd.DataFrame):
    pivot = ann.pivot(index="year", columns="site", values="NO2_mean")
    # Only rows where both sites have data
    pivot = pivot.dropna(subset=["SHDG", "SHE"])
    gap = pivot["SHE"] - pivot["SHDG"]

    fig, ax = plt.subplots(figsize=(9, 5))
    colours = ["#d62728" if g > 0 else "#1f77b4" for g in gap]
    ax.bar(gap.index, gap.values, color=colours, alpha=0.8)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Year", fontsize=10)
    ax.set_ylabel("NO₂ gap: Tinsley − Devonshire Green (µg/m³)", fontsize=10)
    ax.set_title("Does Tinsley (M1 corridor) still lag behind city centre?\n"
                 "Annual mean NO₂ difference", fontsize=12)
    for yr, val in gap.items():
        ax.text(yr, val + (0.3 if val >= 0 else -1.2),
                f"{val:+.1f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(gap.index)
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    out = FIG_DIR / "fig3_site_gap.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out.name}")


# ---------------------------------------------------------------------------
# Summary table
# ---------------------------------------------------------------------------

def print_and_save_summary(ann: pd.DataFrame):
    print("\n=== Annual summary ===")
    print(ann[["site", "year", "NO2_mean", "PM25_mean", "n_days", "completeness_ok"]]
          .to_string(index=False, float_format=lambda x: f"{x:.1f}"))

    # Key numbers
    shdg = ann[ann["site"] == "SHDG"].set_index("year")
    she = ann[ann["site"] == "SHE"].set_index("year")

    print("\n=== Headline numbers ===")
    if 2015 in shdg.index and 2024 in shdg.index:
        drop_shdg = shdg.loc[2015, "NO2_mean"] - shdg.loc[2024, "NO2_mean"]
        pct_shdg = 100 * drop_shdg / shdg.loc[2015, "NO2_mean"]
        print(f"Devonshire Green NO2: {shdg.loc[2015,'NO2_mean']:.1f} → "
              f"{shdg.loc[2024,'NO2_mean']:.1f} µg/m³ "
              f"({drop_shdg:.1f} µg/m³, -{pct_shdg:.0f}% in 10 years)")
    if 2015 in she.index and 2024 in she.index:
        drop_she = she.loc[2015, "NO2_mean"] - she.loc[2024, "NO2_mean"]
        pct_she = 100 * drop_she / she.loc[2015, "NO2_mean"]
        print(f"Tinsley NO2:          {she.loc[2015,'NO2_mean']:.1f} → "
              f"{she.loc[2024,'NO2_mean']:.1f} µg/m³ "
              f"({drop_she:.1f} µg/m³, -{pct_she:.0f}% in 10 years)")

    years_both = sorted(set(shdg.index) & set(she.index))
    if years_both:
        gaps = she.loc[years_both, "NO2_mean"] - shdg.loc[years_both, "NO2_mean"]
        print(f"Tinsley-vs-DG NO2 gap: "
              f"{gaps.iloc[0]:.1f} µg/m³ in {years_both[0]} → "
              f"{gaps.iloc[-1]:.1f} µg/m³ in {years_both[-1]}")

    ann.to_csv(DATA_DIR / "annual_summary.csv", index=False)
    print(f"\nSaved annual_summary.csv")


# ---------------------------------------------------------------------------

def main():
    df = load_daily()
    ann = annual_means(df)
    clim = monthly_climatology(df)

    fig_annual_trend(ann)
    fig_seasonality(clim)
    fig_site_gap(ann)
    print_and_save_summary(ann)


if __name__ == "__main__":
    main()
