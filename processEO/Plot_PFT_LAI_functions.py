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
import pandas as pd 
from StatsXarray import *

import cftime

rcParams["axes.titlesize"] = 22
rcParams['font.size'] = 20
size=20

#  Functions
def getVariables(file_opt, variables, year, addByVeget=False, summerFlag=False, winterFlag=False, springFlag=False, fallFlag=False, meltFlag=False):
    with xr.open_dataset(file_opt) as ds_new:
        
        # change datetime to same format of Observation: '%Y-%m-%dT%H:%M:%S.%f'
        ds_new['time_counter'] = [ x.strftime('%Y-%m-%dT%H:%M:%S.%f') for x in ds_new.time_counter.values]
        ds_new = ds_new.rename({'time_counter': 'time'})
        #ds_new['time'] = ds_new['time'].astype('datetime64[ns]')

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
        elif meltFlag: ds_new = ds_new.sel(time_counter=slice('%s-05-01' % year, '%s-07-31' % year))
        
#         if addByVeget:
#             ds_new[variables] = ds_new[variables].sum(dim='veget')
#             if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
        if 'veget' in ds_new[variables].dims:
            if ('lai' not in variables) and ('gpp' not in variables):
                ds_new[variables] = ds_new[variables].sum(dim='veget')
            if 'gpp' in variables:
                ds_new['gpp'] = ds_new['gpp'].sum(dim='veget')
                ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
            if 'lai' in variables: ds_new['lai'] = ds_new['lai'].mean(dim='veget')
        
#     print("Select period, last time:", ds_new.time_counter[-1].values)
    return ds_new

def extractVariables(ds_new, variables, addByVeget=False):

    # change datetime to same format of Observation: '%Y-%m-%dT%H:%M:%S.%f'
#     ds_new['time_counter'] = [ x.strftime('%Y-%m-%dT%H:%M:%S.%f') for x in ds_new.time_counter.values]
    ds_new['time_counter'] = ds_new.time_counter.astype('datetime64[ns]')
    ds_new = ds_new.rename({'time_counter': 'time'})
#     ds_new['time'] = ds_new['time'].astype('datetime64[ns]')

    if 'albedo' in variables:
        aux = variables.copy()
        aux.remove('albedo')
        ds_new =  ds_new[aux + ['alb_vis','alb_nir']]
        ds_new['albedo'] = (ds_new['alb_vis'] + ds_new['alb_nir'])*0.5
        ds_new = ds_new.drop_vars(['alb_vis','alb_nir'])
    else:
        ds_new =  ds_new[variables]

#     if addByVeget:
#         ds_new[variables] = ds_new[variables].sum(dim='veget')
#         if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
    if 'veget' in ds_new[variables].dims:
        if ('lai' not in variables) and ('gpp' not in variables):
            ds_new[variables] = ds_new[variables].sum(dim='veget')
        if 'gpp' in variables:
            ds_new['gpp'] = ds_new['gpp'].sum(dim='veget')
            ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
        if 'lai' in variables: ds_new['lai'] = ds_new['lai'].mean(dim='veget')

#     print("Select period, last time:", ds_new.time_counter[-1].values)
    return ds_new

def update_cbar(fig, im, levels, ax):
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_ticks(levels)
    # cbar.ax.set_yticklabels([f"{lvl:.1f}" for lvl in levels])
    cbar.ax.set_yticklabels([lvl for lvl in levels])


def plot_obs_sim_bias_zonal(obs, ds_sim, bias, period, path_bias, metric, experiment='', obsProduct='CCI', colSim='LAImean', colObs='LAI_agg', savePlot=False):
    import warnings
    
    print('Plotting...',period)
    # Mean in time
    
    path_mean_obs = path_bias.replace('BiasRMSE','MeanObs').replace('PFTnew_','').replace('PFTstd_','')
    if not os.path.exists(path_mean_obs):
        obs_mean = obs[colObs].mean(dim='time', skipna=True)
        obs_mean.to_dataset(name=colObs).to_netcdf(path_mean_obs)
    else:
        obs_mean = xr.open_dataset(path_mean_obs)[colObs]
    
    path_mean_sim = path_bias.replace('BiasRMSE','MeanSim') 
    if not os.path.exists(path_mean_sim): 
        sim_mean = ds_sim[colSim].mean(dim='time', skipna=True)
        sim_mean.to_dataset(name=colSim).to_netcdf(path_mean_sim) 
    else:
        sim_mean = xr.open_dataset(path_mean_sim)[colSim]
        
