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
%run StatsXarray.ipynb
import pandas as pd 

import cftime

rcParams["axes.titlesize"] = 18
rcParams['font.size'] = 16
size=15

################ Inputs and Flags #################
homePath = "/home/surface6/olivera/PFT/ORC2.2/"

# obsProduct = 'CCI'
obsProduct = 'Copernicus'

exp_std = "FG2PFTstd"
exp_new = "FG2PFTnew"
exp_step3 = "FG2PFTstep3"

timevar = 'time'

by_season = True
flagPlot = False
savePlot = True

# To estimate only for Summer period (JJA) : .sel(time_counter=slice('2019-06-01','2019-08-31'))
summerFlag = False
winterFlag = False

patternSeason = ""
if summerFlag: patternSeason = "_JJA"
elif winterFlag: patternSeason = "_JFM"

year_ini, year_end = 2010, 2019
###################################################


outPath = homePath + "Comparison/"
outpath_Plots = outPath + "Plots/"

pattern_file_step3 = 'FG.alb.step3_*0101_*1231_1M_sechiba_history.nc'
pattern_file_opt = 'FG2PFTnew64_*0101_*1231_1M_sechiba_history.nc'
pattern_file_std = 'FG2PFTstd32mpi_*0101_*1231_1M_sechiba_history.nc'

varsDict = {#'energy' : ['alb_vis','alb_nir','temp_sol','netrad','fluxsens','fluxlat'], #,'swdown','lwdown'
#     'ETgpp' : ['evapnu','transpir','inter','gpp'],        
#     'energyTotalAlb' : ['albedo','temp_sol','netrad','fluxsens','fluxlat'],
#     'water' : ['mrsos','mrso','evapnu'],#'evap','LAImean', #,'humrel'
#     'waterVeget' : ['transpir','inter'],
#     'carbon' : ['lai','gpp'],#,'npp'
#     'snow'   : ['snow','snowage','frac_snow','snowage_glob','DelSWE_daily'],
#     'snowAlb': ['albedo','DelSWE_daily','snow','frac_snow'],
#     'meteo': ['tair','swdown','rain','snowf'],
    'lai': ['LAImean'],
    'energy': ['temp_sol','netrad','fluxsens','fluxlat','LAImean','alb_vis','alb_nir'],
   }

try:
    os.makedirs(outpath_Plots)
except:
    print ("The output directory already exists %s" % outpath_Plots)
    
file_opt = glob.glob(homePath + exp_new + "/*.nc")
file_std = glob.glob(homePath + exp_std + "/*.nc")
file_opt.sort()
file_std.sort()

# Observation path
resolution = 0.5
if obsProduct=='CCI':
    homePath_obs = f'/home/surface6/olivera/DATA/CCI_LAI/v1.0/{resolution}/Merged/'
    patternFileObs = 'LAI_X18X19'
elif obsProduct=='Copernicus':
    homePath_obs = f'/home/surface6/olivera/DATA/LAI_Copernicus/v2.0./{resolution}/Merged/'
    patternFileObs = 'LAI'

#  Functions
def getVariables(file_opt, variables, year, addByVeget=False, summerFlag=False, winterFlag=False, springFlag=False, fallFlag=False, meltFlag=False):
    with xr.open_dataset(file_opt) as ds_new:
        
        # change datetime to same format of Observation: '%Y-%m-%dT%H:%M:%S.%f'
        ds_new['time_counter'] = [ x.strftime('%Y-%m-%dT%H:%M:%S.%f') for x in ds_new.time_counter.values]
        ds_new = ds_new.rename({'time_counter': 'time'})
        ds_new['time'] = ds_new['time'].astype('datetime64[ns]')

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
        
        if addByVeget:
            ds_new[variables] = ds_new[variables].sum(dim='veget')
            if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
        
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

    if addByVeget:
        ds_new[variables] = ds_new[variables].sum(dim='veget')
        if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
        
#     print("Select period, last time:", ds_new.time_counter[-1].values)
    return ds_new

