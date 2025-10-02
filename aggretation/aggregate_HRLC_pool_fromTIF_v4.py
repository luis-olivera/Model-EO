import xarray as xr
import netCDF4
import numpy as np
import dask
import dask.array as dar
import rasterio
import geopandas as gpd
import time 
import os.path

# Constants
RE = 6.371229E6  # Earth's radius in meters

start_time = time.time()

### Define Test Zone ####################
""" To cut image from lat_offset + test_ini*q """
test_ini = 80
test_box = 4
test_box = "all"
### Define Test Zone ####################

# Configuring Dask
num_workers = 18
dask.config.set(scheduler='threads', num_workers=num_workers)

year = '2019'
resolution_name = '30m'
tstep = 0.1

# region = 'Sahel'
# id_region = 'A01'

# region = 'Amazonia'
# id_region = 'A02'

region = 'Siberia'
id_region = 'A03'

homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-{resolution_name}'
# patternFile = f'ESACCI-HRLC-L4-MAP-CL01-{id_region}MOSAIC-{resolution_name}-P1Y-{year}-fv01.2'
# patternFile = f'v2_ESACCI-HRLC-L4-MAP-CL01-{id_region}MOSAIC-{resolution_name}-P1Y-{year}-fv01.2'
patternFile = f'ESACCI-HRLC-L4-MAP-CL01-{id_region}MOSAIC-{resolution_name}-P1Y-{year}-fv01.2_to30m'

patternDBF = 'Te_Classes_CCI_HRLC.vat.dbf'
input_dbf = f'{homePath}/../{patternDBF}'
input_tif = f'{homePath}/{region}/{patternFile}.tif'
output_nc = f'{homePath}/{region}/{patternFile}.nc'

input_tfw = f'{homePath}/{region}/{patternFile}.TFW'

# Function to read TIFF lazily using Dask
def read_tiff_lazy(input_tif):
    with rasterio.open(input_tif) as src:
        data = src.read(1)  # Read the first band
        transform = src.transform
        crs = src.crs
        bounds = src.bounds
        res = src.res

    return data, transform, crs, bounds, res


#### IF SAHEL READ METADATA FROM TFW FILE ####
if region=='Sahel' and resolution_name=='30m':
    
    def read_tfw(tfw_file):
        with open(tfw_file, 'r') as file:
            lines = file.readlines()
            pixel_size_x = float(lines[0])  # Pixel size in X-direction
            rotation_term_1 = float(lines[1])  # Row rotation (typically 0)
            rotation_term_2 = float(lines[2])  # Column rotation (typically 0)
            pixel_size_y = float(lines[3])  # Pixel size in Y-direction (often negative)
            x_origin = float(lines[4])  # X-coordinate of upper-left pixel
            y_origin = float(lines[5])  # Y-coordinate of upper-left pixel
        return pixel_size_x, rotation_term_1, rotation_term_2, pixel_size_y, x_origin, y_origin


    # Read TFW information
    pixel_size_x, rotation_term_1, rotation_term_2, pixel_size_y, x_origin, y_origin = read_tfw(input_tfw)

    # Manually create an affine transformation based on the TFW values
    transform = Affine(
        pixel_size_x, rotation_term_1, x_origin,
        rotation_term_2, pixel_size_y, y_origin
    )

    # Function to read TIFF lazily using Dask
    def read_tiff_lazy(input_tif):
        # Open the TIFF file, read the data and manually override the transform
        with rasterio.open(input_tif) as src:
            data = src.read(1)  # Read the first band
            crs = src.crs  # Coordinate Reference System (if available)

            # Override the transformation
            correct_transform = transform

            # Calculate the bounds using the correct transform
            height, width = data.shape
            left, top = correct_transform * (0, 0)
            right, bottom = correct_transform * (width, height)
            bounds = (left, bottom, right, top)

            # Resolution in X and Y directions
            res = (pixel_size_x, abs(pixel_size_y))

        return data, transform, crs, bounds, res

# Lazy TIFF read operation
lazy_read_tiff = dask.delayed(read_tiff_lazy)(input_tif)
data, transform, crs, (left, bottom, right, top), res = dask.compute(lazy_read_tiff)[0]

sstep = res[0]
q = int(np.ceil(tstep / sstep))

# Lazy TIFF read operation
# lazy_read_tiff = dask.delayed(read_tiff_lazy)(input_tif)
# data, transform, crs, (left, bottom, right, top), res = dask.compute(lazy_read_tiff)[0]

#sstep = 0.00025 # res[0]
#q = int(np.ceil(tstep / sstep))

# Creating NetCDF file if it doesn't exist
if not os.path.isfile(output_nc):

    lon = np.arange(left, right, res[0])
    lat = np.arange(bottom, top, res[1])

    # Check data shape and coordinate lengths
    print(f"Data shape: {data.shape}")        # Shape of the data array
    print(f"Lat length: {len(lat)}")          # Length of the latitude array
    print(f"Lon length: {len(lon)}")          # Length of the longitude array
    print(f"Lat range: {bottom} to {top}")    # Latitude range
    print(f"Lon range: {left} to {right}")    # Longitude range
    print(f"Resolution: {res}")               # Resolution (step size)
    
    # Adjust the data array to match lat and lon dimensions
    data = data[:len(lat), :len(lon)]  # Slice the data to match lat/lon

    lat = lat[:data.shape[0]]
    lon = lon[:data.shape[1]]

    print(f"Data shape: {data.shape}")        # Shape of the data array
    print(f"Lat length: {len(lat)}")          # Length of the latitude array
    print(f"Lon length: {len(lon)}")          # Length of the longitude array
    
    # Lazy reading of DBF file
    lazy_dbf = dask.delayed(gpd.read_file)(input_dbf)
    dbf_data = dask.compute(lazy_dbf)[0][["CODE", "DESCRIPT"]].to_dict(orient='list')

    # Convert data to a Dask array to manage memory
    data_dask = dar.from_array(data, chunks=(q, q))

    # Create xarray DataArray with Dask-backed data
    da = xr.DataArray(data_dask, coords=[lat, lon], dims=['lat', 'lon'], 
                      attrs={'transform': transform, 'crs': str(crs)})
    da.attrs.update(dbf_data)
    da.attrs['attribute_info'] = 'Information from DBF'
    da.name = 'lccs_class'
    da.attrs['long_name'] = patternFile
    da.attrs['time_coverage_duration'] = f'{year}-01-01:{year}-12-31'

    # Write to NetCDF in parallel
    lazy_write_nc = dask.delayed(da.to_netcdf)(output_nc)
    dask.compute(lazy_write_nc)

    print(f"Conversion complete: {output_nc}")
    print("--- Processing time TIF to netCDF: %.2f minutes ---" % ((time.time()  - start_time) / 60))

