import os
import re
import boto3
import requests
from botocore import UNSIGNED
from botocore.client import Config
from datetime import datetime

s3 = boto3.client("s3", config=Config(signature_version=UNSIGNED), region_name="us-east-1")
bucket = "noaa-nos-ofs-pds"

cycle_labels   = ["t00z", "t06z", "t12z", "t18z"]
forecast_steps = list(range(0, 6))   # n000–n006
download_dir   = "../downloads"
os.makedirs(download_dir, exist_ok=True)

# S3 archive only holds recent data (confirmed ~Nov 2024 onwards)
S3_START = datetime(2024, 11, 19)

# FVCOM upgrade dates — before these, filenames use "nos.{lake}..." prefix
FVCOM_UPGRADE = {
    "leofs":  datetime(2022, 3, 29),   # approximate — adjust if needed
    "lmhofs": datetime(2022, 3, 29),   # approximate — adjust if needed
    "loofs":  datetime(2022, 10, 25),  # confirmed
    "lsofs":  datetime(2022, 10, 25),  # confirmed
}

# CO-OPS THREDDS: the authoritative historical archive
# URL pattern confirmed from your original example URL:
#   https://opendap.co-ops.nos.noaa.gov/thredds/catalog/NOAA/LEOFS/MODELS/2022/01/catalog.xml
# FileServer:
#   https://opendap.co-ops.nos.noaa.gov/thredds/fileServer/NOAA/LEOFS/MODELS/2022/01/{fname}
COOPS_BASE = "https://opendap.co-ops.nos.noaa.gov/thredds"


# ── Filename builders ──────────────────────────────────────────────────────

def get_fname(lake, cyc, ymd, step, date):
    """Return the correct filename based on pre/post FVCOM upgrade date."""
    s = f"{step:03d}"
    if date >= FVCOM_UPGRADE.get(lake, datetime(2099, 1, 1)):
        # Post-upgrade: {lake}.{cyc}.{ymd}.fields.n{step}.nc
        return f"{lake}.{cyc}.{ymd}.fields.n{s}.nc"
    else:
        # Pre-upgrade: nos.{lake}.fields.n{step}.{ymd}.{cyc}.nc
        return f"nos.{lake}.fields.n{s}.{ymd}.{cyc}.nc"


# ── S3 downloader (recent data only) ─────────────────────────────────────

def download_s3(lake, date):
    year, mon, day = date.strftime("%Y"), date.strftime("%m"), date.strftime("%d")
    ymd = date.strftime("%Y%m%d")
    for cyc in cycle_labels:
        for step in forecast_steps:
            fname = get_fname(lake, cyc, ymd, step, date)
            key   = f"{lake}/netcdf/{year}/{mon}/{day}/{fname}"
            local = os.path.join(download_dir, fname)
            print(f"  S3  {key}")
            try:
                s3.download_file(bucket, key, local)
                print(f"    ✓ {local}")
            except s3.exceptions.ClientError as e:
                print(f"    ✗ {e.response['Error']['Code']}")
            except Exception as e:
                print(f"    ✗ {e}")


# ── CO-OPS THREDDS downloader (historical data) ───────────────────────────

def coops_catalog_url(lake, year, mon):
    return f"{COOPS_BASE}/catalog/NOAA/{lake.upper()}/MODELS/{year}/{mon}/catalog.xml"

def coops_fileserver_base(lake, year, mon):
    return f"{COOPS_BASE}/fileServer/NOAA/{lake.upper()}/MODELS/{year}/{mon}/"

def list_coops_catalog(lake, year, mon):
    url = coops_catalog_url(lake, year, mon)
    print(f"  Catalog → {url}")
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return re.findall(r'name="([^"]+\.nc)"', r.text)

def download_coops(lake, date):
    year = date.strftime("%Y")
    mon  = date.strftime("%m")
    ymd  = date.strftime("%Y%m%d")

    try:
        all_files = list_coops_catalog(lake, year, mon)
    except requests.HTTPError as e:
        print(f"  ✗ Catalog HTTP error: {e}")
        return
    except Exception as e:
        print(f"  ✗ Catalog error: {e}")
        return

    if not all_files:
        print("  ! Catalog returned no .nc files at all")
        return

    # Filter to the specific date, desired cycles, and step range
    wanted_cyc   = set(cycle_labels)
    wanted_steps = {f"n{s:03d}" for s in forecast_steps}
    day_files = [
        f for f in all_files
        if ymd in f
        and any(c in f for c in wanted_cyc)
        and any(s in f for s in wanted_steps)
    ]

    if not day_files:
        print(f"  ! No files matched for {ymd}. Sample from catalog:")
        for f in all_files[:8]:
            print(f"      {f}")
        return

    base = coops_fileserver_base(lake, year, mon)
    for fname in sorted(day_files):
        local = os.path.join(download_dir, fname)
        print(f"  GET {base + fname}")
        try:
            with requests.get(base + fname, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(local, "wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
            size_mb = os.path.getsize(local) / 1e6
            print(f"    ✓ {fname}  ({size_mb:.1f} MB)")
        except Exception as e:
            print(f"    ✗ {e}")


# ── Smart dispatcher ───────────────────────────────────────────────────────

def download_for_date(lake, date):
    print(f"\n{'='*60}")
    print(f"  {lake.upper()}  {date.date()}")
    print(f"{'='*60}")
    if date >= S3_START:
        print("[S3] Within S3 archive window")
        download_s3(lake, date)
    else:
        print("[CO-OPS THREDDS] Historical data → querying CO-OPS")
        download_coops(lake, date)

def download_leofs_for_date(date):  download_for_date("leofs",  date)
def download_lmhofs_for_date(date): download_for_date("lmhofs", date)
def download_loofs_for_date(date):  download_for_date("loofs",  date)
def download_lsofs_for_date(date):  download_for_date("lsofs",  date)


if __name__ == "__main__":
    dt = datetime(2026, 1, 24)
    download_leofs_for_date(dt)
    download_lsofs_for_date(dt)
    download_lmhofs_for_date(dt)
    download_loofs_for_date(dt)
