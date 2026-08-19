import sys
import numpy as np
from netCDF4 import Dataset
import scipy.interpolate as interp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

missing_value = -99.9999

# Get input files from command line arguments
argvs = sys.argv
ncfile_fvcom_eri = argvs[1]
ncfile_fvcom_mhs = argvs[2]
ncfile_fvcom_sup = argvs[3]
ncfile_fvcom_ont = argvs[4]

# Read container file (cropped FV3 grid for the Great Lakes region)
ncfile = './out_fv3grid.nc'
fh = Dataset(ncfile, mode='a')
lakemask = fh.variables['glmask'][:]
erimask  = fh.variables['erimask'][:]
ontmask  = fh.variables['ontmask'][:]
supmask  = fh.variables['supmask'][:]
mhsmask  = fh.variables['mhsmask'][:]
tisfc    = fh.variables['tisfc'][:]
twsfc    = fh.variables['twsfc'][:]
aicec    = fh.variables['aice'][:]
vicec    = fh.variables['vice'][:]
tsfc     = fh.variables['tsfc'][:]
lon      = fh.variables['geolon'][:]
lat      = fh.variables['geolat'][:]
time     = fh.variables['time'][:]

# Build sorted time axis from the container file.
# time_sort_idx[i] = original index of the i-th smallest time value.
# time_sorted is written back to the file so the time coordinate is ascending.
time_sort_idx = np.argsort(time)
time_sorted   = time[time_sort_idx]
fh.variables['time'][:] = time_sorted

# -----------------------------------------------------------------------
# Load each lake's FVCOM output. If a file is missing or a variable is
# absent, fill with missing_value / zeros so concatenation still works.
# -----------------------------------------------------------------------

# Erie
try:
    fh_fvcom_eri   = Dataset(ncfile_fvcom_eri, mode='r')
    lon_fvcom_eri  = fh_fvcom_eri.variables['lon'][:]
    lat_fvcom_eri  = fh_fvcom_eri.variables['lat'][:]
    temp_fvcom_eri = fh_fvcom_eri.variables['temp'][:]
    eri_exist = True
except:
    lon_fvcom_eri  = np.array([missing_value])
    lat_fvcom_eri  = np.array([missing_value])
    temp_fvcom_eri = np.ones((len(time), 1, 1)) * missing_value
    tice_fvcom_eri = np.ones((len(time), 1))    * missing_value
    aice_fvcom_eri = np.ones((len(time), 1))    * missing_value
    vice_fvcom_eri = np.ones((len(time), 1))    * missing_value
    eri_exist = False
if eri_exist:
    try:
        tice_fvcom_eri = fh_fvcom_eri.variables['tsfc'][:]
        aice_fvcom_eri = fh_fvcom_eri.variables['aice'][:]
        vice_fvcom_eri = fh_fvcom_eri.variables['vice'][:]
    except:
        tice_fvcom_eri = np.zeros((len(time), len(lon_fvcom_eri)))
        aice_fvcom_eri = np.zeros((len(time), len(lon_fvcom_eri)))
        vice_fvcom_eri = np.zeros((len(time), len(lon_fvcom_eri)))

# Michigan-Huron
try:
    fh_fvcom_mhs   = Dataset(ncfile_fvcom_mhs, mode='r')
    lon_fvcom_mhs  = fh_fvcom_mhs.variables['lon'][:]
    lat_fvcom_mhs  = fh_fvcom_mhs.variables['lat'][:]
    temp_fvcom_mhs = fh_fvcom_mhs.variables['temp'][:]
    mhs_exist = True
except:
    lon_fvcom_mhs  = np.array([missing_value])
    lat_fvcom_mhs  = np.array([missing_value])
    temp_fvcom_mhs = np.ones((len(time), 1, 1)) * missing_value
    tice_fvcom_mhs = np.ones((len(time), 1))    * missing_value
    aice_fvcom_mhs = np.ones((len(time), 1))    * missing_value
    vice_fvcom_mhs = np.ones((len(time), 1))    * missing_value
    mhs_exist = False
