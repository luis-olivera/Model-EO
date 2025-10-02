#!/usr/bin/env python
# coding: utf-8

# In[1]:


import xarray as xr
import numpy as np
import matplotlib.pyplot as plt


# In[1]:


def round_coords(cci):
    """ Round coorddinates in order to match with ORCHIDEE coordinates"""
    cci['lat'] = cci['lat'].round(2)
    cci['lon'] = cci['lon'].round(2)
    return cci


def rmse_gufunc(x, y):
    rmse = np.empty(np.shape(x)[:-1])
    rmse.fill(np.nan)
    mask = ~(np.all(x!=x, axis=-1) | np.all(y!=y, axis=-1))
    rmse[mask] = np.sqrt(np.nanmean((x[mask] - y[mask])**2, axis=-1))
    return rmse

def rmse_ds(x, y, dim):
    return xr.apply_ufunc(
        rmse_gufunc,
        x,
        y,
        input_core_dims=[[dim], [dim]],
        dask="parallelized",
        output_dtypes=[float],
    )


def bias_gufunc(x, y):
    """0.19 minutes for veget=1 ==> WITH warning Mean of empty slice: bias[mask.all(axis=-1)] = np.nanmean(x[mask] - y[mask], axis=-1)"""
    bias = np.empty(np.shape(x)[:-1])
    bias.fill(np.nan)
    mask = ~(np.all(x!=x, axis=-1) | np.all(y!=y, axis=-1))
    # Calculate the mean while ignoring NaN values
    if np.any(mask):
        bias[mask] = np.nanmean(x[mask] - y[mask], axis=-1)
    else:
        bias[mask] = np.nan 
    return bias
    
def bias_ds(x, y, dim):
    return xr.apply_ufunc(
        bias_gufunc,
        x,
        y,
        input_core_dims=[[dim], [dim]],
        dask="parallelized",
        output_dtypes=[float],
#         vectorize=True,  # Ensure vectorization for improved performance ==> add for other version w/o Warning but SLOWER
    )


def covariance_gufunc(x, y):
    cov = np.empty(np.shape(x)[:-1])
    cov.fill(np.nan)
    
    ###
    # Find non-NaN elements
    valid = np.isfinite(x) & np.isfinite(y)
    # Check if all elements in any dimension are NaN
    mask = ~(np.all(~valid, axis=-1))
    ###
    
#     mask = ~(np.all(x!=x, axis=-1) | np.all(y!=y, axis=-1))
    cov[mask] = np.nanmean(
        (x[mask] - np.nanmean(x[mask], axis=-1, keepdims=True)) * 
        (y[mask] - np.nanmean(y[mask], axis=-1, keepdims=True)), axis=-1) #__main__:7: RuntimeWarning: Mean of empty slice
    return cov

def pearson_correlation_gufunc(x, y):
    r = np.empty(np.shape(x)[:-1])
    r.fill(np.nan)
    
    ###
    # Check for NaN values in any dimension
    mask = ~(np.all(~np.isfinite(x), axis=-1) | np.all(~np.isfinite(y), axis=-1))
    ###
    
#     mask = ~(np.all(x!=x, axis=-1)*np.all(y!=y, axis=-1))
    idx = np.isfinite(x) & np.isfinite(y)
    y[~idx] = np.nan
    x[~idx] = np.nan
    
    ### x_std * y_std = 0 ==> 80: RuntimeWarning: invalid value encountered in divide
    x_std = np.nanstd(x, axis=-1)
    y_std = np.nanstd(y, axis=-1)
    
    # Check if any standard deviation is zero, to avoid division by zero
    valid_std = x_std * y_std != 0
    
    # Calculate correlation where valid values exist and standard deviation is not zero
    r[mask & valid_std] = covariance_gufunc(x, y)[mask & valid_std] / (x_std[mask & valid_std] * y_std[mask & valid_std])
    ### 
    
#     r[mask] = covariance_gufunc(x, y)[mask] / (np.nanstd(x[mask],axis=-1) * np.nanstd(y[mask],axis=-1))
    return r

def pearson_correlation(x, y, dim):
    return xr.apply_ufunc(
        pearson_correlation_gufunc,
        x,
        y,
        input_core_dims=[[dim], [dim]],
        dask="parallelized",
        output_dtypes=[float],
    )

def std_gufunc(y):
    std = np.empty(y.shape[:-1])  # Initialize standard deviation array
    std.fill(np.nan)  # Fill standard deviation array with NaN values

    # Create a mask to identify valid values in y
    mask = ~(np.isnan(y))

    # Calculate the standard deviation while ignoring NaN values
    if np.any(mask):
        std = np.nanstd(y, axis=-1)
    else:
        # If no valid values found, set the standard deviation to NaN
        std.fill(np.nan)

    return std

def std_ds(y, dim):
    return xr.apply_ufunc(
        std_gufunc,
        y,
        input_core_dims=[[dim]],
        dask="parallelized",
        output_dtypes=[float],
    )

def mean_gufunc(y):
    mean = np.empty(y.shape[:-1])  # Initialize standard deviation array
    mean.fill(np.nan)  # Fill standard deviation array with NaN values
    mask = ~( np.all(y!=y, axis=-1) )
    mean[mask] = np.nanmean(y[mask],axis=-1)
    return mean

def mean_ds(y, dim):
    return xr.apply_ufunc(
        mean_gufunc,
        y,
        input_core_dims=[[dim]],
        dask="parallelized",
        output_dtypes=[float],
    )

# def bias_gufunc(x, y):
#     """1.96 minutes for veget=1 ==> Avoid warning Mean of empty slice: bias[mask.all(axis=-1)] = np.nanmean(x[mask] - y[mask], axis=-1)"""
#     bias = np.empty(x.shape[:-1])  # Initialize bias array
#     bias.fill(np.nan)  # Fill bias array with NaN values

#     # Create a mask to identify valid values in both x and y
#     mask = ~(np.isnan(x) | np.isnan(y))

#     # Calculate the mean bias while ignoring NaN values
#     if np.any(mask):
#         bias[mask.all(axis=-1)] = np.nanmean(x[mask] - y[mask], axis=-1)
#     else:
#         # If no valid values found, set the bias to NaN
#         bias.fill(np.nan)

#     return bias

plt.rcParams["axes.titlesize"] = 18
plt.rcParams['savefig.facecolor']='w'

def plot_var_month(cci_sel_std, data2plot=None, x='lon', y='lat', col='month', col_wrap=4, figsize=(22,8), title=None, robust=True):
    """ Plot Datavariable per month in a FacetGrid """
    if data2plot:
        g = cci_sel_std[data2plot].plot(x=x, y=y, col=col, col_wrap=col_wrap, figsize=figsize, robust=robust)
    else:
        g = cci_sel_std.plot(x=x, y=y, col=col, col_wrap=col_wrap, figsize=figsize, robust=robust)
    # Adjust spacing between subplots
    plt.subplots_adjust(hspace=0.15, wspace=0.05, right=0.83)  
    
    g.cbar.set_label(label = title, size=18) #'Number of mean sub-pixels'
    g.cbar.ax.tick_params(labelsize=18)
    g.cbar.ax.set_position([0.85, 0.1, 0.03, 0.90])
    g.set_ticks(fontsize=14)
    g.set_xlabels(''), g.set_ylabels('')
    return g