"""Aggregation helpers for HRLC maps.

This module provides utilities to combine two land-cover maps and their
associated probability maps (first and second most likely classes) and
aggregate them to a coarser grid using q x q windows.

Behavior implemented:
- Each fine pixel contributes probability mass for up to two classes:
    contribution = p1 (for class cl1) and p2 (for class cl2)
  where p1/p2 are interpreted as percentages (0-100) by default.
- For each qxq block and each class code c we compute:
    numer_c = sum_over_pixels( (p1/100)*I(cl1==c) + (p2/100)*I(cl2==c) )
  Then either
    fraction_c = numer_c / n_pixels_in_block
  (i.e. fraction of the block area assigned to class c, weighted by probability)
  or
    fraction_c = numer_c / sum_over_pixels( (p1+p2)/100 )
  (i.e. fraction of probability mass assigned to class c).
- The returned xr.Dataset has one variable per class code with dims ('lat','lon')
  at the coarse resolution. Variable names are 'pft_<code>' unless `class_names`
  mapping is provided.

Example:
    ds_frac = aggregate_weighted_fractions(da_cl01, da_ps01, da_cl02, da_ps02, q=10)
    ds_frac.to_netcdf('aggregated.nc')

"""
from typing import Dict, Optional, Sequence
import numpy as np
import xarray as xr
from src.utils_raster import get_latlon

def check_LCfraction_equal1(ds: xr.Dataset):
    """Stack data_vars, sum across variable dim and print basic stats.

    Returns the summed DataArray (lat, lon).
    """
    da_stack = ds.to_array()
    da_sum = da_stack.sum(dim='variable', skipna=True)
    
    stats = np.round(np.array([da_sum.min(), da_sum.mean(), da_sum.max()]),3)
    
    if np.all(np.equal([1, 1, 1], stats)):
        print("Sum of LC fractions is 1")
    else:
        print(
            "Sum of LC fractions weighted by probabilities, normalized by probability:\n"
            f"Min = {stats[0]:0.3f}  "
            f"Mean = {stats[0]:0.3f}  "
            f"Max = {stats[0]:0.3f}"
        )
    return da_sum

def _compute_q_from_tstep(da: xr.DataArray, tstep: float) -> int:
    lon_vals = np.asarray(da['lon'].values)
    if lon_vals.size < 2:
        return 1
    sstep = float(np.abs(lon_vals[1] - lon_vals[0]))
    q = int(np.round(tstep / sstep))
    return max(1, q)

# Don't used 
def _coarse_coords_from_da(da: xr.DataArray, q: int):
    """Return coarse lat/lon coordinate arrays (centers) for qxq blocks."""
    lat_vals = np.asarray(da['lat'].values)
    lon_vals = np.asarray(da['lon'].values)
    nlat = int(np.ceil(lat_vals.size / q))
    nlon = int(np.ceil(lon_vals.size / q))

    # choose block center: average of pixels in block (works for uneven last block)
    tlat = []
    for i in range(nlat):
        s = i * q
        e = min((i + 1) * q, lat_vals.size)
        tlat.append(np.nanmean(lat_vals[s:e]))
    tlon = []
    for j in range(nlon):
        s = j * q
        e = min((j + 1) * q, lon_vals.size)
        tlon.append(np.nanmean(lon_vals[s:e]))

    return np.array(tlat), np.array(tlon)