if mhs_exist:
    try:
        tice_fvcom_mhs = fh_fvcom_mhs.variables['tsfc'][:]
        aice_fvcom_mhs = fh_fvcom_mhs.variables['aice'][:]
        vice_fvcom_mhs = fh_fvcom_mhs.variables['vice'][:]
    except:
        tice_fvcom_mhs = np.zeros((len(time), len(lon_fvcom_mhs)))
        aice_fvcom_mhs = np.zeros((len(time), len(lon_fvcom_mhs)))
        vice_fvcom_mhs = np.zeros((len(time), len(lon_fvcom_mhs)))

# Superior
try:
    fh_fvcom_sup   = Dataset(ncfile_fvcom_sup, mode='r')
    lon_fvcom_sup  = fh_fvcom_sup.variables['lon'][:]
    lat_fvcom_sup  = fh_fvcom_sup.variables['lat'][:]
    temp_fvcom_sup = fh_fvcom_sup.variables['temp'][:]
    sup_exist = True
except:
    lon_fvcom_sup  = np.array([missing_value])
    lat_fvcom_sup  = np.array([missing_value])
    temp_fvcom_sup = np.ones((len(time), 1, 1)) * missing_value
    tice_fvcom_sup = np.ones((len(time), 1))    * missing_value
    aice_fvcom_sup = np.ones((len(time), 1))    * missing_value
    vice_fvcom_sup = np.ones((len(time), 1))    * missing_value
    sup_exist = False
if sup_exist:
    try:
        tice_fvcom_sup = fh_fvcom_sup.variables['tsfc'][:]
        aice_fvcom_sup = fh_fvcom_sup.variables['aice'][:]
        vice_fvcom_sup = fh_fvcom_sup.variables['vice'][:]
    except:
        tice_fvcom_sup = np.zeros((len(time), len(lon_fvcom_sup)))
        aice_fvcom_sup = np.zeros((len(time), len(lon_fvcom_sup)))
        vice_fvcom_sup = np.zeros((len(time), len(lon_fvcom_sup)))

# Ontario
try:
    fh_fvcom_ont   = Dataset(ncfile_fvcom_ont, mode='r')
    lon_fvcom_ont  = fh_fvcom_ont.variables['lon'][:]
    lat_fvcom_ont  = fh_fvcom_ont.variables['lat'][:]
    temp_fvcom_ont = fh_fvcom_ont.variables['temp'][:]
    ont_exist = True
except:
    lon_fvcom_ont  = np.array([missing_value])
    lat_fvcom_ont  = np.array([missing_value])
    temp_fvcom_ont = np.ones((len(time), 1, 1)) * missing_value
    tice_fvcom_ont = np.ones((len(time), 1))    * missing_value
    aice_fvcom_ont = np.ones((len(time), 1))    * missing_value
    vice_fvcom_ont = np.ones((len(time), 1))    * missing_value
    ont_exist = False
if ont_exist:
    try:
        tice_fvcom_ont = fh_fvcom_ont.variables['tsfc'][:]
        aice_fvcom_ont = fh_fvcom_ont.variables['aice'][:]
        vice_fvcom_ont = fh_fvcom_ont.variables['vice'][:]
    except:
        tice_fvcom_ont = np.zeros((len(time), len(lon_fvcom_ont)))
        aice_fvcom_ont = np.zeros((len(time), len(lon_fvcom_ont)))
        vice_fvcom_ont = np.zeros((len(time), len(lon_fvcom_ont)))

print(eri_exist, mhs_exist, sup_exist, ont_exist)
print('array shapes')
print(temp_fvcom_eri.shape)
print(temp_fvcom_mhs.shape)
print(temp_fvcom_sup.shape)
print(temp_fvcom_ont.shape)

# After reading all four lakes, before concatenating, trim to common time length
t_eri = temp_fvcom_eri.shape[0]
t_mhs = temp_fvcom_mhs.shape[0]
t_sup = temp_fvcom_sup.shape[0]
t_ont = temp_fvcom_ont.shape[0]
t_min = min(t_eri, t_mhs, t_sup, t_ont)

