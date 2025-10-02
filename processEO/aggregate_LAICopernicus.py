"""
Created on 18 May 2025
@author: LE Olivera-Guerra
"""

import os, glob
import xarray as xr
import numpy as np
from datetime import datetime
import argparse

parser = argparse.ArgumentParser(description = "")
parser.add_argument("year", action="store", type=int, help="YEAR")
parser.add_argument(
    "--resolution",
    action="store",
    type=float,
    default=0.5,
    help="New grid resolution (default: 0.5)",
)

args = parser.parse_args()
year = args.year
new_resolution = args.resolution


print(year)

# # Define the new grid resolution
# new_resolution = 0.5
factor = 1/new_resolution

maxObs = (new_resolution/(1/112))**2

homePath = '/home/surface8/rsanmart/Copernicus/LAI/'
var_target = 'LAI'
var_weight = 'RMSE'

outputPath = f'/home/surface6/olivera/DATA/LAI_Copernicus/v2.0./{new_resolution}/'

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

def agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI'):
    # Aggregate var2agg (mean) in bins from lat_bins, lon_bins
    variable_agg = (ds[var2agg]*mask).groupby_bins(ds.lat, lat_bins).mean(dim='lat') \
                             .groupby_bins(ds.lon, lon_bins).mean(dim='lon')
    variable_agg = replace_intervals_with_midpoints(variable_agg)
    return variable_agg

def add_attrs(combined_ds):
    combined_ds['LAI_agg'].attrs = {
        'ancillary_variables': f'LAI, {var_weight}, QFLAG',
        'units': 'm2.m-2',
        'long_name': 'Leaf Area Index',
        'ancillary_roles': 'lai, weight, mask',
        'comment': f'Aggregated LAI weighted by the inverse square of the relative error ({var_weight}/LAI). Mask out invalid QFLAG'
    }
    
    combined_ds['weights_agg'].attrs = {
        'ancillary_variables': f'LAI, {var_weight}, QFLAG',
        'units': '[-]',
        'long_name': 'Error on the weighted mean',
        'ancillary_roles': f'{var_weight}/LAI, mask',
        'comment': f'Aggregated LAI error as the inverse square of the relative error (1/sum({var_weight}/LAI)**2). Mask out invalid QFLAG'
    }
    
    combined_ds[{var_weight}].attrs = {
        'long_name': 'Leaf Area Index Error (aggregated)',
        'units': 'm²/m²',
        'comment': f'Mean LAI_error in each {new_resolution}° x {new_resolution}° block'
    }
    
    combined_ds['LAI_count'].attrs = {
        'long_name': 'Number of non-NaN pixels',
        'units': 'count',
        'comment': f'Number of valid (non-NaN) pixels AND QFLAG != 65535 in each {new_resolution}° x {new_resolution}° block'
    }
    
    combined_ds['NOBS'].attrs = {
        'long_name': 'leaf_area_index number_of_observations aggregated',
        'units': 'count',
    }

    # Add global attributes to the dataset
    combined_ds.attrs = {
        'title': 'Aggregated LAI Dataset',
        'description': f'Dataset containing aggregated LAI, non-NaN pixel counts, mean {var_weight} and NOBS',
        'aggregation method': f'LAI, {var_weight}, QFLAG : Mean in each {new_resolution}° x {new_resolution}° block. \
        LAI_agg : Mean weighted by the inverse square of the relative error ({var_weight}/LAI). \
        For all discarding pixels with QFLAG != 65535',
        'author': 'LE Olivera-Guerra',
        'creation_date': datetime.now().strftime("%Y-%m-%d")

    }
    return combined_ds
    
# for year in range(2020,2021):
      
outputPath_file = f'{outputPath}{year}/'
os.makedirs(outputPath_file, exist_ok=True)

fileList = glob.glob(f'{homePath}/*_{year}*.nc')

datesList = [os.path.basename(file).split('0000_')[0].split('_')[-1] for file in fileList]

dates = np.unique(np.sort(datesList))
datesCorrupteed = ['20041020','20070610','20111120','20120430','20180820','20190920']