#     min_obs, max_obs = obs_mean[colObs].min().values, obs_mean[colObs].max().values
#     min_sim, max_sim = sim_mean[colSim].min().values, sim_mean[colSim].max().values  
        
    min_obs, max_obs = obs_mean.min().values, obs_mean.max().values
    min_sim, max_sim = sim_mean.min().values, sim_mean.max().values

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # Ignore divide-by-NaN warnings
        # ZONAL MEAN
        obs_lat = obs_mean.mean(dim='lon').values
        sim_lat = sim_mean.mean(dim='lon').values
        # ZONAL STD
        obs_lat_std = obs_mean.std(dim='lon', skipna=True).values
        sim_lat_std = sim_mean.std(dim='lon', skipna=True).values

    # # Plot obs_mean, sim_mean, bias, zonalMean
    lat_range = obs.lat.max().values - obs.lat.min().values
    lon_range = obs.lon.max().values - obs.lon.min().values
    # print('lon_range, lat_lat, widt, height:',lon_range,lat_range,4*lon_range/3, lat_range/6)
    # gridspec_kw={'hspace': 0.3, 'wspace': 0.3}
    # fig, axes = plt.subplots(nrows=1, ncols=4, figsize=(4*lon_range/3, lat_range/6), sharey=True, gridspec_kw=gridspec_kw)
    
    nrows, ncols = 1, 4
#     size_x, size_y = 12*(lon_range) / 360, 12*(lat_range) / 180
    size_x, size_y = 3,3 
    figsize = (size_x*ncols*3 , size_y*nrows*2.5)
#     figsize = (10*size_x*ncols*3 , 10*size_y*nrows*3)
    
#     print('lon_range, lat_lat, widt, height:',lon_range,lat_range,size_x*ncols*3 , size_y*nrows*3)

    gridspec_kw={'hspace': 0.2, 'wspace': 0.1}
    fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=figsize, sharey=True, gridspec_kw=gridspec_kw)

    levels = np.linspace(0, np.max([max_obs, max_sim])*0.95, 13) # round(, 1)

    im0 = obs_mean.plot(ax=axes[0], robust=True, levels=13, vmin=0, vmax=np.max([max_obs, max_sim])*0.95 ) # , add_colorbar=False # round( ,1)
    im1 = sim_mean.plot(ax=axes[1], robust=True, levels=13, vmin=0, vmax=np.max([max_obs, max_sim])*0.95) # , add_colorbar=False  # round( ,1)
    bias.plot(ax=axes[2], robust=True, levels=20)

    # levels = im0.norm.boundaries  # assumes matplotlib.colors.BoundaryNorm is used
    
    # update_cbar(fig, im0, levels, axes[0])
    # update_cbar(fig, im1, levels, axes[1])

    for ax in axes: 
        ax.set_xlabel('')
        ax.grid(True, linestyle='--', linewidth=1., color='gray', alpha=0.7)

    axes[3].plot(obs_lat, obs['lat'].values, 'k-', label="%s-%s" % (obsProduct,colSim), lw=2, zorder=10)
    axes[3].plot(sim_lat, ds_sim['lat'].values, 'b-', label="ORCHIDEE-%s" % colSim, lw=2, zorder=10)
    axes[3].fill_betweenx( obs['lat'].values, obs_lat-obs_lat_std, obs_lat+obs_lat_std, color='k', alpha=0.3, zorder=1)
    axes[3].fill_betweenx( ds_sim['lat'].values, sim_lat-sim_lat_std, sim_lat+sim_lat_std, color='b', alpha=0.3, zorder=2)
