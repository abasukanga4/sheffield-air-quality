"""
Tests for Sheffield air quality analysis pipeline.

Run:  pytest tests/
"""

import math
from pathlib import Path
import pandas as pd
import pytest

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def daily():
    p = DATA_DIR / "daily_means.csv"
    if not p.exists():
        pytest.skip("daily_means.csv not present — run src/fetch.py first")
    return pd.read_csv(p, parse_dates=["date"])


@pytest.fixture(scope="session")
def annual(daily):
    """Replicate annual_means logic for testing."""
    df = daily.copy()
    df["year"] = df["date"].dt.year
    agg = (df.groupby(["site", "year"])
             .agg(NO2_mean=("NO2_mean", "mean"),
                  PM25_mean=("PM25_mean", "mean"),
                  n_days=("NO2_mean", "count"))
             .reset_index())
    agg["completeness_ok"] = agg["n_days"] >= 270
    return agg


# ---------------------------------------------------------------------------
# Data integrity tests
# ---------------------------------------------------------------------------

def test_daily_has_both_sites(daily):
    assert set(daily["site"].unique()) >= {"SHDG", "SHE"}, \
        "Expected both SHDG and SHE in daily_means.csv"


def test_date_range_covers_decade(daily):
    assert daily["date"].min().year <= 2015, "Data should start at or before 2015"
    assert daily["date"].max().year >= 2024, "Data should extend to at least 2024"


def test_no2_physically_plausible(daily):
    """NO2 concentrations should be positive and below 500 µg/m³ (extreme urban limit)."""
    valid = daily["NO2_mean"].dropna()
    assert (valid >= 0).all(), "Negative NO2 daily means found"
    assert (valid < 500).all(), "Implausibly high NO2 values found"


def test_pm25_physically_plausible(daily):
    valid = daily["PM25_mean"].dropna()
    assert (valid >= 0).all(), "Negative PM2.5 daily means found"
    assert (valid < 300).all(), "Implausibly high PM2.5 values found"


def test_no_duplicate_site_date(daily):
    dupes = daily.duplicated(subset=["site", "date"]).sum()
    assert dupes == 0, f"Found {dupes} duplicate (site, date) pairs"


# ---------------------------------------------------------------------------
# Analytical results tests
# ---------------------------------------------------------------------------

def test_no2_declining_shdg(annual):
    """NO2 at Devonshire Green must be lower in 2024 than in 2015 — that's the finding."""
    shdg = annual[annual["site"] == "SHDG"].set_index("year")
    assert shdg.loc[2024, "NO2_mean"] < shdg.loc[2015, "NO2_mean"], \
        "Expected declining NO2 at Devonshire Green 2015→2024"


def test_no2_declining_tinsley(annual):
    she = annual[annual["site"] == "SHE"].set_index("year")
    assert she.loc[2024, "NO2_mean"] < she.loc[2015, "NO2_mean"], \
        "Expected declining NO2 at Tinsley 2015→2024"


def test_tinsley_historically_higher_no2(annual):
    """Tinsley should have been higher than Devonshire Green in the early years."""
    pivot = annual.pivot(index="year", columns="site", values="NO2_mean")
    early_gap = pivot.loc[2015, "SHE"] - pivot.loc[2015, "SHDG"]
    assert early_gap > 0, \
        f"Expected Tinsley > Devonshire Green in 2015; gap={early_gap:.1f}"


def test_tinsley_gap_narrowing(annual):
    """The Tinsley vs DG gap should be smaller in 2024 than in 2015."""
    pivot = annual.pivot(index="year", columns="site", values="NO2_mean")
    gap_2015 = pivot.loc[2015, "SHE"] - pivot.loc[2015, "SHDG"]
    gap_2024 = pivot.loc[2024, "SHE"] - pivot.loc[2024, "SHDG"]
    assert gap_2024 < gap_2015, \
        f"Expected narrowing gap; 2015={gap_2015:.1f}, 2024={gap_2024:.1f}"


def test_annual_summary_csv_exists():
    p = DATA_DIR / "annual_summary.csv"
    assert p.exists(), "annual_summary.csv not found — run src/analyse.py"


def test_annual_summary_has_expected_columns():
    p = DATA_DIR / "annual_summary.csv"
    if not p.exists():
        pytest.skip("annual_summary.csv not present")
    df = pd.read_csv(p)
    for col in ["site", "year", "NO2_mean", "PM25_mean", "n_days"]:
        assert col in df.columns, f"Missing column: {col}"


# ---------------------------------------------------------------------------
# WHO limit awareness tests (not assertions about data — just guard against
# the constants in analyse.py being accidentally changed)
# ---------------------------------------------------------------------------

def test_who_no2_annual_limit():
    """WHO 2021 annual NO2 guideline is 10 µg/m³ — verify the constant."""
    from src.analyse import LIMITS
    assert LIMITS["NO2"]["WHO_annual"] == 10


def test_uk_no2_annual_limit():
    from src.analyse import LIMITS
    assert LIMITS["NO2"]["UK_annual"] == 40


def test_who_pm25_annual_limit():
    from src.analyse import LIMITS
    assert LIMITS["PM25"]["WHO_annual"] == 5