if not (t_eri == t_mhs == t_sup == t_ont):
    print(f"WARNING: time dimension mismatch! eri={t_eri} mhs={t_mhs} sup={t_sup} ont={t_ont}")
    print(f"  Trimming all to t_min={t_min}")
    temp_fvcom_eri  = temp_fvcom_eri[:t_min]
    tice_fvcom_eri  = tice_fvcom_eri[:t_min]
    aice_fvcom_eri  = aice_fvcom_eri[:t_min]
    vice_fvcom_eri  = vice_fvcom_eri[:t_min]
    temp_fvcom_mhs  = temp_fvcom_mhs[:t_min]
    tice_fvcom_mhs  = tice_fvcom_mhs[:t_min]
    aice_fvcom_mhs  = aice_fvcom_mhs[:t_min]
    vice_fvcom_mhs  = vice_fvcom_mhs[:t_min]
    temp_fvcom_sup  = temp_fvcom_sup[:t_min]
    tice_fvcom_sup  = tice_fvcom_sup[:t_min]
    aice_fvcom_sup  = aice_fvcom_sup[:t_min]
    vice_fvcom_sup  = vice_fvcom_sup[:t_min]
    temp_fvcom_ont  = temp_fvcom_ont[:t_min]
    tice_fvcom_ont  = tice_fvcom_ont[:t_min]
    aice_fvcom_ont  = aice_fvcom_ont[:t_min]
    vice_fvcom_ont  = vice_fvcom_ont[:t_min]
    time            = time[:t_min]

# -----------------------------------------------------------------------
# Concatenate all lakes into single arrays
# -----------------------------------------------------------------------
lon_fvcom0  = np.concatenate([lon_fvcom_eri,  lon_fvcom_mhs,  lon_fvcom_sup,  lon_fvcom_ont])
lat_fvcom0  = np.concatenate([lat_fvcom_eri,  lat_fvcom_mhs,  lat_fvcom_sup,  lat_fvcom_ont])
temp_fvcom0 = np.concatenate((temp_fvcom_eri, temp_fvcom_mhs, temp_fvcom_sup, temp_fvcom_ont), axis=2)
tice_fvcom0 = np.concatenate((tice_fvcom_eri, tice_fvcom_mhs, tice_fvcom_sup, tice_fvcom_ont), axis=1)
aice_fvcom0 = np.concatenate((aice_fvcom_eri, aice_fvcom_mhs, aice_fvcom_sup, aice_fvcom_ont), axis=1)
vice_fvcom0 = np.concatenate((vice_fvcom_eri, vice_fvcom_mhs, vice_fvcom_sup, vice_fvcom_ont), axis=1)

lon_fvcom  = np.ma.masked_where(lon_fvcom0  == missing_value, lon_fvcom0)
lat_fvcom  = np.ma.masked_where(lat_fvcom0  == missing_value, lat_fvcom0)
temp_fvcom = np.ma.masked_where(temp_fvcom0 == missing_value, temp_fvcom0)
tice_fvcom = np.ma.masked_where(tice_fvcom0 == missing_value, tice_fvcom0)
aice_fvcom = np.ma.masked_where(aice_fvcom0 == missing_value, aice_fvcom0)
vice_fvcom = np.ma.masked_where(vice_fvcom0 == missing_value, vice_fvcom0)

# -----------------------------------------------------------------------
# Time-matching and interpolation
#
# Three index concepts:
#   out_idx   - position in the sorted output arrays (0, 1, 2, ...)
#   nn        - original unsorted position in the container file
#   fvcom_idx - position in the FVCOM arrays matched by time value
#               (handles independent scrambling in FVCOM vs container)
# -----------------------------------------------------------------------
time_fvcom = np.array(time)   # unsorted original container time values

# Pre-allocate output arrays (sorted time order)
twsfc_out = np.full_like(twsfc, missing_value)
tisfc_out  = np.full_like(tisfc,  missing_value)
aicec_out  = np.full_like(aicec,  missing_value)
vicec_out  = np.full_like(vicec,  missing_value)
tsfc_out   = np.full_like(tsfc,   missing_value)