#     axes[3].set_xlabel('LAI $(m^2/m^2)$' % colSim)
    axes[3].set_xlabel('%s' % colSim)
    axes[3].legend(loc='best')
    
    axes[0].set_title('%s %s' % (obsProduct,colSim));
    axes[1].set_title('$ORC_{%s}$ %s' % (experiment,colSim));
    axes[2].set_title('$ORC_{%s}$ - %s' % (experiment, obsProduct));
    axes[3].set_title(period);
    axes[3].grid(True);
    
    for ax in axes[:-1]: ax.set_ylabel('')
    
    #plt.tight_layout()

    if savePlot:
        fig.savefig(path_bias.replace('BiasRMSE',metric).replace('.nc','.png'), 
                    dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    return fig


def metric_reduction(metric_prior, metric_post):
    return -(1 - abs(metric_post/metric_prior))*100


def plot_obs_bias_zonal(obs, simulations, biasDict, path_bias, biasCol='bias', period='', obsProduct='CCI', plotReduction=False, colPrior='PFTstd', colPost='PFTnew',
                       colSim='LAImean', colObs='LAI_agg',):
    import warnings
    warnings.simplefilter("ignore", RuntimeWarning)  # Ignore divide-by-NaN warnings
    
    # Mean in time
    path_mean_obs = path_bias.replace('BiasRMSE','MeanObs').replace('PFTnew_','').replace('PFTstd_','')
    if not os.path.exists(path_mean_obs):
        obs_mean = obs[colObs].mean(dim='time', skipna=True)
        obs_mean.to_dataset(name=colObs).to_netcdf(path_mean_obs)
    else:
        obs_mean = xr.open_dataset(path_mean_obs)[colObs]
        
    min_obs, max_obs = obs_mean.min().values, obs_mean.max().values
    
    combined = xr.concat([ds["bias"] for ds in biasDict.values()], dim="run")
    min_sim, max_sim = combined.min().values, combined.max().values

    # # Plot obs_mean, sim_mean, bias, zonalMean
    lat_range = obs.lat.max().values - obs.lat.min().values
    lon_range = obs.lon.max().values - obs.lon.min().values
    # print('lon_range, lat_lat, widt, height:',lon_range,lat_range, (len(simulations.keys())+2)*lon_range/3, lat_range/6)
    # gridspec_kw={'hspace': 0.3, 'wspace': 0.3}
    # fig, axes = plt.subplots(nrows=1, ncols=len(simulations.keys())+2, figsize=((len(simulations.keys())+2)*lon_range/3, lat_range/6), sharey=True, gridspec_kw=gridspec_kw)
    
    nrows, ncols = 1, len(simulations.keys())+2
    
    if plotReduction: ncols+=1
    
   # size_x, size_y = 9.5*len(obs['lon'].values) / 360, 9.5*len(obs['lat'].values) / 180
#     size_x, size_y = 12*(lon_range) / 360, 12*(lat_range) / 180
    size_x, size_y = 3,3 
    figsize = (size_x*ncols*2.5 , size_y*nrows*2.5)
#     figsize = (10*size_x*ncols*3 , 10*size_y*nrows*3)
    
    print(figsize)
    gridspec_kw={'hspace': 0.2, 'wspace': 0.2}
    fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=figsize, sharey=True, gridspec_kw=gridspec_kw)#, constrained_layout=True
