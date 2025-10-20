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


from decimal import Decimal

def get_latlon(da, tstep, round_decimals=None):
    """
    Compute coarse latitude/longitude center vectors for aggregation.

    Parameters
    ----------
    da : xarray.DataArray
        Input DataArray with 'lat' and 'lon' coordinates.
    tstep : float
        Coarse resolution step (same units as coords).
    round_decimals : None | False | int
        - None (default): auto compute decimals from tstep (digits in tstep + 1).
        - False or 0: do not round coordinates.
        - int: force rounding to this many decimal places.

    Returns
    -------
    tlat, tlon : np.ndarray
        1D arrays of coarse grid center coordinates.
    """
    # ensure numeric Python floats
    lat_ini = float(da["lat"][0].values)
    lat_end = float(da["lat"][-1].values)
    lon_ini = float(da["lon"][0].values)
    lon_end = float(da["lon"][-1].values)

    # build center arrays (latitude decreases)
    tlat = np.arange(lat_ini - tstep / 2.0, lat_end, -tstep)
    tlon = np.arange(lon_ini + tstep / 2.0, lon_end, tstep)

    # decide rounding
    if round_decimals is None:
        # auto compute decimals from textual tstep representation to avoid float noise
        try:
            dec = Decimal(str(tstep))
            digits = max(0, -dec.as_tuple().exponent)  # number of decimals in tstep
            round_digits = max(0, digits + 1)         # use +1 as you requested
        except Exception:
            round_digits = None
    elif round_decimals is False or int(round_decimals) == 0:
        round_digits = None
    else:
        round_digits = int(round_decimals)

    if round_digits is not None:
        tlat = np.round(tlat, round_digits)
        tlon = np.round(tlon, round_digits)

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


def aggregate_pft(da, output_nc, tstep, year, dictLC=None, resolution_name='10m', num_workers=4):
    """Aggregate all PFT classes from a high-resolution DataArray and write a NetCDF file.

    Parameters
    ----------
    da : xarray.DataArray
        Input high-resolution land-cover DataArray with dims ('lat','lon') and
        attributes optionally containing 'CODE' (list of class codes) and 'DESCRIPT'.
    output_nc : str
        Path to the NetCDF file to create. The function will replace the
        resolution_name token with the tstep value if present in the filename.
    tstep : float
        Target coarse resolution (degrees).
    year : str or int
        Year string used for metadata/time coverage.
    dictLC : dict, optional
        Mapping of class codes to [shortname, description]. If None a default
        mapping is used when available.
    resolution_name : str
        String used in filenames to represent original resolution (used for
        naming output files).
    num_workers : int
        Number of Dask workers (threads) to suggest for parallel compute.

    Returns
    -------
    output_file : str
        Path to the written NetCDF file.

    Notes
    -----
    - This function centralizes aggregation so notebooks can call it directly
      with the DataArray produced by `read_data()`.
    - For very large rasters a streaming/blocked approach is preferable to
      avoid materializing full masks in memory; this implementation computes
      per-class masks then aggregates them.
    """

    # set Dask scheduler suggestion
    dask.config.set(scheduler='threads', num_workers=num_workers)

    # determine coarse grid coordinates
    tlat, tlon = get_latlon(da, tstep)

    # determine pfts from attributes if available, otherwise from data
    pfts = da.attrs.get('CODE', None)
    if pfts is None:
        try:
            pfts = np.unique(np.asarray(da.values))
        except Exception:
            raise ValueError('Could not determine PFT codes from da; please provide da.attrs["CODE"] or ensure da values are readable')

    # estimate fine-grid step and aggregation factor (q)
    lon_vals = np.array(da['lon'].values)
    if lon_vals.size < 2:
        sstep = float(tstep)
    else:
        sstep = float(np.abs(lon_vals[1] - lon_vals[0]))
    q = int(np.ceil(tstep / sstep)) if sstep > 0 else 1

    max_lat, max_lon = (int(da.sizes['lat']), int(da.sizes['lon']))

    def _aggregate_single(pft_code):
        """Aggregate a single pft into coarse grid and return (var_name, tdata)."""
        # compute boolean mask for pft
        lc_mask = (da == pft_code)
        mask_vals = lc_mask.data
        try:
            if hasattr(mask_vals, 'compute'):
                mask_vals = mask_vals.compute()
            else:
                mask_vals = np.asarray(mask_vals)
        except Exception:
            mask_vals = np.asarray(mask_vals)

        tdata = np.full((len(tlat), len(tlon)), np.nan, dtype=float)
        for ilat in range(len(tlat)):
            for ilon in range(len(tlon)):
                row_start = ilat * q
                row_end = min((ilat + 1) * q, max_lat)
                col_start = ilon * q
                col_end = min((ilon + 1) * q, max_lon)

                block = mask_vals[row_start:row_end, col_start:col_end]
                if block.size > 0:
                    block_float = np.asarray(block, dtype=float)
                    with np.errstate(all='ignore'):
                        valid = np.isfinite(block_float)
                        if valid.sum() == 0:
                            tdata[ilat, ilon] = np.nan
                        else:
                            tdata[ilat, ilon] = np.nansum(block_float[valid]) / valid.sum()

        var_name = dictLC.get(str(pft_code), [f"pft_{pft_code}"])[0]
        return var_name, tdata

    # schedule parallel aggregation per pft
    lazy_tasks = [dask.delayed(_aggregate_single)(pft) for pft in pfts]
    results = dask.compute(*lazy_tasks)

    # Build an xarray.Dataset with the aggregated variables and return it
    coords = {
        'lat': ('lat', np.array(tlat, dtype=float)),
        'lon': ('lon', np.array(tlon, dtype=float)),
    }

    data_vars = {}
    for var_name, tdata in results:
        # ensure tdata is a numpy array of shape (lat, lon)
        arr = np.asarray(tdata, dtype=float)
        data_vars[var_name] = (('lat', 'lon'), arr)

    ds_out = xr.Dataset(data_vars=data_vars, coords=coords)
    # attach provenance/metadata
    ds_out.attrs['aggregated_from'] = da.name if hasattr(da, 'name') and da.name is not None else 'input_da'
    ds_out.attrs['aggregation_tstep'] = float(tstep)
    ds_out.attrs['year'] = str(year)
    ds_out.attrs['resolution_name'] = resolution_name
    # keep class descriptions if provided  
    try:
        ds_out.attrs['LC_code'] = list(dictLC.keys())
        ds_out.attrs['LC_description'] = da.attrs['DESCRIPT']
    except Exception:
        pass
    
    return ds_out



