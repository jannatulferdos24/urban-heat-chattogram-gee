"""Urban heat from Landsat 8/9 Collection 2 Level 2 in Google Earth Engine (Python API).

For each year it builds a cloud-masked seasonal median composite and computes
  * land surface temperature (LST, deg C) from ST_B10
  * NDVI (vegetation) and MNDWI (water)
  * mean LST by land-cover proxy class (green / built-up / water) and the
    surface urban heat island intensity  SUHI = LST(built-up) - LST(green)
  * Pearson correlation between NDVI and LST

Everything is written to outputs/ as CSV + PNG, and the final-year composite can be exported to Drive.

IMPORTANT: edit PROJECT, ROI and the season before running. Class thresholds are simple
index-based proxies (not a classified land-cover map); replace them with your own
classification for publication-grade work.

Usage:
    earthengine authenticate          # once
    python src/urban_heat_lst.py --project YOUR_GCP_PROJECT --start 2015 --end 2025
"""
import argparse
from pathlib import Path

import ee
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Approximate bounding box around Chattogram city [west, south, east, north]. EDIT to your study area.
ROI_COORDS = [91.72, 22.20, 91.95, 22.50]
SEASON = ("01-01", "03-31")     # dry season (Jan-Mar): fewer clouds. Edit to match your study.
MAX_CLOUD = 40                  # scene-level CLOUD_COVER (%)
SCALE = 30                      # metres
GREEN_NDVI, BUILT_NDVI = 0.40, 0.20   # NDVI thresholds for the class proxies


def mask_and_scale(img):
    """Mask cloud/shadow with QA_PIXEL and apply Collection 2 Level 2 scale factors."""
    qa = img.select("QA_PIXEL")
    clear = (qa.bitwiseAnd(1 << 1).eq(0)      # dilated cloud
             .And(qa.bitwiseAnd(1 << 3).eq(0))  # cloud
             .And(qa.bitwiseAnd(1 << 4).eq(0)))  # cloud shadow
    sr = (img.select(["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6"])
          .multiply(0.0000275).add(-0.2)
          .rename(["blue", "green", "red", "nir", "swir1"]))
    lst = img.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15).rename("LST")
    ndvi = sr.normalizedDifference(["nir", "red"]).rename("NDVI")
    mndwi = sr.normalizedDifference(["green", "swir1"]).rename("MNDWI")
    return (ee.Image.cat([lst, ndvi, mndwi]).updateMask(clear)
            .copyProperties(img, ["system:time_start"]))


def composite(roi, year):
    col = (ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
           .merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2"))      # LC09 exists from 2021 onward
           .filterBounds(roi)
           .filterDate(f"{year}-{SEASON[0]}", f"{year}-{SEASON[1]}")
           .filter(ee.Filter.lt("CLOUD_COVER", MAX_CLOUD))
           .map(mask_and_scale))
    return col.median().clip(roi), col.size()


def yearly_stats(roi, year):
    img, n = composite(roi, year)
    green = img.select("NDVI").gte(GREEN_NDVI)
    built = img.select("NDVI").lt(BUILT_NDVI).And(img.select("MNDWI").lt(0))
    water = img.select("MNDWI").gt(0)
    lst = img.select("LST")
    mean = lambda im: im.reduceRegion(ee.Reducer.mean(), roi, SCALE, maxPixels=1e9, bestEffort=True)
    corr = img.select(["NDVI", "LST"]).reduceRegion(
        ee.Reducer.pearsonsCorrelation(), roi, SCALE * 3, maxPixels=1e9, bestEffort=True)
    out = ee.Dictionary({
        "year": year, "n_scenes": n,
        "LST_mean": mean(lst).get("LST"),
        "LST_green": mean(lst.updateMask(green)).get("LST"),
        "LST_built": mean(lst.updateMask(built)).get("LST"),
        "LST_water": mean(lst.updateMask(water)).get("LST"),
        "NDVI_mean": mean(img.select("NDVI")).get("NDVI"),
        "corr_NDVI_LST": corr.get("correlation"),
    })
    return out.getInfo()


def main():
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True, help="Google Cloud project registered for Earth Engine")
    ap.add_argument("--start", type=int, default=2015)
    ap.add_argument("--end", type=int, default=2025)
    ap.add_argument("--export-last", action="store_true", help="export last-year LST/NDVI composite to Google Drive")
    a = ap.parse_args()

    ee.Initialize(project=a.project)
    roi = ee.Geometry.Rectangle(ROI_COORDS)
    out = root / "outputs"; out.mkdir(exist_ok=True)

    rows = []
    for y in range(a.start, a.end + 1):
        print("processing", y)
        rows.append(yearly_stats(roi, y))
    df = pd.DataFrame(rows)
    df["SUHI_built_minus_green"] = df["LST_built"] - df["LST_green"]
    df.round(3).to_csv(out / "urban_heat_yearly.csv", index=False)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    for col, lab in (("LST_built", "Built-up"), ("LST_green", "Green"), ("LST_water", "Water")):
        ax[0].plot(df.year, df[col], marker="o", label=lab)
    ax[0].set(xlabel="Year", ylabel="Mean LST (°C)", title="LST by surface class")
    ax[0].legend(frameon=False)
    ax[1].bar(df.year, df.SUHI_built_minus_green, color="#d1495b")
    ax[1].set(xlabel="Year", ylabel="SUHI (°C)", title="Built-up minus green LST")
    fig.savefig(out / "urban_heat_trends.png", dpi=200)

    if a.export_last:
        img, _ = composite(roi, a.end)
        ee.batch.Export.image.toDrive(image=img.select(["LST", "NDVI", "MNDWI"]), description=f"LST_NDVI_{a.end}",
                                      region=roi, scale=SCALE, maxPixels=1e9).start()
        print("export task started; check the Tasks tab at code.earthengine.google.com")


if __name__ == "__main__":
    main()
