import xarray as xr
import numpy as np
import h5py
import sys
import argparse
import os
import warnings
import gc

parser = argparse.ArgumentParser()
parser.add_argument("infile", type=str, help="Input NetCDF file")
parser.add_argument("outfile", type=str, help="Output NetCDF file")
parser.add_argument("resolution", type=float, help="Grid resolution")
args = parser.parse_args()

infile = args.infile
outfile = args.outfile
new_resolution = args.resolution

warnings.filterwarnings("ignore")

try:
    ds = xr.open_dataset(infile, decode_cf=True)
    ds.load()
    ds.close()
    ds = ds.copy(deep=True)

    var_target = 'lst'
    var_weight = 'lst_uncertainty'
    factor = 1 / new_resolution

    ds[var_target] = ds[var_target] + 1e-4
    ds[var_weight] = ds[var_weight] + 1e-5

    lat_bins = np.arange(np.round(ds.lat.min().item()*factor)/factor,
                         np.round(ds.lat.max().item()*factor)/factor + new_resolution, new_resolution)
    lon_bins = np.arange(np.round(ds.lon.min().item()*factor)/factor,
                         np.round(ds.lon.max().item()*factor)/factor + new_resolution, new_resolution)

    mask = np.isfinite(ds[var_target])
    area_weights = np.cos(np.deg2rad(ds['lat']))
    area_weights_2d = area_weights.broadcast_like(ds[var_target])

    weights_rel = 1 / (ds[var_weight] / ds[var_target])
    weights_rel_sq = (weights_rel.where(mask) ** 2) * area_weights_2d

    def replace_intervals_with_midpoints(da):
        lat_midpoints = [(interval.left + interval.right) / 2 for interval in da['lat_bins'].values]
        lon_midpoints = [(interval.left + interval.right) / 2 for interval in da['lon_bins'].values]
        da = da.assign_coords({'lat_bins': lat_midpoints, 'lon_bins': lon_midpoints})
        return da.rename({'lat_bins': 'lat', 'lon_bins': 'lon'})

    def aggregate_weighted(weighted_lai, weights, ds, lat_bins, lon_bins):
        agg_lai = weighted_lai.groupby_bins(ds.lat, lat_bins).sum(dim='lat')\
                              .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
        agg_weights = weights.groupby_bins(ds.lat, lat_bins).sum(dim='lat')\
                             .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
        return agg_lai / agg_weights

    def compute_weighted_aggregate(var, weights, ds, lat_bins, lon_bins, mask):
        var_masked = var.where(mask)
        weights_masked = weights.where(mask)
        weighted_var = var_masked * weights_masked
        return aggregate_weighted(weighted_var, weights_masked, ds, lat_bins, lon_bins)

    def agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI'):
        area_weights = np.cos(np.deg2rad(ds['lat']))
        area_weights_2d = area_weights.broadcast_like(ds[var2agg])
        values = ds[var2agg].where(mask)
        weights = area_weights_2d.where(mask)
        weighted_values = values * weights
        sum_weighted_values = weighted_values.groupby_bins(ds.lat, lat_bins).sum(dim='lat')\
                                             .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
        sum_weights = weights.groupby_bins(ds.lat, lat_bins).sum(dim='lat')\
                                 .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
        return replace_intervals_with_midpoints(sum_weighted_values / sum_weights)

    agg_weights = weights_rel_sq.groupby_bins(ds.lat, lat_bins).sum(dim='lat')\
                                .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
    agg_weights = 1 / agg_weights
    agg_weights = replace_intervals_with_midpoints(agg_weights)

    lai_weighted_sq_rel = compute_weighted_aggregate(ds[var_target], weights_rel_sq, ds, lat_bins, lon_bins, mask)
    lai_weighted_sq_rel = replace_intervals_with_midpoints(lai_weighted_sq_rel)

    non_nan_mask = ~np.isnan(ds[var_target]) & mask
    non_nan_count = non_nan_mask.groupby_bins(ds.lat, lat_bins).sum(dim='lat')\
                                 .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
    non_nan_count = replace_intervals_with_midpoints(non_nan_count)

    agg_lai = agg_mean(ds, mask, lat_bins, lon_bins, var2agg=var_target)
    agg_lai_err = agg_mean(ds, mask, lat_bins, lon_bins, var2agg=var_weight)

    combined_ds = xr.Dataset({
        f'{var_target}': agg_lai,
        f'{var_target}_agg': lai_weighted_sq_rel,
        f'{var_target}_count': non_nan_count,
        f'{var_weight}': agg_lai_err,
        'weights_agg': agg_weights,
    })

    combined_ds.to_netcdf(outfile)
    del ds, combined_ds
    gc.collect()
    print("Saved to:", outfile)

except Exception as e:
    print("Error:", e)
    sys.exit(1)