#else:
# Open the existing NetCDF
nc = xr.open_dataset(output_nc, chunks={'lat': q, 'lon': q})

print("--- Read Tiff: %.2f minutes ---" % ((time.time()  - start_time) / 60))


def get_latlon(da, tstep):
    # Getting latitude and longitude boundaries
    lat_ini = np.round(np.round(da["lat"][0].values/tstep)*tstep , 3)
    lat_end = np.round(np.round(da["lat"][-1].values/tstep)*tstep, 3)
    lon_ini = np.round(np.round(da["lon"][0].values/tstep)*tstep , 3)
    lon_end = np.round(np.round(da["lon"][-1].values/tstep)*tstep, 3)
    
    # Getting latitude and longitude vectors of finer and coarser resolutions
    slat = da["lat"].values
    slon = da["lon"].values
    tlat = np.arange(lat_ini + tstep/2., lat_end, tstep)
    tlon = np.arange(lon_ini + tstep/2., lon_end, tstep)
    
    return lat_ini, lat_end, lon_ini, lon_end, slat, slon, tlat, tlon

lat_ini, lat_end, lon_ini, lon_end, slat, slon, tlat, tlon = get_latlon(nc, tstep)

# Search index in lat/lon for the 1st col/row ==> offset index in lat/lon
idx_lat = np.where([(slat >= tlat[0] - tstep/2) & (slat <= tlat[0] + tstep/2) ])[1]
idx_lon = np.where([(slon >= tlon[0] - tstep/2) & (slon <= tlon[0] + tstep/2) ])[1]

lat_offset = idx_lat[-1] + 1
lon_offset = idx_lon[-1] + 1

### Define Test Zone ####################
if test_box=="all":
    box_lat = (len(slat) - idx_lat[-1])//q
    box_lon = (len(slon) - idx_lon[-1])//q
    test_ini = 0
else:
    box_lat, box_lon = test_box, test_box

lat_offset = lat_offset + test_ini*q
lon_offset = lon_offset + test_ini*q

print("lat_offset,lon_offset,test_box:",lat_offset, lon_offset, test_box)
### Define Test Zone ####################

filename = output_nc
# da = nc['lccs_class'][lat_offset : lat_offset+(test_box)*q , lon_offset : lon_offset+(test_box)*q]
da = nc['lccs_class'][lat_offset : lat_offset+(box_lat)*q , lon_offset : lon_offset+(box_lon)*q]
nc.close()
del nc

lat_ini, lat_end, lon_ini, lon_end, slat, slon, tlat, tlon = get_latlon(da, tstep)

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


# Function to aggregate data for a given PFT
def aggregate_pft(pft):
    tdata = np.zeros((len(tlat), len(tlon)))
#     ndata = np.zeros((len(tlat), len(tlon)))

    lc_mask = (da == pft)

    # Compute only for ilat>1 and ilon>1
    for ilat in range(len(tlat)):
        for ilon in range(len(tlon)):
            block = lc_mask[ilat*q : (ilat+1)*q , ilon*q : (ilon+1)*q].values
#             ndata[ilat,ilon] = np.size(block)
            tdata[ilat,ilon] = (block.sum() / np.size(block))

#     tdata[ndata < 0.5 * q**2] = np.nan
    var_name = dictLC[str(pft)][0]
    return var_name, tdata

print("Dask starting...")

# Use Dask for parallel execution of aggregate_pft
# lazy_pft_aggregation = [dask.delayed(aggregate_pft)(pft, var_name) for pft, var_name in zip(pfts, pfts_name)]
lazy_pft_aggregation = [dask.delayed(aggregate_pft)(pft) for pft in pfts]
pft_results = dask.compute(*lazy_pft_aggregation)

print("--- Processing time in Dask: %.2f minutes ---" % ((time.time()  - start_time) / 60))

# Writing the output to NetCDF
output_file = filename.replace(f"-{resolution_name}-", f"-{tstep}deg-")
output_file = output_file.replace(".nc", "_v4.nc")

print("File to save:",output_file)

# output_file = f"Test_{tstep}deg_v4.nc"
ncout = netCDF4.Dataset(output_file, "w")
ncout.createDimension("lat", len(tlat))
ncout.createDimension("lon", len(tlon))
ncout.createVariable("lat", "f4", ("lat",))
ncout.createVariable("lon", "f4", ("lon",))

ncout.variables["lat"][:] = tlat
ncout.variables["lon"][:] = tlon

for var_name, tdata in pft_results:
    print(var_name)
    ncout.createVariable(var_name, "f8", ("lat", "lon"))
    ncout.variables[var_name][:] = tdata

ncout.close()

print("--- Processing time in Aggregation: %.2f minutes ---" % ((time.time()  - start_time) / 60))
