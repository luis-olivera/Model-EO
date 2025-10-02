import xarray as xr
import netCDF4
import numpy as np
import dask
import dask.array as dar
import rasterio
import geopandas as gpd
import time
import os, argparse

# Constants
RE = 6.371229E6  # Earth's radius in meters
start_time = time.time()

parser = argparse.ArgumentParser()
parser.add_argument("file", action="store", type=str, help="TIF file name ")
args = parser.parse_args()
file = args.file

# Dask config
num_workers=4
print('num_workers:',num_workers)
print('scheduler=threads')
dask.config.set(scheduler='threads', num_workers=num_workers)
# dask.config.set(scheduler='processes', num_workers=num_workers)

# Config
year = '2019'
resolution_name = '10m'
tstep = 0.1
region = 'Amazonia'
id_region = 'A02'
preProduct = "ESACCI-HRLC-L4-UNCERT-CL02"

# homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-{resolution_name}/tiles_5x5'
# patternFile = f'{preProduct}-{id_region}MOSAIC-{resolution_name}-P1Y-{year}_-57.05_-0.05'

homePath = os.path.dirname(file)
patternFile = os.path.basename(file).replace('.tif','')

# homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-{resolution_name}'
# patternFile = f'small_clip_UNCERT-CL02-A02MOSAIC-10m'

input_dbf = f'/home/surface6/olivera/HRLC/Data/Te_Classes_CCI_HRLC.vat.dbf'
input_tif = f'{homePath}/{patternFile}.tif'
output_nc = f'{homePath}/{patternFile}.nc'

# Read TIFF lazily
def read_tiff_lazy(input_tif):
    with rasterio.open(input_tif) as src:
        data = src.read(1)
        transform = src.transform
        crs = src.crs
        bounds = src.bounds
        res = src.res
    return data, transform, crs, bounds, res

# Load raster data using Dask
lazy_read_tiff = dask.delayed(read_tiff_lazy)(input_tif)
data, transform, crs, (left, bottom, right, top), res = dask.compute(lazy_read_tiff)[0]

# Prepare coordinates
lon = np.arange(left, right, res[0])
lat = np.arange(top, bottom, -res[1])  # Latitude is flipped

# Crop to match shape
data = data[:len(lat), :len(lon)]
lat = lat[:data.shape[0]]
lon = lon[:data.shape[1]]

# Convert to Dask array
sstep = res[0]
q = int(np.ceil(tstep / sstep))
data_dask = dar.from_array(data, chunks=(q, q))

# Wrap in xarray DataArray
da = xr.DataArray(data_dask, coords=[lat, lon], dims=['lat', 'lon'],
                  attrs={'transform': transform, 'crs': str(crs)})
da.name = 'lccs_class'

print("--- Create da xarray: %.2f minutes ---" % ((time.time()  - start_time) / 60))

# Attach DBF attributes
dbf_data = gpd.read_file(input_dbf)[["CODE", "DESCRIPT"]]
dbf_dict = dbf_data.to_dict(orient='list')
da.attrs.update(dbf_dict)
da.attrs['attribute_info'] = 'Information from DBF'
da.attrs['long_name'] = patternFile
da.attrs['time_coverage_duration'] = f'{year}-01-01:{year}-12-31'

# --- AGGREGATION PART ---
def get_latlon(da, tstep):
    lat_ini = np.round(da["lat"][0].values, 3)
    lat_end = np.round(da["lat"][-1].values, 3)
    lon_ini = np.round(da["lon"][0].values, 3)
    lon_end = np.round(da["lon"][-1].values, 3)
    print(f"Lat range: {lat_ini} to {lat_end}")    # Latitude range
    print(f"Lon range: {lon_ini} to {lon_end}")    # Longitude range
    tlat = np.arange(lat_ini - tstep/2., lat_end, -tstep)
    tlon = np.arange(lon_ini + tstep/2., lon_end, tstep)
    return tlat, tlon

tlat, tlon = get_latlon(da, tstep)

dictLC = {
    '0':  ['NoData','No data'],
    '10': ['TrEvBr','Tree cover evergreen broadleaf'],
    '20': ['TrEvNe','Tree cover evergreen needleleaf'],
    '30': ['TrDeBr','Tree cover deciduous broadleaf'],
    '40': ['TrDeNe','Tree cover deciduous needleleaf'],
    '50': ['ShEv','Shrub cover evergreen'],
    '60': ['ShDe','Shrub cover deciduous'],
    '70': ['Grass','Grasslands'],
    '80': ['Crop','Croplands'],
    '90': ['Wood_flood','Woody vegetation acquatic or regularly flooded'],
    '100':['Grass_flood','Grassland vegetation acquatic or regularly flooded'],
    '110':['LichMoss','Lichens and mosses'],
    '120':['Bare','Bare areas'],
    '130':['BuiltUp','Built-up'],
    '140':['Water','Open water'],
    '141':['WaterSeason','Open water seasonal'],
    '142':['WaterPerm','Open water permanent'],
    '150':['SnowIce','Permanent snow and/or ice'],
}

pfts = da.attrs['CODE']
pfts_name = da.attrs['DESCRIPT']


def aggregate_pft(pft):
    tdata = np.full((len(tlat), len(tlon)), np.nan)
    lc_mask = (da == pft)

#     tdata = lc_mask.coarsen(lat=q, lon=q, boundary='pad').mean()

    max_lat, max_lon = da.shape

    for ilat in range(len(tlat)):
        for ilon in range(len(tlon)):
            row_start = ilat * q
            row_end = min((ilat + 1) * q, max_lat)
            col_start = ilon * q
            col_end = min((ilon + 1) * q, max_lon)

            block = lc_mask[row_start:row_end, col_start:col_end].values

            if block.size > 0:
                tdata[ilat, ilon] = block.sum() / block.size

    var_name = dictLC.get(str(pft), [f"pft_{pft}"])[0]
    return var_name, tdata

# Dask compute
lazy_pft_aggregation = [dask.delayed(aggregate_pft)(pft) for pft in pfts]
pft_results = dask.compute(*lazy_pft_aggregation)

# Write output NetCDF
output_file = output_nc.replace(f"-{resolution_name}-", f"-{tstep}deg-")
ncout = netCDF4.Dataset(output_file, "w")
ncout.createDimension("lat", len(tlat))
ncout.createDimension("lon", len(tlon))
ncout.createVariable("lat", "f4", ("lat",))
ncout.createVariable("lon", "f4", ("lon",))
ncout.variables["lat"][:] = tlat
ncout.variables["lon"][:] = tlon

for var_name, tdata in pft_results:
    print(f"Writing {var_name}")
    ncout.createVariable(var_name, "f4", ("lat", "lon"))
    ncout.variables[var_name][:] = tdata

ncout.close()
print("Aggregated file:",output_file)
print("--- Total processing time: %.2f minutes ---" % ((time.time() - start_time) / 60))