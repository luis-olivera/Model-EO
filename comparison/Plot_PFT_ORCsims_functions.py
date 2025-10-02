import os
import os.path
import netCDF4 as nc
import glob
import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import time
import datetime as dt
from matplotlib import rcParams
from StatsXarray import *
import pandas as pd 

import matplotlib.colors as mcolors

def adjustColorbar(fig, im, metric, orientation="vertical", vmin=-15, vmax=15, num=16):
    levels = np.linspace(vmin, vmax, num=num).astype(int)
    # Adjust subplot spacing
    fig.subplots_adjust(top=0.9, bottom=0.1, left=0.1, right=0.85, hspace=0.3, wspace=0.2)
    # Add a single vertical colorbar on the right
    cax = fig.add_axes([0.88, 0.10, 0.01, 0.8])  # [left, bottom, width, height] for colorbar
    cbar = fig.colorbar(im, cax=cax, orientation=orientation, ticks=levels)
    cbar.ax.set_yticklabels( levels)
    cbar.set_label(f'{metric} difference (%)', size=22)
    cbar.ax.tick_params(labelsize=18)
    
def getVariables(file_opt, variables, year, addByVeget=False, summerFlag=False, winterFlag=False, springFlag=False, fallFlag=False):
    with xr.open_dataset(file_opt) as ds_new:
        
        if 'albedo' in variables:
            aux = variables.copy()
            aux.remove('albedo')
            ds_new =  ds_new[aux + ['alb_vis','alb_nir']]
            ds_new['albedo'] = (ds_new['alb_vis'] + ds_new['alb_nir'])*0.5
            ds_new = ds_new.drop_vars(['alb_vis','alb_nir'])
        else:
            ds_new =  ds_new[variables]
            
        # Select only summer/spring/winter period
        if summerFlag: ds_new = ds_new.sel(time_counter=slice('%s-06-01' % year, '%s-08-31' % year))
        elif winterFlag: ds_new = ds_new.sel(time_counter=slice('%s-01-01' % year, '%s-03-31' % year))
        elif springFlag: ds_new = ds_new.sel(time_counter=slice('%s-04-01' % year, '%s-06-30' % year))
        elif fallFlag: ds_new = ds_new.sel(time_counter=slice('%s-10-01' % year, '%s-12-31' % year))
#         elif meltFlag: ds_new = ds_new.sel(time_counter=slice('%s-05-01' % year, '%s-07-31' % year))
        
        if addByVeget:
            ds_new[variables] = ds_new[variables].sum(dim='veget')
            if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
            
#     print("Select period, last time:", ds_new.time_counter[-1].values)
    return ds_new

def extractVariables(ds_new, variables, addByVeget=False):
    # change datetime to same format of Observation: '%Y-%m-%dT%H:%M:%S.%f'
#     ds_new['time_counter'] = [ x.strftime('%Y-%m-%dT%H:%M:%S.%f') for x in ds_new.time_counter.values]
    ds_new['time_counter'] = ds_new.time_counter.astype('datetime64[ns]')
    #ds_new = ds_new.rename({'time_counter': 'time'})
#     ds_new['time'] = ds_new['time'].astype('datetime64[ns]')

    if 'albedo' in variables:
        aux = variables.copy()
        aux.remove('albedo')
        ds_new =  ds_new[aux + ['alb_vis','alb_nir']]
        ds_new['albedo'] = (ds_new['alb_vis'] + ds_new['alb_nir'])*0.5
        ds_new = ds_new.drop_vars(['alb_vis','alb_nir'])
    else:
        ds_new =  ds_new[variables]

    if addByVeget:
        ds_new[variables] = ds_new[variables].sum(dim='veget')
        if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
        
#     print("Select period, last time:", ds_new.time_counter[-1].values)
    return ds_new

