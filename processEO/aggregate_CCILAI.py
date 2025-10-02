import os, glob
import xarray as xr
import numpy as np
import argparse

parser = argparse.ArgumentParser(description = "")
parser.add_argument("year", action="store", type=int, help="YEAR")
args = parser.parse_args()
year = args.year

print(year)

# Define the new grid resolution
new_resolution = 0.5
factor = 1/new_resolution

maxObs = ( new_resolution / (1/112))**2

homePath = '/home/surface6/olivera/DATA/CCI_LAI/v1.0/transect'

outputPath = f'{homePath}/../{new_resolution}'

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

# Function to aggregate by the mean:
def agg_mean(ds, lat_bins, lon_bins, var2agg='LAI'):
    # Aggregate var2agg (mean) in bins from lat_bins, lon_bins
    variable_agg = ds[var2agg].groupby_bins(ds.lat, lat_bins).mean(dim='lat') \
                             .groupby_bins(ds.lon, lon_bins).mean(dim='lon')
    variable_agg = replace_intervals_with_midpoints(variable_agg)
    return variable_agg

def agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI'):
    # Aggregate var2agg (mean) in bins from lat_bins, lon_bins
    variable_agg = (ds[var2agg]*mask).groupby_bins(ds.lat, lat_bins).mean(dim='lat') \
                             .groupby_bins(ds.lon, lon_bins).mean(dim='lon')
    variable_agg = replace_intervals_with_midpoints(variable_agg)
    return variable_agg

def add_attrs(combined_ds):
    combined_ds['LAI_agg'].attrs = {
        'ancillary_variables': 'LAI, LAI_ERR, p_chisquare',
        'units': 'm2.m-2',
        'long_name': 'Weighted SAIL effective Leaf Area Index',
        'ancillary_roles': 'lai, weight, mask',
        'comment': 'Aggregated LAI weighted by the inverse square of the relative error (LAI_ERR/LAI). Mask of p_chisquare ht 0.1'
    }
    
    combined_ds['weights_agg'].attrs = {
        'ancillary_variables': 'LAI, LAI_ERR, p_chisquare',
        'units': '[-]',
        'long_name': 'Error on the weighted mean',
        'ancillary_roles': 'LAI_ERR/LAI, mask',
        'comment': 'Aggregated LAI error as the inverse square of the relative error (1/sum(LAI_ERR/LAI)**2). Mask of p_chisquare ht 0.1'
    }
    
    combined_ds['LAI_ERR'].attrs = {
        'long_name': 'Leaf Area Index Error (aggregated)',
        'units': 'm²/m²',
        'comment': f'Mean LAI_error in each {new_resolution}° x {new_resolution}° block'
    }

    combined_ds['LAI_count'].attrs = {
        'long_name': 'Number of non-NaN pixels',
        'units': 'count',
        'comment': f'Number of valid (non-NaN) pixels AND p_chisquare > 0.1 in each {new_resolution}° x {new_resolution}° block'
    }

    # Add global attributes to the dataset
    combined_ds.attrs = {
        'title': 'Aggregated LAI Dataset',
        'description': 'Dataset containing aggregated LAI, non-NaN pixel counts, and mean LAI_error',
        'aggregation method': f'LAI, LAI_ERR, p_chisquare : Mean in each {new_resolution}° x {new_resolution}°  block. \
        LAI_agg : Mean weighted by the inverse square of the relative error (LAI_ERR/LAI). \
        For all discarding pixels with p_chisquare <= 0.1',
        'author': 'LE Olivera-Guerra',
        'creation_date': '2025-03-14'
    }
    return combined_ds
    
# for year in range(2010,2020):
    
path_transectList = glob.glob(f'{homePath}/{year}/X*')

for path_transect in path_transectList:

    transect = os.path.basename(path_transect)
    fileList = glob.glob(path_transect+'/*nc')

    outputPath_file = f'{outputPath}/{year}/{transect}/'
    os.makedirs(outputPath_file, exist_ok=True)

    for file in fileList:

        ds = xr.open_dataset(file)

         # Create the new grid
        lat_bins = np.arange(np.round(ds.lat.min()*factor)/factor, np.round(ds.lat.max()*factor)/factor + new_resolution, new_resolution)
        lon_bins = np.arange(np.round(ds.lon.min()*factor)/factor, np.round(ds.lon.max()*factor)/factor + new_resolution, new_resolution)

        # Mask to filter out Probability chis
        mask = (ds['p_chisquare']>0.1) 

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
        weights_rel = 1 / (ds.LAI_ERR/ds.LAI)
#             weighted_lai_rel = mask * ds.LAI * weights_rel
        weights_rel_sq = mask * weights_rel**2
        weighted_lai_sq_rel = mask * ds.LAI * weights_rel**2

        agg_weights = weights_rel_sq.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                                    .groupby_bins(ds.lon, lon_bins).sum(dim='lon') 
        agg_weights = 1 / agg_weights
        agg_weights = replace_intervals_with_midpoints(agg_weights)

        lai_weighted_sq_rel = aggregate_weighted(weighted_lai_sq_rel, weights_rel**2, ds, lat_bins, lon_bins)
        lai_weighted_sq_rel = replace_intervals_with_midpoints(lai_weighted_sq_rel)

        # Count non-NaN pixels
        non_nan_mask = ~np.isnan(ds.LAI) & mask
        non_nan_count = non_nan_mask.groupby_bins(ds.lat, lat_bins).sum(dim='lat') \
                                    .groupby_bins(ds.lon, lon_bins).sum(dim='lon')
        non_nan_count = replace_intervals_with_midpoints(non_nan_count)

        # Aggregate LAI (mean)
        agg_lai = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI')

        # Aggregate LAI_ERR (mean)
        agg_lai_err = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='LAI_ERR')

        # Aggregate p_chisquare (mean)
        agg_chisquare = agg_mean(ds, mask, lat_bins, lon_bins, var2agg='p_chisquare')

        # Combine all variables into a single dataset
        combined_ds = xr.Dataset({
            'LAI': agg_lai,
#                 'LAI_agg': lai_weighted,
#                 'LAI_agg_sq': lai_weighted_sq,
#                 'LAI_agg_rel': lai_weighted_rel,
            'LAI_agg': lai_weighted_sq_rel,
            'LAI_count': non_nan_count,
            'LAI_ERR': agg_lai_err,
            'weights_agg': agg_weights,
            'p_chisquare': agg_chisquare,
        })

        combined_ds = add_attrs(combined_ds)

        print(outputPath_file + 'LAI' + file.split('tile')[-1] )

        # Save the combined dataset to a NetCDF file
        combined_ds.to_netcdf(outputPath_file + 'LAI' + file.split('tile')[-1])

    #         break
    #     break
    # break