def aggregate_weighted_fractions(
    da_cl1: xr.DataArray,
    da_ps1: xr.DataArray,
    da_cl2: xr.DataArray,
    da_ps2: xr.DataArray,
    *,
    q: Optional[int] = None,
    tstep: Optional[float] = None,
    percent: bool = True,
    normalize: str = "pixels",
    dictLC: Optional[Dict[str, Sequence[str]]] = None,
) -> xr.Dataset:
    """Aggregate two class+probability maps into per-class fraction maps on a coarse grid.

    Parameters
    ----------
    da_cl1, da_cl2 : xr.DataArray
        Fine-resolution class maps (integer codes), dims ('lat','lon').
    da_ps1, da_ps2 : xr.DataArray
        Corresponding probability maps for the classes (0-100 if percent=True,
        else 0.0-1.0 if percent=False).
    q : int, optional
        Number of fine pixels per coarse pixel (block size). If None, tstep must
        be provided and q is computed from da lon step and tstep.
    tstep : float, optional
        Coarse target resolution in same units as da coords; used to compute q
        when q is None.
    percent : bool
        True if ps arrays are 0-100 integers (default). If False they are treated
        as 0.0-1.0 floats.
    normalize : {'pixels', 'probability'}
        - 'pixels' (default): fraction = numer / n_pixels_in_block
        - 'probability': fraction = numer / (sum p1+p2 in the block). Pixels with zero denominator -> NaN.
    dictLC : dict, optional
        Mapping from class code (string) to [shortname, description]. If
        provided, the shortname is used as variable name in the returned dataset
        (this matches `aggregate_pft` var_name behavior).

    Returns
    -------
    xr.Dataset
        Dataset with one variable per class code (names 'pft_<code>' or mapping
        from class names in dictLC shortname), coords ('lat','lon') at coarse resolution, with values
        in [0,1] (fractions). Attributes 'source' and 'normalization' added.
    """
    # align inputs
    cl1, cl2, p1, p2 = xr.align(da_cl1, da_cl2, da_ps1, da_ps2)

    # determine q
    if q is None:
        if tstep is None:
            raise ValueError("Either q or tstep must be provided")
        q = _compute_q_from_tstep(cl1, tstep)

    max_lat = int(cl1.sizes['lat'])
    max_lon = int(cl1.sizes['lon'])

    # # coarse coords
    # tlat, tlon = _coarse_coords_from_da(cl1, q)

    # class codes union
    codes1 = np.unique(np.asarray(cl1.values))
    codes2 = np.unique(np.asarray(cl2.values))
    codes = np.unique(np.concatenate([codes1, codes2]))

    # If dictLC provided, ensure output contains variables for all LC codes declared there.
    # Build the full list of codes to iterate (use ints).
    if dictLC is not None:
        try:
            dict_codes = np.array([int(k) for k in dictLC.keys()], dtype=int)
            all_codes = np.unique(np.concatenate([codes.astype(int), dict_codes.astype(int)]))
        except Exception:
            # fallback to observed codes only
            all_codes = np.array(sorted([int(c) for c in codes]))
    else:
        try:
            all_codes = np.array(sorted([int(c) for c in codes]))
        except Exception:
            all_codes = codes

    # coarse coords: use utils_raster.get_latlon to compute centers with rounding logic
    # (get_latlon signature: get_latlon(da, tstep, round_decimals=None))
    tlat, tlon = get_latlon(cl1, tstep, round_decimals=None)

    # number of coarse cells derived from tlat/tlon
    nlat_coarse = len(tlat)
    nlon_coarse = len(tlon)
    data_vars = {}
    # initialize arrays for each code (including codes declared in dictLC)
    for code in all_codes:
        if dictLC is not None and str(int(code)) in dictLC:
            var_name = dictLC[str(int(code))][0]
        else:
            var_name = f"pft_{int(code)}"
        data_vars[var_name] = np.full((nlat_coarse, nlon_coarse), np.nan, dtype=float)

    # set of actually observed codes in the fine maps (ints)
    try:
        observed_codes = set(int(c) for c in np.unique(np.concatenate([codes1, codes2])))
    except Exception:
        observed_codes = set(int(c) for c in np.unique(np.concatenate([codes1, codes2]).astype(int)))

    # convert probabilities to fraction [0-1]
    if percent:
        p1_vals_all = np.asarray(p1.values, dtype=float) / 100.0
        p2_vals_all = np.asarray(p2.values, dtype=float) / 100.0
    else:
        p1_vals_all = np.asarray(p1.values, dtype=float)
        p2_vals_all = np.asarray(p2.values, dtype=float)

    cl1_vals_all = np.asarray(cl1.values)
    cl2_vals_all = np.asarray(cl2.values)

    # iterate blocks and accumulate contributions
    for ilat in range(nlat_coarse):
        row_start = ilat * q
        row_end = min((ilat + 1) * q, max_lat)
        for ilon in range(nlon_coarse):
            col_start = ilon * q
            col_end = min((ilon + 1) * q, max_lon)

            cl1_block = cl1_vals_all[row_start:row_end, col_start:col_end]
            cl2_block = cl2_vals_all[row_start:row_end, col_start:col_end]
            p1_block = p1_vals_all[row_start:row_end, col_start:col_end]
            p2_block = p2_vals_all[row_start:row_end, col_start:col_end]

            n_pixels = float(cl1_block.size)
            if n_pixels == 0:
                continue

            denom_prob = np.nansum(p1_block + p2_block)

            # for each declared class code (include those without pixels)
            for code in all_codes:
                var_name = dictLC[str(int(code))][0] if (dictLC is not None and str(int(code)) in dictLC) else f"pft_{int(code)}"

                # if this code was not observed in the fine maps, ensure NaN (skip computation)
                if int(code) not in observed_codes:
                    data_vars[var_name][ilat, ilon] = np.nan
                    continue

                mask1 = (cl1_block == code)
                mask2 = (cl2_block == code)
                numer = np.nansum(p1_block * mask1) + np.nansum(p2_block * mask2)

                if normalize == "pixels":
                    frac = numer / n_pixels
                elif normalize == "probability":
                    if denom_prob == 0:
                        frac = np.nan
                    else:
                        frac = numer / denom_prob
                else:
                    raise ValueError("normalize must be 'pixels' or 'probability'")

                data_vars[var_name][ilat, ilon] = frac

    # build dataset
    coords = {
        "lat": ("lat", tlat),
        "lon": ("lon", tlon),
    }
    ds = xr.Dataset(
        data_vars={k: (("lat", "lon"), v) for k, v in data_vars.items()},
        coords=coords,
    )
    ds.attrs["source"] = "aggregate_weighted_fractions(two_sources)"
    ds.attrs["q"] = int(q)
    ds.attrs["normalization"] = normalize
    ds.attrs["percent_input"] = bool(percent)
    # include dictLC provenance and descriptions if provided
    if dictLC is not None:
        try:
            ds.attrs['LC_code'] = list(dictLC.keys())
            ds.attrs['LC_description'] = [v[1] if len(v) > 1 else '' for v in dictLC.values()]
        except Exception:
            pass
    return ds