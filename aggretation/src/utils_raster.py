import rasterio
import dask
import dask.array as da
import numpy as np
import xarray as xr
import geopandas as gpd

def read_tiff_lazy(input_tif):
    """Read a GeoTIFF lazily using rasterio."""
    with rasterio.open(input_tif) as src:
        data = src.read(1)
        transform = src.transform
        crs = src.crs
        bounds = src.bounds
        res = src.res
    return data, transform, crs, bounds, res


def create_xarray_from_tif(input_tif, tstep):
    """Load TIFF as xarray.DataArray with Dask support."""
    lazy_read_tiff = dask.delayed(read_tiff_lazy)(input_tif)
    data, transform, crs, (left, bottom, right, top), res = dask.compute(lazy_read_tiff)[0]

    lon = np.arange(left, right, res[0])
    lat = np.arange(top, bottom, -res[1])
    
    # Crop to match shape
    data = data[:len(lat), :len(lon)]
    lat = lat[:data.shape[0]]
    lon = lon[:data.shape[1]]

    q = int(np.ceil(tstep / res[0]))
    data_dask = da.from_array(data, chunks=(q, q))

    da_out = xr.DataArray(
        data_dask,
        coords=[lat, lon],
        dims=["lat", "lon"],
        attrs={"transform": transform, "crs": str(crs)}
    )
    da_out.name = "lccs_class"
    return da_out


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


def update_attrs(da, input_dbf, patternFile, YEAR):
    """Add DBF info from database file (.dbf): Code and description classes"""
    dbf_data = gpd.read_file(input_dbf)[["CODE", "DESCRIPT"]]
    da.attrs.update({
        "CODE": dbf_data["CODE"].tolist(),
        "DESCRIPT": dbf_data["DESCRIPT"].tolist(),
        "attribute_info": "Information from DBF",
        "long_name": patternFile,
        "time_coverage_duration": f"{YEAR}-01-01:{YEAR}-12-31",
    })
#     return da