def plotSingleVar(ds, var2plot, timevar, year, outpath_Plots, patternSim='', patternSeason='', savePlot=True,cmap="viridis"):
    fig, ax= plt.subplots(figsize=(8,6))
    ds[var2plot].mean(dim=timevar).plot(ax=ax, cmap=cmap, robust=True)
    if 'unit' not in ds_new[var2plot].attrs or ds_new[var2plot].units=='1': unit='-' 
    else: unit=ds_new[var2plot].units
    if 'long_name' not in ds[var2plot].attrs: long_name=var2plot
    else: long_name=ds[var2plot].long_name
    ax.set_title('%s (%s) - %s' % (long_name, unit, year))
    ax.set_xlabel(""), ax.set_ylabel("")
    ax.grid(True, linestyle='--', linewidth=1., color='gray', alpha=0.7)
    if savePlot:
        fig.savefig(outpath_Plots + '%s_%s_%s_%s.png' % (patternSim,year,patternSeason,var2plot), 
                                dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    plt.close()


def plotBias(bias, variables, year, outpath_Plots, patternSim='', patternSeason='', cycleVars='', savePlot=True, cmap="RdBu_r", vmin=None, vmax=None, num_levels=None, timevar=None ):
    
    gridspec_kw={'hspace': 0.2, 'wspace': 0.1}#, 'right':0.7
    if patternSeason!='': season = {'1':' - JFM','2':' - AMJ','3':' - JAS','4':' - OND'}
    else: season={'':''}
        
    if num_levels != None:
        levels = np.linspace(vmin, vmax, num=num_levels).astype(int)
        norm = mcolors.BoundaryNorm(levels, ncolors=len(levels))
#         print("levels:", levels)
#         gridspec_kw={'hspace': 0.2, 'wspace': 0.4}#, 'right':0.7
    if timevar != None: bias = bias.mean(dim=timevar)
    
#     print("cmap:", cmap)
    if len(variables)<3: ncols=2
    else: ncols=3
    nrows = int(np.ceil(len(variables)/ncols)) # for fractions of 15 PFT
    
    ncols, nrows = len(variables), 1
    
    fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=False,sharex=False,figsize=(ncols*8,nrows*6), gridspec_kw= gridspec_kw)
    for var,ax in zip(variables, axs.flatten()):
        if num_levels==None:
            im = bias[var].plot(ax=ax, cmap=cmap, robust=True, vmin=vmin, vmax=vmax, add_colorbar=False)   
            cbar = plt.colorbar(im, ax=ax)
            cbar.set_label('')
        else: 
            im = bias[var].plot.contourf(ax=ax, cmap=cmap, robust=True, vmin=vmin, vmax=vmax, levels=num_levels, extend='both', add_colorbar=False)
            cbar = plt.colorbar(im, ax=ax)
            cbar.set_label('')
#             im = bias[var].plot(ax=ax, cmap=cmap, robust=False, vmin=vmin, vmax=vmax, norm=norm, extend='both', add_colorbar=False)
#             cbar = plt.colorbar(im, ax=ax, ticks=levels)
#             cbar.set_label('')
#             cbar.ax.set_yticklabels( levels)

        ax.set_title('%s - %s - %s' % (var,year,patternSeason))
        ax.set_xlabel(""), ax.set_ylabel("")
        ax.grid(True, linestyle='--', linewidth=1., color='gray', alpha=0.7)
        
        print('min, mean, max:', bias[var].min().values, bias[var].mean().values, bias[var].max().values)
        print(f"Robust range (2nd/98th percentiles): {np.nanpercentile(bias[var], [2, 98])}")
        
#     if num_levels != None: fig = adjustColorbar(fig, im, orientation="vertical", vmin=vmin, vmax=vmax, num=16)
    if savePlot:
        path_plot = outpath_Plots + "%s_ORC2.2_0.1deg_PFTnew_std_%s-%s_%s.png" % (patternSim, year,patternSeason,cycleVars)
        print('Save:', path_plot)
        fig.savefig(path_plot, dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    plt.close()


def compute_metrics(ds_new, ds_std, timevar, path_bias):
    # Estimate bias if it is not already done
    if not os.path.exists(path_bias.replace('Bias','RMSD')):
        print("Estimate Bias:", year)
        bias = bias_ds(ds_new, ds_std, timevar).compute()
        bias.to_netcdf( path_bias )

        print("Estimate RMSD")
        rmse = rmse_ds(ds_new, ds_std, timevar).compute()
        rmse.to_netcdf( path_bias.replace('Bias','RMSD') )
    # Read bias
    else:
        print("Read Bias/RMSD:", year)
        bias = xr.open_dataset(path_bias)
        rmse = xr.open_dataset( path_bias.replace('Bias','RMSD') ) 

    metricDict = {
            'Bias': bias,
            'RMSD': rmse,
            }
    return metricDict