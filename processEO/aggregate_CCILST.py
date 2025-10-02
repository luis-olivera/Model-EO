"""
Created on 24 April 2025
@author: LE Olivera-Guerra
"""

import os, glob
import xarray as xr
import numpy as np
from datetime import datetime
import argparse

import h5py
print("Before loop:", len(h5py.h5f.get_obj_ids()))

parser = argparse.ArgumentParser(description = "")
parser.add_argument("year", action="store", type=int, help="YEAR")
parser.add_argument("month", action="store", type=int, help="YEAR")
parser.add_argument(
    "--resolution",
    action="store",
    type=float,
    default=0.5,
    help="New grid resolution (default: 0.5)",
)

args = parser.parse_args()
year = args.year
month = args.month
new_resolution = args.resolution


print(year)

# # Define the new grid resolution
# new_resolution = 0.5
original_resolution = 0.05  # 1/12
factor = 1/new_resolution

maxObs = (new_resolution/(original_resolution))**2

homePath = '/home/surface6/olivera/dap.ceda.ac.uk/neodc/esacci/land_surface_temperature/data/MULTISENSOR_IRMGP/L3S/0.05/v1.00/daily/'
var_target = 'lst'
var_weight = 'lst_uncertainty'

# Discard all values higher than seuil_LSTunc
# seuil_LSTunc = 10

outputPath = f'/home/surface6/olivera/DATA/CCI_LST/v1.00/{new_resolution}/'

os.makedirs(outputPath, exist_ok=True)


######## Funtions ########
# Function to extract midpoints from interval dimensions
def replace_intervals_with_midpoints(da):
    lat_midpoints = [(interval.left + interval.right) / 2 for interval in da['lat_bins'].values]
    lon_midpoints = [(interval.left + interval.right) / 2 for interval in da['lon_bins'].values]
    da = da.assign_coords({
        'lat_bins': lat_midpoints,
        'lon_bins': lon_midpoints
    }).rename({
        'lat_bins': 'lat',
        'lon_bins': 'lon'
    })
    return da
   
# Function to aggregate by the weighted mean: weighting factor is the inverse (square) of the error
def aggregate_weighted(weighted_lai, weights, ds, lat_bins, lon_bins):
    agg_lai = weighted_lai.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                          .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
    agg_weights = weights.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                         .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
    return agg_lai / agg_weights

def compute_weighted_aggregate(var, weights, ds, lat_bins, lon_bins, mask):
    var_masked = var.where(mask)
    weights_masked = weights.where(mask)
    weighted_var = var_masked * weights_masked
    return aggregate_weighted(weighted_var, weights_masked, ds, lat_bins, lon_bins)

def agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI'):
    """Aggregate var2agg (mean) in bins from lat_bins, lon_bins"""
    # Cosine latitude weights
    area_weights = np.cos(np.deg2rad(ds['lat']))
    area_weights_2d = area_weights.broadcast_like(ds[var2agg])
    
    # Apply mask
    values = ds[var2agg].where(mask)
    weights = area_weights_2d.where(mask)

    # Multiply values by weights
    weighted_values = values * weights

    # Bin and sum numerator and denominator separately
    sum_weighted_values = weighted_values.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                                         .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
    sum_weights = weights.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                         .groupby_bins(ds.lon, lon_bins).sum(dim='lon')

    # Final weighted mean
    variable_agg = sum_weighted_values / sum_weights
    variable_agg = replace_intervals_with_midpoints(variable_agg)
    
    return variable_agg

# def agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI'):
#     """Aggregate var2agg (mean) in bins from lat_bins, lon_bins"""
#     # Cosine latitude weights

#     variable_agg = (ds[var2agg]*mask).groupby_bins(ds.lat, lat_bins).mean(dim='lat') \
#                              .groupby_bins(ds.lon, lon_bins).mean(dim='lon')
#     variable_agg = replace_intervals_with_midpoints(variable_agg)
#     return variable_agg


def add_attrs(combined_ds, var_target, var_weight, new_resolution, attrs_original=None):
    if attrs_original is None:
        attrs_original = combined_ds.attrs
    
    combined_ds[f"{var_target}"].attrs = {
        'units': 'K',
        'long_name': 'Land Surface Temperature',
        'comment': f'Aggregated {var_target} without weighting.'
    }
    
    combined_ds[f"{var_target}_agg"].attrs = {
        'ancillary_variables': f'{var_target}, {var_weight}',
        'units': 'K',
        'long_name': 'Land Surface Temperature',
        'ancillary_roles': f'{var_target}, weight',
        'comment': f'Aggregated {var_target} weighted by the inverse square of the relative error ({var_weight}/{var_target}).'
    }

    combined_ds['weights_agg'].attrs = {
        'ancillary_variables': f'{var_target}, {var_weight}',
        'units': '[-]',
        'long_name': 'Error on the weighted mean',
        'ancillary_roles': f'{var_weight}/LAI, mask',
        'comment': f'Aggregated {var_target} error as the inverse square of the relative error (1/sum({var_weight}/{var_target})**2).'
    }

    combined_ds[var_weight].attrs = {
        'long_name': f'{var_target} (aggregated)',
        'units': 'K',
        'comment': f'Mean {var_target} in each {new_resolution}° x {new_resolution}° block'
    }

    combined_ds[f'{var_target}_count'].attrs = {
        'long_name': 'Number of non-NaN pixels',
        'units': 'count',
        'comment': f'Number of valid (non-NaN) pixels in each {new_resolution}° x {new_resolution}° block'
    }

    # combined_ds['NOBS'].attrs = {
    #     'long_name': 'leaf_area_index number_of_observations aggregated',
    #     'units': 'count',
    # }

    combined_ds.attrs = {
        'title': f'Aggregated {attrs_original.get("title", "")}',
        'summary': f'{attrs_original.get("summary", "")}',
        'platform': f'{attrs_original.get("platform", "")}',
        'description': f'Dataset containing aggregated {var_target}, non-NaN pixel counts and mean {var_weight}',
        'aggregation method': f'{var_target}, {var_weight} : Mean in each {new_resolution}° x {new_resolution}° block. '
                              f'{var_target}_agg : Mean weighted by the inverse square of the relative error ({var_weight}/{var_target}).',
        'author': 'LE Olivera-Guerra',
        'creation_date': datetime.now().strftime("%Y-%m-%d")
    }

    return combined_ds
    
