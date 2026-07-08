"""
fetch.py — Download Sheffield AURN hourly data from DEFRA openair CDN.

Source: DEFRA UK-AIR / AURN openair pre-built RData files
Base URL: https://uk-air.defra.gov.uk/openair/R_data/<SITE>_<YEAR>.RData

Sites:
  SHDG — Sheffield Devonshire Green (city centre background)
         lat 53.378622, lon -1.478096
         https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00468

  SHE  — Sheffield Tinsley (M1 motorway corridor)
         lat 53.41058, lon -1.39614
         https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00186

Both sites are part of the Automatic Urban and Rural Network (AURN).
Data licence: Open Government Licence v3.0
             https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/

Usage:
    python src/fetch.py          # download 2015-2024, both sites
    python src/fetch.py --years 2022 2023 2024   # subset

Downloaded files are cached in data/raw/ to avoid repeat network hits.
RData files are excluded from git (.gitignore) — re-run fetch.py to reproduce.
Converted CSVs (one per site × year) ARE committed if small enough (<5 MB each).
"""

import argparse
import sys
from pathlib import Path
import requests
import rdata
import pandas as pd

# ---------------------------------------------------------------------------
BASE_URL = "https://uk-air.defra.gov.uk/openair/R_data/{site}_{year}.RData"
SITES = {
    "SHDG": "Sheffield Devonshire Green",
    "SHE": "Sheffield Tinsley",
}
DEFAULT_YEARS = list(range(2015, 2025))  # 2015–2024 inclusive
ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "data" / "raw"
CSV_DIR = ROOT / "data"
# ---------------------------------------------------------------------------


def download_rdata(site: str, year: int, dest: Path) -> Path:
    """Download one RData file; skip if already present."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        print(f"  [cached]  {dest.name}")
        return dest
    url = BASE_URL.format(site=site, year=year)
    print(f"  [fetch]   {url}")
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    dest.write_bytes(resp.content)
    return dest


def rdata_to_df(path: Path, site: str, year: int) -> pd.DataFrame:
    """Parse hourly RData frame; return tidy DataFrame with datetime index."""
    key = f"{site}_{year}"
    parsed = rdata.read_rda(str(path))
    df = parsed[key].copy()

    # 'date' column is a Unix timestamp (seconds since epoch) stored as float
    df["datetime"] = pd.to_datetime(df["date"], unit="s", utc=True)
    df = df.drop(columns=["date"])
    df = df.set_index("datetime").sort_index()
    df["site"] = site
    return df


def fetch_all(sites=None, years=None):
    """Download and convert all site × year combinations."""
    if sites is None:
        sites = list(SITES.keys())
    if years is None:
        years = DEFAULT_YEARS

    frames = []
    for site in sites:
        for year in years:
            dest = RAW_DIR / f"{site}_{year}.RData"
            try:
                download_rdata(site, year, dest)
                df = rdata_to_df(dest, site, year)
                frames.append(df)
                print(f"  [parsed]  {site} {year}: {len(df)} rows, "
                      f"NO2 mean={df['NO2'].mean():.1f} µg/m³")
            except Exception as exc:
                print(f"  [WARN]    {site} {year} failed: {exc}", file=sys.stderr)

    if not frames:
        raise RuntimeError("No data fetched — check network/site codes.")

    combined = pd.concat(frames).sort_index()
    # Save combined CSV (committed to repo — ~3–5 MB)
    out = CSV_DIR / "hourly_combined.csv"
    combined.to_csv(out)
    size_mb = out.stat().st_size / 1e6
    print(f"\nSaved {out.name}  ({size_mb:.1f} MB, {len(combined):,} rows)")
    return combined


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--years", nargs="+", type=int, default=DEFAULT_YEARS,
                        metavar="YEAR", help="Years to download (default 2015-2024)")
    parser.add_argument("--sites", nargs="+", choices=list(SITES.keys()),
                        default=list(SITES.keys()), metavar="SITE",
                        help="Site codes: SHDG, SHE (default: both)")
    args = parser.parse_args()
    fetch_all(sites=args.sites, years=args.years)


if __name__ == "__main__":
    main()
