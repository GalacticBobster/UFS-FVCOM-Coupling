import os
import boto3
from botocore import UNSIGNED
from botocore.client import Config
from datetime import datetime

s3 = boto3.client(
    "s3",
    config=Config(signature_version=UNSIGNED),
    region_name="us-east-1",
)

bucket = "noaa-nos-ofs-pds"
cycle_labels = ["t00z", "t06z", "t12z", "t18z"]
forecast_steps = list(range(0, 6))
download_dir = "../downloads"
os.makedirs(download_dir, exist_ok=True)


# ── DIAGNOSTIC: run this first to discover real paths ──────────────────────
def list_bucket_paths(lake: str, date: datetime, max_keys: int = 30):
    """
    List whatever actually exists in the bucket for a given lake and date.
    Tries both known prefix styles so you can see which one matches.
    """
    year = date.strftime("%Y")
    mon  = date.strftime("%m")
    day  = date.strftime("%d")
    ymd  = date.strftime("%Y%m%d")

    candidate_prefixes = [
        f"{lake}/netcdf/{year}/{mon}/{day}/",   # modern per-day layout
        f"{lake}/netcdf/{year}{mon}/",           # older YYYYMM flat layout
        f"{lake}.{ymd}/",                        # date-folder layout (e.g. loofs.20220109/)
        f"{lake}/",                              # top-level fallback
    ]

    for prefix in candidate_prefixes:
        print(f"\n--- Listing s3://{bucket}/{prefix} ---")
        paginator = s3.get_paginator("list_objects_v2")
        count = 0
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                #print(" ", obj["Key"])
                count += 1
                if count >= max_keys:
                    print(f"  ... (stopped after {max_keys} results)")
                    break
            if count >= max_keys:
                break
        if count == 0:
            print("  (no objects found)")


# ── UNIFIED DOWNLOADER ─────────────────────────────────────────────────────
# Filename pattern confirmed from THREDDS URL:
#   nos.{lake}.fields.n{step:03d}.{ymd}.{cyc}.nc
# S3 key pattern (for modern FVCOM-based lakes like leofs, lmhofs):
#   {lake}/netcdf/{YYYY}/{MM}/{DD}/nos.{lake}.fields.n{step:03d}.{ymd}.{cyc}.nc
#
# LOOFS/LSOFS pre-Oct-2022 used a *legacy POM* system with a different layout.
# Run list_bucket_paths() to discover the exact prefix before downloading.

def download_ofs_for_date(lake: str, date: datetime,
                          prefix_style: str = "per_day",
                          step_prefix: str = "n"):
    """
    Generic downloader.

    prefix_style:
      'per_day'   →  {lake}/netcdf/{YYYY}/{MM}/{DD}/       (LEOFS, LMHOFS, new LOOFS/LSOFS)
      'per_month' →  {lake}/netcdf/{YYYYMM}/               (some older lakes)
      'date_dir'  →  {lake}.{YYYYMMDD}/                    (legacy LOOFS/LSOFS pre-2022)

    step_prefix: 'n' for nowcast steps, 'f' for forecast steps
    """
    year = date.strftime("%Y")
    mon  = date.strftime("%m")
    day  = date.strftime("%d")
    ymd  = date.strftime("%Y%m%d")

    if prefix_style == "per_day":
        prefix_dir = f"{lake}/netcdf/{year}/{mon}/{day}/"
    elif prefix_style == "per_month":
        prefix_dir = f"{lake}/netcdf/{year}{mon}/"
    elif prefix_style == "date_dir":
        prefix_dir = f"{lake}.{ymd}/"
    else:
        raise ValueError(f"Unknown prefix_style: {prefix_style}")

    for cyc in cycle_labels:
        for step in forecast_steps:
            step_str = f"{step:03d}"
            #fname = f"nos.{lake}.fields.{step_prefix}{step_str}.{ymd}.{cyc}.nc"
            #lsofs.t18z.20241119.fields.n000.nc
            fname = f"{lake}.{cyc}.{ymd}.fields.{step_prefix}{step_str}.nc"
            key   = prefix_dir + fname
            local_path = os.path.join(download_dir, fname)

            print(f"Trying  s3://{bucket}/{key}")
            try:
                s3.download_file(bucket, key, local_path)
                print("  ✓ Saved:", local_path)
            except s3.exceptions.ClientError as e:
                code = e.response["Error"]["Code"]
                print(f"  ✗ {code}: {key}")
            except Exception as e:
                print(f"  ✗ Failed: {e}")


def download_leofs_for_date(date: datetime):
    # Modern FVCOM, per-day layout, nowcast steps
    download_ofs_for_date("leofs", date, prefix_style="per_day", step_prefix="n")

def download_lmhofs_for_date(date: datetime):
    # Modern FVCOM, per-day layout, nowcast steps
    download_ofs_for_date("lmhofs", date, prefix_style="per_day", step_prefix="n")

def download_lsofs_for_date(date: datetime):
    # Legacy POM (pre-Oct 2022) → date_dir style; new FVCOM → per_day
    # Jan 2022 is still the old system, so try date_dir first
    download_ofs_for_date("lsofs", date, prefix_style="date_dir", step_prefix="n")

def download_loofs_for_date(date: datetime):
    # Legacy POM (pre-Oct 2022) → date_dir style; new FVCOM → per_day
    download_ofs_for_date("loofs", date, prefix_style="date_dir", step_prefix="n")


if __name__ == "__main__":
    dt = datetime(2025, 12, 27)

    # ── Step 1: run diagnostics first to confirm actual paths ──
    print("=" * 60)
    print("LOOFS diagnostic listing:")
    list_bucket_paths("loofs", dt)

    print("=" * 60)
    print("LSOFS diagnostic listing:")
    list_bucket_paths("lsofs", dt)

    # ── Step 2: once paths are confirmed, run downloads ──
    download_leofs_for_date(dt)
    download_lsofs_for_date(dt)
    download_lmhofs_for_date(dt)
    download_loofs_for_date(dt)
