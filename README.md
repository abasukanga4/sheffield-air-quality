# Sheffield Air Quality 2015–2024

**Is Sheffield's air getting cleaner, and does Tinsley (M1 corridor) still lag the city centre?**

## TL;DR

Yes — and the gap is closing faster than expected.

| Metric | 2015 | 2024 | Change |
|---|---|---|---|
| Devonshire Green NO₂ (annual mean) | 25.6 µg/m³ | 15.3 µg/m³ | **−40%** |
| Tinsley NO₂ (annual mean) | 33.1 µg/m³ | 17.5 µg/m³ | **−47%** |
| Tinsley vs city centre gap (NO₂) | +7.4 µg/m³ | +2.2 µg/m³ | **−70%** |

Both sites now sit below the UK legal limit (40 µg/m³) and the older WHO 2005 guideline (40 µg/m³), but remain well above the **WHO 2021 annual guideline of 10 µg/m³**. The sharpest single-year drop at both sites is 2019→2020 (COVID lockdown effect).

PM2.5 data is incomplete at Tinsley before 2022; by 2023–2024 both sites run near 7–8 µg/m³ annual mean, above the WHO 2021 guideline of 5 µg/m³.

## Question

Sheffield has two long-running AURN monitoring sites with distinct source profiles:

- **Devonshire Green** (city centre background) — residential/commercial, some traffic
- **Tinsley** (M1 motorway corridor, ~3 km north-east) — historically dominated by motorway and industrial sources

The question is whether the structural gap between them is narrowing alongside the city-wide improvement, or whether Tinsley is being left behind.

## Method

**Data:** DEFRA Automatic Urban and Rural Network (AURN) hourly data, both sites, 2015–2024. Fetched from the DEFRA openair pre-built RData CDN:

```
https://uk-air.defra.gov.uk/openair/R_data/{SITE}_{YEAR}.RData
```

Site codes: `SHDG` (Devonshire Green), `SHE` (Tinsley).

**Pipeline:**
1. `src/fetch.py` downloads 20 RData files (~450 KB each), parses them with the `rdata` Python package, and outputs `data/daily_means.csv` (daily averages of NO₂, PM2.5, PM10 per site — 7,306 rows, 367 KB).
2. `src/analyse.py` computes annual means, monthly climatology, and Tinsley−DG gap; produces three figures.

**Figures:**
- `fig1_annual_trend.png` — annual mean NO₂ and PM2.5 with WHO 2021 and UK statutory limit lines
- `fig2_seasonality.png` — monthly climatology averaged over the full period
- `fig3_site_gap.png` — Tinsley minus Devonshire Green annual NO₂ delta

## Limitations

1. **Only two sites.** AURN coverage represents two specific exposure types. Residential areas away from major roads are not captured.
2. **Measurement method changes.** DEFRA updated NOₓ analyser calibrations at some sites mid-period; step changes in the record may reflect instrument rather than air quality changes.
3. **Meteorology confounds.** Year-to-year variation is partly wind direction / mixing height; no meteorological detrending is applied here.
4. **2020 artefact.** The 2019→2020 drop is partly COVID lockdown; not representative of the long-term structural trend.
5. **Tinsley PM2.5 sparse before 2022.** Results for that pollutant at SHE pre-2022 are not included in the summary.
6. **SHDG 2021 and 2024 have <270 valid days** (flagged `completeness_ok=False` in `annual_summary.csv`); these figures should be treated with caution.

## Reproduce

```bash
# 1. Create virtual environment (outside project directory)
python3 -m venv /tmp/shef-venv
source /tmp/shef-venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download data (~10 MB total, ~2 minutes)
python src/fetch.py

# 4. Run analysis and generate figures
python src/analyse.py

# 5. Run tests
pytest tests/
```

Raw RData files are not committed (gitignored). `data/daily_means.csv` and `data/annual_summary.csv` are committed and sufficient to reproduce the figures without re-fetching.

## Source acknowledgement

Data from the UK Automatic Urban and Rural Network (AURN), operated by Ricardo Energy & Environment on behalf of Defra and the Devolved Administrations. Published under the Open Government Licence v3.0.