lon_wrfsubset = lon
lat_wrfsubset = lat

for out_idx, nn in enumerate(time_sort_idx):

    t_val     = time_sorted[out_idx]
    fvcom_idx = int(np.argmin(np.abs(time_fvcom - t_val)))
    print(out_idx, 'container_idx=', nn, 'fvcom_idx=', fvcom_idx, 'time=', str(t_val))

    # Read FVCOM at the time-matched index
    twsfc_fvcom = np.array(temp_fvcom[fvcom_idx, 0, :])
    tisfc_fvcom = np.array(tice_fvcom[fvcom_idx, :])
    aicec_fvcom = np.array(aice_fvcom[fvcom_idx, :])
    vicec_fvcom = np.array(vice_fvcom[fvcom_idx, :])

    # Interpolate FVCOM unstructured grid -> FV3 structured grid
    twsfc_wrf = interp.griddata((lon_fvcom, lat_fvcom), twsfc_fvcom,
                                (lon_wrfsubset, lat_wrfsubset), method='nearest')
    tisfc_wrf = interp.griddata((lon_fvcom, lat_fvcom), tisfc_fvcom,
                                (lon_wrfsubset, lat_wrfsubset), method='nearest')
    aicec_wrf = interp.griddata((lon_fvcom, lat_fvcom), aicec_fvcom,
                                (lon_wrfsubset, lat_wrfsubset), method='nearest')
    vicec_wrf = interp.griddata((lon_fvcom, lat_fvcom), vicec_fvcom,
                                (lon_wrfsubset, lat_wrfsubset), method='nearest')

    # Mask points outside the Great Lakes
    twsfc_wrf[lakemask == 0.] = missing_value
    tisfc_wrf[lakemask == 0.] = missing_value
    aicec_wrf[lakemask == 0.] = missing_value
    vicec_wrf[lakemask == 0.] = missing_value

    # Mask individual lakes whose FVCOM file was unavailable
    if not eri_exist:
        twsfc_wrf[erimask == 1.] = missing_value
        tisfc_wrf[erimask == 1.] = missing_value
        aicec_wrf[erimask == 1.] = missing_value
        vicec_wrf[erimask == 1.] = missing_value
    if not mhs_exist:
        twsfc_wrf[mhsmask == 1.] = missing_value
        tisfc_wrf[mhsmask == 1.] = missing_value
        aicec_wrf[mhsmask == 1.] = missing_value
        vicec_wrf[mhsmask == 1.] = missing_value
    if not sup_exist:
        twsfc_wrf[supmask == 1.] = missing_value
        tisfc_wrf[supmask == 1.] = missing_value
        aicec_wrf[supmask == 1.] = missing_value
        vicec_wrf[supmask == 1.] = missing_value
    if not ont_exist:
        twsfc_wrf[ontmask == 1.] = missing_value
        tisfc_wrf[ontmask == 1.] = missing_value
        aicec_wrf[ontmask == 1.] = missing_value
        vicec_wrf[ontmask == 1.] = missing_value

    # Write into sorted output slot
    twsfc_out[out_idx, :, :] = twsfc_wrf
    tisfc_out[out_idx,  :, :] = tisfc_wrf
    aicec_out[out_idx,  :, :] = aicec_wrf
    vicec_out[out_idx,  :, :] = vicec_wrf
    tsfc_out[out_idx,   :, :] = twsfc_wrf * (1.0 - aicec_wrf) + tisfc_wrf * aicec_wrf

# Write all sorted output arrays to the NetCDF container
fh.variables['twsfc'][:] = twsfc_out
fh.variables['tisfc'][:] = tisfc_out
fh.variables['aice'][:] = aicec_out
fh.variables['vice'][:] = vicec_out
fh.variables['tsfc'][:] = tsfc_out

fh.close()

if eri_exist:
    fh_fvcom_eri.close()
if mhs_exist:
    fh_fvcom_mhs.close()
if sup_exist:
    fh_fvcom_sup.close()
if ont_exist:
    fh_fvcom_ont.close()

print('interp_FVCOM.py completed successfully')
