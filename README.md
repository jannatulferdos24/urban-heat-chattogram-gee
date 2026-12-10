# Urban Heat Analysis with Landsat 8/9 and Google Earth Engine

[![CI](https://github.com/jannatulferdos24/urban-heat-chattogram-gee/actions/workflows/ci.yml/badge.svg)](https://github.com/jannatulferdos24/urban-heat-chattogram-gee/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) <!-- after Zenodo: add [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) -->

Annual land surface temperature (LST) analysis for a city, built on **Landsat 8/9 Collection 2 Level 2**: cloud-masked seasonal composites, LST, NDVI and MNDWI, LST by surface class, a **surface urban heat island (SUHI) intensity** (built-up minus green LST) and the NDVI–LST correlation, for each year in a chosen period.

> **Status.** This code uses the Earth Engine Python API and needs an authenticated Earth Engine account. It was written against the public GEE datasets and checked for syntax, but **it has not been executed end-to-end by the author of this template**. Please run it once on your own account, check the output against your own reference data, and adjust the settings marked `EDIT`.

## What it computes (per year)
- Cloud/shadow-masked seasonal median of Landsat 8 and 9 (default Jan–Mar)
- LST in °C from `ST_B10` (scale 0.00341802, offset 149.0 K), NDVI, MNDWI
- Mean LST for green (NDVI ≥ 0.40), built-up (NDVI < 0.20 and MNDWI < 0) and water (MNDWI > 0) proxy classes
- SUHI = LST(built-up) − LST(green); Pearson correlation of NDVI and LST
- Output: `outputs/urban_heat_yearly.csv` and `outputs/urban_heat_trends.png`; optional GeoTIFF export of the last composite to Google Drive

## Quick start
```bash
pip install -r requirements.txt
earthengine authenticate
python src/urban_heat_lst.py --project YOUR_GCP_PROJECT --start 2015 --end 2025 [--export-last]
```
Edit at the top of `src/urban_heat_lst.py`: `ROI_COORDS` (default is an approximate box around Chattogram city), `SEASON`, `MAX_CLOUD` and the class thresholds.

## Notes and limitations
- The class thresholds are simple index-based proxies, not a classified land-cover map. Use your own classification for publication-grade work.
- Landsat thermal data are 100 m resampled to 30 m; interpret fine-scale patterns with care.
- If a year has no clear scenes the composite is empty and the script will fail for that year; widen `SEASON` or raise `MAX_CLOUD`.

## Data
Landsat 8/9 Collection 2 Level 2 (USGS, via Earth Engine: `LANDSAT/LC08/C02/T1_L2`, `LANDSAT/LC09/C02/T1_L2`).

## Continuous integration
GitHub Actions only checks that the scripts are valid Python (Earth Engine needs credentials, so the analysis itself is not run in CI). Conda users can run `conda env create -f environment.yml`.

## Citation
If you use this code, please cite it (a Zenodo DOI can be added after your first release):
> Ferdos, J. (2026). *Urban Heat Analysis with Landsat 8/9 and Google Earth Engine* [Software]. GitHub. https://github.com/jannatulferdos24/urban-heat-chattogram-gee

## License
MIT. See [LICENSE](LICENSE).

## Contact
Jannatul Ferdos · ferdos@hamdarduniversity.edu.bd · [Research website](https://sites.google.com/view/mjannatul-ferdos) · [ORCID](https://orcid.org/0009-0004-1106-4015)