# for year in range(2020,2021):
      
outputPath_file = f'{outputPath}{year}/'
os.makedirs(outputPath_file, exist_ok=True)

# for month in range(1,13):
# #     month_str = f"{month:02d}"

fileList = glob.glob(f'{homePath}/{year}/{month:02d}/*/*.nc')
fileList.sort()

for file in fileList:

    # Verify if file is already aggregated: continue with next date
    if os.path.isfile(outputPath_file + os.path.basename(file)): continue

    print('aggregating:',file)
    
#     ds = xr.open_dataset(file)
#     try:
    with xr.open_dataset(file, decode_cf=True) as ds:
        ds.load()  # Force read everything into memory

        # Clone the loaded dataset for processing
        ds_loaded = ds.copy(deep=True)

    # Now the file is closed; only ds_loaded exists in memory
    ds = ds_loaded

    #     # SUBSET to try ##########################################################################
    #     ds = ds.sel(lat=slice(30,-30),lon=slice(10,25))
    #     # SUBSET to try ##########################################################################

    # Sum 0.0001 and 0.00001 to LAI and Error to avoid division by 0: this is 10% of error to bare soil with LAI=0
    ds[var_target] = ds[var_target] + 1e-4
    ds[var_weight] = ds[var_weight] + 1e-5

     # Create the new grid
    lat_bins = np.arange(np.round(ds.lat.min()*factor)/factor, np.round(ds.lat.max()*factor)/factor + new_resolution, new_resolution)
    lon_bins = np.arange(np.round(ds.lon.min()*factor)/factor, np.round(ds.lon.max()*factor)/factor + new_resolution, new_resolution)

    # Mask,  only filter ou invalid data
#         mask = (ds[var_weight]<=seuil_LSTunc)
    mask = np.isfinite(ds[var_target])

    # Weights by area
    area_weights = np.cos(np.deg2rad(ds['lat']))
    area_weights_2d = area_weights.broadcast_like(ds[var_target])

    # Use relative errors to weight (instead of absolute error)
    weights_rel = 1 / (ds[var_weight]/ds[var_target])
#         weights_rel_sq = weights_rel.where(mask) ** 2
    weights_rel_sq = (weights_rel.where(mask) ** 2) * area_weights_2d  # area-weighted

# #         weighted_lai_sq_rel = ds[var_target].where(mask) * weights_rel**2
#         weighted_lai_sq_rel = ds[var_target].where(mask) * weights_rel_sq  # Already includes area weights

    agg_weights = weights_rel_sq.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                                .groupby_bins(ds.lon, lon_bins).sum(dim='lon') 
    agg_weights = 1 / agg_weights
    agg_weights = replace_intervals_with_midpoints(agg_weights)


    lai_weighted_sq_rel = compute_weighted_aggregate(ds[var_target], weights_rel_sq, ds, lat_bins, lon_bins, mask)
#         lai_weighted_sq_rel = aggregate_weighted(weighted_lai_sq_rel, weights_rel_sq, ds, lat_bins, lon_bins)
    lai_weighted_sq_rel = replace_intervals_with_midpoints(lai_weighted_sq_rel)

    # Count non-NaN pixels
    non_nan_mask = ~np.isnan(ds[var_target]) & mask
    non_nan_count = non_nan_mask.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                                .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
    non_nan_count = replace_intervals_with_midpoints(non_nan_count)

    # Aggregate LAI (mean)
    agg_lai = agg_mean(ds, mask, lat_bins, lon_bins, var2agg=var_target)

    # Aggregate LAI_ERR (mean)
    agg_lai_err = agg_mean(ds, mask, lat_bins, lon_bins, var2agg=var_weight)

#         # Aggregate NOBS (mean)
#         agg_nobs = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='NOBS')

#             # Aggregate p_chisquare (mean)
#             agg_chisquare = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='p_chisquare')

    # Combine all variables into a single dataset
    combined_ds = xr.Dataset({
        f'{var_target}': agg_lai,
        f'{var_target}_agg': lai_weighted_sq_rel,
        f'{var_target}_count': non_nan_count,
        f'{var_weight}': agg_lai_err,
        'weights_agg': agg_weights,
    })

#         # Modify the attributs
    combined_ds = add_attrs(combined_ds, var_target, var_weight, new_resolution, attrs_original=ds.attrs)
    ds.close()

    print('Save to:', outputPath_file + os.path.basename(file) )


    # Save the combined dataset to a NetCDF file
    combined_ds.to_netcdf(outputPath_file + os.path.basename(file) )

    # Clean up to ensure no file handles remain open
    del ds
    del combined_ds
    import gc
    gc.collect()

#     print("After file processed:", len(h5py.h5f.get_obj_ids()))
        
#     except Exception as e:
#         print(f"Error processing {file}: {e}")
        
#     break

