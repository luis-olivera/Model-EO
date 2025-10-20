import dask
import numpy as np
import xarray as xr
from src.utils_raster import get_latlon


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