# def aggregate_pft(pft, da=None, tstep=None, dictLC=None):
#     """Aggregate a land-cover class (pft) from a fine-resolution DataArray to a coarser grid.

#     This function is a self-contained implementation derived from
#     `aggregate_HRLC_pool_fromTIFsubset.py`. It intentionally accepts the
#     input xarray.DataArray and the desired coarse resolution (tstep) so it can
#     be called from other notebooks/modules without relying on globals.

#     Parameters
#     ----------
#     pft : int or str
#         Land-cover class code to aggregate (value present in `da`).
#     da : xarray.DataArray
#         Input DataArray with dimensions (lat, lon) containing class codes.
#     tstep : float
#         Target coarse resolution (in same units as the coordinates, typically degrees).
#     dictLC : dict, optional
#         Mapping of class codes (as strings) to [shortname, description]. If
#         provided, the shortname is used as variable name in the returned tuple.

#     Returns
#     -------
#     (var_name, tdata, tlat, tlon)
#         var_name : str, short name for the class (from dictLC or generated)
#         tdata : 2D numpy array (lat x lon) with aggregated fractional coverage
#         tlat, tlon : 1D numpy arrays with the aggregated grid coordinates

#     Notes
#     -----
#     - If the input `da` uses dask arrays the function will compute the mask
#       into memory for the aggregation step. For very large rasters consider
#       alternative block-processing strategies.
#     """
#     if da is None or tstep is None:
#         raise ValueError("Please provide both 'da' (xarray.DataArray) and 'tstep' (coarse resolution).")

#     # determine coarse grid coordinates
#     tlat, tlon = get_latlon(da, tstep)

#     # estimate fine-grid step and aggregation factor (q)
#     lon_vals = np.array(da['lon'].values)
#     if lon_vals.size < 2:
#         sstep = float(tstep)
#     else:
#         sstep = float(np.abs(lon_vals[1] - lon_vals[0]))
#     q = int(np.ceil(tstep / sstep)) if sstep > 0 else 1

#     # prepare mask for the requested PFT
#     lc_mask = (da == pft)

#     # If underlying data is a dask array, compute into memory for block ops
#     mask_vals = lc_mask.data
#     try:
#         # dask array has compute method
#         if hasattr(mask_vals, 'compute'):
#             mask_vals = mask_vals.compute()
#         else:
#             mask_vals = np.asarray(mask_vals)
#     except Exception:
#         mask_vals = np.asarray(mask_vals)

#     max_lat, max_lon = mask_vals.shape
#     tdata = np.full((len(tlat), len(tlon)), np.nan, dtype=float)

#     for ilat in range(len(tlat)):
#         for ilon in range(len(tlon)):
#             row_start = ilat * q
#             row_end = min((ilat + 1) * q, max_lat)
#             col_start = ilon * q
#             col_end = min((ilon + 1) * q, max_lon)

#             block = mask_vals[row_start:row_end, col_start:col_end]
#             if block.size > 0:
#                 # block may be boolean or numeric; compute fraction of cells equal to the PFT
#                 block_float = np.asarray(block, dtype=float)
#                 # if block came as masked/NaN values they will be converted to nan; ignore nans
#                 with np.errstate(all='ignore'):
#                     valid = np.isfinite(block_float)
#                     if valid.sum() == 0:
#                         tdata[ilat, ilon] = np.nan
#                     else:
#                         tdata[ilat, ilon] = np.nansum(block_float[valid]) / valid.sum()

#     var_name = None
#     if dictLC is not None:
#         var_name = dictLC.get(str(pft), [f"pft_{pft}"])[0]
#     else:
#         var_name = f"pft_{pft}"

#     return var_name, tdata, tlat, tlon