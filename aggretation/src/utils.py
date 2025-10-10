import numpy as np
import rasterio
import xarray as xr

# Read TIFF lazily
def read_tiff_lazy(input_tif):
    with rasterio.open(input_tif) as src:
        data = src.read(1)
        transform = src.transform
        crs = src.crs
        bounds = src.bounds
        res = src.res
    return data, transform, crs, bounds, res

def get_latlon(da, tstep):
    lat_ini = np.round(da["lat"][0].values, 3)
    lat_end = np.round(da["lat"][-1].values, 3)
    lon_ini = np.round(da["lon"][0].values, 3)
    lon_end = np.round(da["lon"][-1].values, 3)
    print(f"Lat range: {lat_ini} to {lat_end}")    # Latitude range
    print(f"Lon range: {lon_ini} to {lon_end}")    # Longitude range
    tlat = np.round(np.arange(lat_ini - tstep/2., lat_end, -tstep), 2)
    tlon = np.round(np.arange(lon_ini + tstep/2., lon_end, tstep), 2)
    print(f"Lat range at {tstep} resolution : {tlat[0]} to {tlat[-1]}")    # Latitude range
    print(f"Lon range at {tstep} resolution : {tlon[0]} to {tlon[-1]}")    # Longitude range
    return tlat, tlon


    