#     for file in fileList:
for date in dates:
    # NOT execute for corrupted dates
    if date in datesCorrupteed: continue
    
    file_date = glob.glob(f'{homePath}/*{date}*.nc')

    # When more than 1 file per date: take the last RT available (RT0, RT1, RT2, RT6)
    if len(file_date)>1: file = np.sort(file_date)[-1]
    else: file = file_date[0]
    
    # Verify if file is already aggregated: continue with next date
    if os.path.isfile(outputPath_file + os.path.basename(file)): continue
    
    print('aggregating:',file)
    
    ds = xr.open_dataset(file)

#     # SUBSET to try ##########################################################################
#     ds = ds.sel(lat=slice(30,-30),lon=slice(10,25))
#     # SUBSET to try ##########################################################################

    # Sum 0.0001 and 0.00001 to LAI and Error to avoid division by 0: this is 10% of error to bare soil with LAI=0
    ds[var_target] = ds[var_target] + 1e-4
    ds[var_weight] = ds[var_weight] + 1e-5

     # Create the new grid
    lat_bins = np.arange(np.round(ds.lat.min()*factor)/factor, np.round(ds.lat.max()*factor)/factor + new_resolution, new_resolution)
    lon_bins = np.arange(np.round(ds.lon.min()*factor)/factor, np.round(ds.lon.max()*factor)/factor + new_resolution, new_resolution)

#             # Mask to filter out Probability chis
#             mask = (ds['p_chisquare']>0.1)

    # Mask,  only filter ou invalid data
    mask = (ds['QFLAG']!=65535)

#             ## Aggregate LAI (weighted by inverse of LAI_error) & Mask by chisquare <=0.1
#             # Weights
#             weights = 1 / ds.LAI_ERR
#             weighted_lai = mask * ds.LAI * weights
#             weighted_lai_sq = mask * ds.LAI * weights**2

#             # Weighted LAI
#             lai_weighted = aggregate_weighted(weighted_lai, weights, ds, lat_bins, lon_bins)
#             lai_weighted = replace_intervals_with_midpoints(lai_weighted)

#             lai_weighted_sq = aggregate_weighted(weighted_lai_sq, weights**2, ds, lat_bins, lon_bins)
#             lai_weighted_sq = replace_intervals_with_midpoints(lai_weighted_sq)

#             lai_weighted_rel = aggregate_weighted(weighted_lai_rel, weights_rel, ds, lat_bins, lon_bins)
#             lai_weighted_rel = replace_intervals_with_midpoints(lai_weighted_rel)

    # Use relative errors to weight (instead of absolute error)
    weights_rel = 1 / (ds[var_weight]/ds[var_target])
#             weighted_lai_rel = mask * ds.LAI * weights_rel
    weights_rel_sq = mask * weights_rel**2
    weighted_lai_sq_rel = mask * ds[var_target] * weights_rel**2

    agg_weights = weights_rel_sq.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                                .groupby_bins(ds.lon, lon_bins).sum(dim='lon') 
    agg_weights = 1 / agg_weights
    agg_weights = replace_intervals_with_midpoints(agg_weights)

    lai_weighted_sq_rel = aggregate_weighted(weighted_lai_sq_rel, weights_rel**2, ds, lat_bins, lon_bins)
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

    # Aggregate LAI_ERR (mean)
    agg_nobs = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='NOBS')

#             # Aggregate p_chisquare (mean)
#             agg_chisquare = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='p_chisquare')

    # Combine all variables into a single dataset
    combined_ds = xr.Dataset({
        'LAI': agg_lai,
#                 'LAI_agg': lai_weighted,
#                 'LAI_agg_sq': lai_weighted_sq,
#                 'LAI_agg_rel': lai_weighted_rel,
        'LAI_agg': lai_weighted_sq_rel,
        'LAI_count': non_nan_count,
        'NOBS': agg_nobs,
        f'{var_weight}': agg_lai_err,
        'weights_agg': agg_weights,
#                 'p_chisquare': agg_chisquare,
    })

#         # Modify the attributs
    combined_ds = add_attrs(combined_ds)

    print('Save to:', outputPath_file + os.path.basename(file) )

    # Save the combined dataset to a NetCDF file
    combined_ds.to_netcdf(outputPath_file + os.path.basename(file) )

#     break