#     fig, axes = plt.subplots(nrows=1, ncols=len(simulations.keys())+2, figsize=(5*(len(simulations.keys())+2),12), sharey=True, gridspec_kw=gridspec_kw)
    
    # Plot Observation mean
    cbar_kwargs = {
        "shrink": 0.9,       # Keeps height at 80% of subplot
        "pad": 0.03,         # Spacing from subplot
        "fraction": 0.05,
#         "aspect": 60         # Makes colorbar 3x thinner (adjust as needed)
        }
    
    if (obsProduct=='CCILST') and (min_obs<0):
        obs_mean.plot(ax=axes[0], robust=True, levels=20, vmin=0, cbar_kwargs=cbar_kwargs)#, , vmax=round(max_obs*0.95,1) )
    else:
        obs_mean.plot(ax=axes[0], robust=True, levels=20, cbar_kwargs=cbar_kwargs)#, vmin=0, vmax=round(max_obs*0.95,1) )
    
    # Plot BIAS
    max_plot = round(max([abs(min_sim),abs(max_sim)])*0.95, 1)
    if biasCol=='bias': 
        cmap="coolwarm"
        vmin=-max_plot
    else: 
        cmap="RdYlBu_r"
        vmin=0
    for sim, bias, ax in zip(biasDict.keys(), biasDict.values(), axes.flatten()[1:-1]):
        if (obsProduct=='CCILST') and (max_plot>5):
            bias[biasCol].plot(ax=ax, robust=True, levels=21, cmap=cmap, cbar_kwargs=cbar_kwargs, vmin=-4, vmax=4) #cmap="RdYlBu_r" , vmin=vmin, vmax=max_plot,
        else:
            bias[biasCol].plot(ax=ax, robust=True, levels=21, cmap=cmap, cbar_kwargs=cbar_kwargs) #cmap="RdYlBu_r" , vmin=vmin, vmax=max_plot,
        ax.set_title('$ORC_{%s}$ - %s' % (sim,obsProduct));
    
    if plotReduction:
        bias_reduction = metric_reduction(biasDict[colPrior][biasCol], biasDict[colPost][biasCol])
        bias_reduction.plot(ax=axes[-2], robust=True, vmin=-100, vmax=100, cmap="coolwarm", levels=21, cbar_kwargs=cbar_kwargs) #cmap="RdYlBu_r"
        axes[-2].set_title(f'{biasCol} Change (%)');        
        
        
    for ax in axes: ax.set_xlabel('')
        
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # Ignore divide-by-NaN warnings
        # ZONAL MEAN & STD
        obs_lat = obs_mean.mean(dim='lon').values
        obs_lat_std = obs_mean.std(dim='lon', skipna=True).values
        
        axes[-1].plot(obs_lat, obs['lat'].values, 'k-', label="%s-%s" % (obsProduct,colSim), lw=2, zorder=10)
        axes[-1].fill_betweenx( obs['lat'].values, obs_lat-obs_lat_std, obs_lat+obs_lat_std, color='k', alpha=0.3, zorder=1)
        
        colors=['r','b','g']
        for i, (sim, ds_sim) in enumerate(zip(simulations.keys(), simulations.values())):
            
            # ZONAL MEAN & STD # ADD: to read from saved files 
            sim_lat = ds_sim[colSim].mean(dim='time').mean(dim='lon').values
            sim_lat_std = ds_sim[colSim].mean(dim='time', skipna=True).std(dim='lon', skipna=True).values
            axes[-1].plot(sim_lat, ds_sim['lat'].values, color=colors[i], ls='-', label=sim, lw=2, zorder=10)
            axes[-1].fill_betweenx( ds_sim['lat'].values, sim_lat-sim_lat_std, sim_lat+sim_lat_std, color=colors[i], alpha=0.3, zorder=2)
            
#         axes[-1].set_xlabel('LAI $(m^2/m^2)$')
        axes[-1].set_xlabel('%s' % colSim);
        axes[-1].legend(loc='best')
    
#     axes[0].set_title('%s LAI' % obsProduct);
    axes[0].set_title('%s %s' % (obsProduct,colSim));
    axes[-1].set_title(period); axes[-1].grid(True);
    for ax in axes[:-1]: 
        ax.set_ylabel('')
        ax.grid(True, linestyle='--', linewidth=1., color='gray', alpha=0.7)
    #plt.tight_layout()
        
    return fig


def compute_metrics(ds_obs, ds_sim, timevar, path_bias, sim):     
    # Estimate bias if it is not already done
    if not os.path.exists(path_bias): # path_bias.replace('Bias','RMSD')

        print("Estimate Bias")
        bias = bias_ds(ds_sim['LAImean'].chunk(dict(time=-1)), ds_obs['LAI_agg'].chunk(dict(time=-1)), timevar).compute()
        print("Estimate RMSE")
        rmse = rmse_ds(ds_sim['LAImean'].chunk(dict(time=-1)), ds_obs['LAI_agg'].chunk(dict(time=-1)), timevar).compute()

        ds = xr.Dataset({"bias": bias, "rmse": rmse})
        ds.to_netcdf( path_bias )
    # Read bias
    else:
        print("Read Bias/RMSD:", path_bias)
        ds = xr.open_dataset(path_bias)

    return ds