def plot_obs_sim_bias_zonal(obs, ds_sim, bias, period, path_bias, metric, experiment='', savePlot=False):
    import warnings
    
    # Mean in time
    obs_mean = obs['LAI_agg'].mean(dim='time')
    sim_mean = ds_sim['LAImean'].mean(dim='time')

    min_obs, max_obs = obs_mean.min().values, obs_mean.max().values
    min_sim, max_sim = sim_mean.min().values, sim_mean.max().values

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # Ignore divide-by-NaN warnings
        # ZONAL MEAN
        obs_lat = obs['LAI_agg'].mean(dim='time').mean(dim='lon').values
        sim_lat = ds_sim['LAImean'].mean(dim='time').mean(dim='lon').values
        # ZONAL STD
        obs_lat_std = obs['LAI_agg'].mean(dim='time', skipna=True).std(dim='lon', skipna=True).values
        sim_lat_std = ds_sim['LAImean'].mean(dim='time', skipna=True).std(dim='lon', skipna=True).values

    # Plot obs_mean, sim_mean, bias, zonalMean
    gridspec_kw={'hspace': 0.3, 'wspace': 0.3}
    fig, axes = plt.subplots(nrows=1, ncols=4, figsize=(20,12), sharey=True, gridspec_kw=gridspec_kw)

    obs_mean.plot(ax=axes[0], robust=True, levels=13, vmin=0, vmax=round(np.max([max_obs, max_sim])*0.95,1) )
    sim_mean.plot(ax=axes[1], robust=True, levels=13, vmin=0, vmax=round(np.max([max_obs, max_sim])*0.95,1) )
    bias.plot(ax=axes[2], robust=True, levels=20)

    for ax in axes: ax.set_xlabel('')

    axes[3].plot(obs_lat, obs['lat'].values, 'k-', label="CCI-LAI", lw=2, zorder=10)
    axes[3].plot(sim_lat, ds_sim['lat'].values, 'b-', label="ORCHIDEE-LAI", lw=2, zorder=10)
    axes[3].fill_betweenx( obs['lat'].values, obs_lat-obs_lat_std, obs_lat+obs_lat_std, color='k', alpha=0.3, zorder=1)
    axes[3].fill_betweenx( ds_sim['lat'].values, sim_lat-sim_lat_std, sim_lat+sim_lat_std, color='b', alpha=0.3, zorder=2)
    axes[3].set_xlabel('LAI $(m^2/m^2)$')
    axes[3].legend(loc='upper right')
    
    axes[0].set_title('CCI LAI');
    axes[1].set_title('$ORC_{%s}$ LAI' % experiment);
    axes[2].set_title('$ORC_{%s}$ - CCI' % experiment);
    axes[3].set_title(period);
    axes[3].grid(True);
    
    for ax in axes[:-1]: ax.set_ylabel('')
    
    if savePlot:
        fig.savefig(path_bias.replace('BiasRMSE',metric).replace('.nc','.png'), 
                    dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    return fig

def plot_obs_bias_zonal(obs, simulations, biasDict, biasCol='bias', period=''):
    import warnings
    warnings.simplefilter("ignore", RuntimeWarning)  # Ignore divide-by-NaN warnings
    
    # Mean in time
    obs_mean = obs['LAI_agg'].mean(dim='time')
    min_obs, max_obs = obs_mean.min().values, obs_mean.max().values
    
    combined = xr.concat([ds["bias"] for ds in biasDict.values()], dim="run")
    min_sim, max_sim = combined.min().values, combined.max().values

    # Plot obs_mean, sim_mean, bias, zonalMean
    nrows, ncols = 1, len(simulations.keys())+2
    
    size_x, size_y = 360*5 / len(obs['lon'].values) , 180*5 / len(obs['lat'].values) 
    figsize = (size_x*(len(simulations.keys())+2), nrows*size_y)
    
    gridspec_kw={'hspace': 0.3, 'wspace': 0.3}
    fig, axes = plt.subplots(nrows=1, ncols=len(simulations.keys())+2, figsize=figsize, sharey=True, gridspec_kw=gridspec_kw)
    
    # Plot Observation mean
    obs_mean.plot(ax=axes[0], robust=True, levels=20)#, vmin=0, vmax=round(max_obs*0.95,1) )
    
    # Plot BIAS
    max_plot = round(max([abs(min_sim),abs(max_sim)])*0.95, 1)
    for sim, bias, ax in zip(biasDict.keys(), biasDict.values(), axes.flatten()[1:-1]):
        bias[biasCol].plot(ax=ax, robust=True, vmin=-max_plot, vmax=max_plot, cmap="coolwarm") #cmap="RdYlBu_r"
        ax.set_title('$ORC_{%s}$ - CCI' % sim);
    for ax in axes: ax.set_xlabel('')
        
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # Ignore divide-by-NaN warnings
        # ZONAL MEAN & STD
        obs_lat = obs['LAI_agg'].mean(dim='time').mean(dim='lon').values
        obs_lat_std = obs['LAI_agg'].mean(dim='time', skipna=True).std(dim='lon', skipna=True).values
        
        axes[-1].plot(obs_lat, obs['lat'].values, 'k-', label="CCI-LAI", lw=2, zorder=10)
        axes[-1].fill_betweenx( obs['lat'].values, obs_lat-obs_lat_std, obs_lat+obs_lat_std, color='k', alpha=0.3, zorder=1)
        
        colors=['r','b','g']
        for i, (sim, ds_sim) in enumerate(zip(simulations.keys(), simulations.values())):
            # ZONAL MEAN & STD
            sim_lat = ds_sim['LAImean'].mean(dim='time').mean(dim='lon').values
            sim_lat_std = ds_sim['LAImean'].mean(dim='time', skipna=True).std(dim='lon', skipna=True).values
            axes[-1].plot(sim_lat, ds_sim['lat'].values, color=colors[i], ls='-', label=sim, lw=2, zorder=10)
            axes[-1].fill_betweenx( ds_sim['lat'].values, sim_lat-sim_lat_std, sim_lat+sim_lat_std, color=colors[i], alpha=0.3, zorder=2)
            
        axes[-1].set_xlabel('LAI $(m^2/m^2)$')
        axes[-1].legend(loc='upper right')
    
    axes[0].set_title('CCI LAI');
    axes[-1].set_title(period); axes[-1].grid(True);
    for ax in axes[:-1]: ax.set_ylabel('')
        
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


### BIAS / RMSE for the entire period: 2010 - 2019

ds_step3 = xr.open_mfdataset( f'{homePath}{exp_step3}/{pattern_file_step3}' , concat_dim="time_counter", combine="nested", parallel=True)
ds_new = xr.open_mfdataset( f'{homePath}{exp_new}/{pattern_file_opt}' , concat_dim="time_counter", combine="nested", parallel=True)
ds_std = xr.open_mfdataset( f'{homePath}{exp_std}/{pattern_file_std}' , concat_dim="time_counter", combine="nested", parallel=True)
obs = xr.open_mfdataset(f'{homePath_obs}{patternFileObs}_*_merged.nc', concat_dim="time", combine="nested", parallel=True)
# obs = xr.open_mfdataset(f'{homePath_obs}LAI_X18X19_*_merged.nc', concat_dim="time", combine="nested", parallel=True)

# Mask all values with less than half of possible pixels inside a coarser 0.5°
min_obs = resolution*(0.5/(1/112))**2
obs['LAI_agg'] = obs['LAI_agg'].where(obs.LAI_count>min_obs,np.nan)

############### ONLY for STEP3 with monthly data ###########################################################################
grouper = xr.DataArray(pd.MultiIndex.from_arrays([obs['time'].dt.year.values, obs['time'].dt.month.values],
                                                 names=['year','month'],), dims=['time'], coords=[obs['time']], )
obs_month = xr.Dataset({"LAI_agg": obs['LAI_agg'].groupby(grouper).mean()})
obs_month['group'] = [pd.Timestamp(year=group.item()[0], month=group.item()[1], day=1) for group in obs_month.group]
# obs_month['group'] = obs_month['group'].dt.strftime('%Y-%m-%dT%H:%M:%S.%f000000')
obs_month = obs_month.rename({'group':'time'}) 
###############################################################################################################################

for cycleVars,variables in varsDict.items():
    
    if cycleVars!='lai':continue

    ds_new = extractVariables(ds_new, variables)
    ds_std = extractVariables(ds_std, variables)
    ds_step3 = extractVariables(ds_step3, variables)
    ds_step3['time'] = [pd.to_datetime(date).replace(day=1,hour=0) for date in ds_step3.time.values]
    
    simulations = {
        'PFTstd':ds_std,
        'PFTnew':ds_new,
        'PFTstep3':ds_step3,
    }
    
    # Dict with Bias/RMSE
    biasDict = {}
    
    for sim in simulations.keys():
        
#         if sim!='PFTstep3':continue
        
        period =  f'{year_ini}-{year_end}'
        
        print("Align obs, sim:", sim)
        if sim!='PFTstep3':
            obs, ds_sim = xr.align(obs, simulations[sim])
        else:
            obs, ds_sim = xr.align(obs_month, simulations[sim])

        if by_season: 
            print("Prepare groups by season")
            groups_obs = obs.groupby(obs.time.dt.season)
            groups_sim = ds_sim.groupby(ds_sim.time.dt.season)
            
            simulations[sim] = {}
            biasDict[sim] = {}
            for (season, g_obs), (_, g_sim) in zip(groups_obs, groups_sim):
                
                #Update simulations Dict
                simulations[sim][season] = g_sim
                
                print("Compute %s errors for period: %s - season: %s" % (sim, period, season) )
                path_bias = outPath + "BiasRMSE_ORC2.2_0.5deg_%s_%s-%s_%s.nc" % (sim, period, season,cycleVars)
                ds = compute_metrics(g_obs, g_sim, timevar, path_bias, sim)
                biasDict[sim][season] = ds
                
#                 break # seasons
                if flagPlot:
                    for metric in ds.data_vars:
                        fig = plot_obs_sim_bias_zonal(g_obs, g_sim, ds[metric], period, path_bias, metric, experiment=sim, savePlot=savePlot)
            
        else:
            #Update simulations Dict
            simulations[sim] = ds_sim
        
    #         period = f'{ds_step3.time_counter[0].dt.year.values}-{ds_step3.time_counter[-1].dt.year.values}'
            path_bias = outPath + "BiasRMSE_ORC2.2_0.5deg_%s_%s%s_%s.nc" % (sim, period, patternSeason,cycleVars)
            ds = compute_metrics(obs, ds_sim, timevar, path_bias, sim)
            biasDict[sim] = ds
            if flagPlot:
                for metric in ds.data_vars:
                    fig = plot_obs_sim_bias_zonal(obs, ds_sim, ds[metric], f'{period} - {season}', path_bias, metric, experiment=sim, savePlot=savePlot)
        
#         break # simulations


if bySeason:
    all_seasons = groups_obs.groups.keys()
    # Invert the dictionary
    biasDict_inverted = {
        season: { 
            sim: biasDict[sim][season] for sim in biasDict if season in biasDict[sim] 
        } for season in all_seasons
    }

    simulations_inverted = {
        season: { 
            sim: simulations[sim][season] for sim in simulations if season in simulations[sim] 
        } for season in all_seasons
    }
    # groups_obs is from the last simulations PFTstep3 at monthly scale instead of 5-day as used in PFTstd and PFTnew
    for season, g_obs in groups_obs:
        print("Plot bias for period: %s - season: %s" % (period, season) )
        fig = plot_obs_bias_zonal(g_obs, simulations_inverted[season], biasDict_inverted[season], biasCol='bias', period=f'{period} - {season}')
        fig.savefig(outPath + "Bias_ORC2.2_0.5deg_AllSims_%s-%s_%s.png" % (period, season, cycleVars) ,
                    dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
        
else:
    fig = plot_obs_bias_zonal(obs, simulations, biasDict, biasCol='bias', period=period)
    fig.savefig(outPath + "Bias_ORC2.2_0.5deg_AllSims_%s%s_%s.png" % (period, patternSeason,cycleVars) ,
                dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)