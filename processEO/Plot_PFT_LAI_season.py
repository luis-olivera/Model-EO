#python -c "import sparse; print(sparse.__file__)"

import os, argparse
import os.path
import netCDF4 as nc
import glob
import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import time
import datetime as dt
from matplotlib import rcParams
#%run StatsXarray.ipynb
import pandas as pd 
from StatsXarray import *
from Plot_PFT_LAI_functions import *

import cftime

rcParams["axes.titlesize"] = 10
rcParams['font.size'] = 8
size=6

# Create job

parser = argparse.ArgumentParser()
parser.add_argument("region", action="store", type=str, help="region: amazonia, sahel, siberia, desert")
args = parser.parse_args()
region = args.region

print(region)

################ Inputs and Flags #################
#homePath = "/home/surface6/olivera/PFT/ORC2.2/"

# obsProduct = 'CCI'
obsProduct = 'Copernicus'

#region = "sahel"
# region = "amazonia"

exp_std = "FG2nd.PFTstd.%(region)s"
exp_new = "FG2nd.PFTnew.%(region)s"
# exp_step3 = "FG2PFTstep3"

# To compare only the effect of PFT: same albedo parameters
#exp_std = "FG2nd.PFTstd.%(region)s.optParam"
#exp_new = "FG2nd.PFTnew.%(region)s"

exp_compared = ''.join(exp_new.split('.%(region)s')) + '_' + ''.join(exp_std.split('.%(region)s'))
exp_compared = exp_compared.replace('FG2nd.','')

print("Experiment compared:", exp_compared)


genPath = '/scratchu/lolivera/IGCM_OUT/OL2/TEST/secsto/%(experiment)s/SRF/Output/MO/'
pattern_file_std = f"{exp_std}_*0101_*1231_1M_sechiba_history.nc" % dict(region=region)
pattern_file_new = f"{exp_new}_*0101_*1231_1M_sechiba_history.nc" % dict(region=region)


if '.optParam' in exp_std:
    pattern_file_std = f"{exp_std.replace('.optParam','')}_*0101_*1231_1M_sechiba_history.nc" % dict(region=region)


outPath = "/home/lolivera/MRLC/0.1/Comparison/"
outpath_Plots = outPath + "Plots/"

homePath = genPath % dict(experiment=exp_std % dict(region=region))
print('homePath:', homePath)

timevar = 'time'

bySeason = True
flagPlot = False # to plot individual Metric Plots
savePlot = True

# To estimate only for Summer period (JJA) : .sel(time_counter=slice('2019-06-01','2019-08-31'))
summerFlag = False
winterFlag = False

patternSeason = ""
if summerFlag: patternSeason = "_JJA"
elif winterFlag: patternSeason = "_JFM"

year_ini, year_end = 2010, 2019

# Observation path
resolution = 0.1

if obsProduct=='CCI':
    homePath_obs = f'/data/lolivera/CCI_LAI/v1.0/{resolution}/'
    #homePath_obs = f'/home/surface6/olivera/DATA/CCI_LAI/v1.0/{resolution}/Merged/'
    patternFileObs = 'LAI_X18X19'
elif obsProduct=='Copernicus':
    homePath_obs = f'/data/lolivera/LAI_Copernicus/v2.0./{resolution}/'
    patternFileObs = 'LAI'

###################################################


# pattern_file_step3 = 'FG.alb.step3_*0101_*1231_1M_sechiba_history.nc'
# pattern_file_opt = 'FG2PFTnew64_*0101_*1231_1M_sechiba_history.nc'
# pattern_file_std = 'FG2PFTstd32mpi_*0101_*1231_1M_sechiba_history.nc'
pattern_sechiba = '%(experiment)s_*0101_*1231_1M_sechiba_history.nc'

varsDict = {
    'lai': ['LAImean'],
    #'energy': ['temp_sol','netrad','fluxsens','fluxlat','LAImean','alb_vis','alb_nir'],
   }

try:
    os.makedirs(outpath_Plots)
except:
    print ("The output directory already exists %s" % outpath_Plots)


### BIAS / RMSE for the entire period: 2010 - 2019

# ds_step3 = xr.open_mfdataset( f'{homePath}{exp_step3}/{pattern_file_step3}' , concat_dim="time_counter", combine="nested", parallel=True)

print(f'Merging files in: { genPath % dict(experiment=exp_new % dict(region=region)) }{ pattern_file_new }')
print(f'Merging files in: { genPath % dict(experiment=exp_std % dict(region=region)) }{ pattern_file_std }')
print(f'Merging files in: {homePath_obs}{patternFileObs}_*_merged.nc')

ds_new = xr.open_mfdataset(
    f'{genPath % dict(experiment=exp_new % dict(region=region))}{pattern_file_new}',
    concat_dim="time_counter",
    combine="nested",
    parallel=False,  # Disable parallel reading
    lock=False,     # Disable locking if not needed
    engine='h5netcdf'  # Try alternative engine
)

ds_std = xr.open_mfdataset(
    f'{genPath % dict(experiment=exp_std % dict(region=region))}{pattern_file_std}',
    concat_dim="time_counter",
    combine="nested",
    parallel=False,  # Disable parallel reading
    lock=False,     # Disable locking if not needed
    engine='h5netcdf'  # Try alternative engine
)

obs = xr.open_mfdataset(
    f'{homePath_obs}{patternFileObs}_*_merged.nc',
    concat_dim="time",
    combine="nested",
    parallel=False,  # Disable parallel reading
    lock=False,     # Disable locking if not needed
    engine='h5netcdf'  # Try alternative engine
)

#ds_new = xr.open_mfdataset(f'{ genPath % dict(experiment=exp_new % dict(region=region)) }{ pattern_file_new }', concat_dim="time_counter", combine="nested", parallel=True)
#ds_std = xr.open_mfdataset(f'{ genPath % dict(experiment=exp_std % dict(region=region)) }{ pattern_file_std }', concat_dim="time_counter", combine="nested", parallel=True)
#obs = xr.open_mfdataset(f'{homePath_obs}{patternFileObs}_*_merged.nc', concat_dim="time", combine="nested", parallel=True)

#obs = xr.open_mfdataset(f'{homePath_obs}LAI_X18X19_*_merged.nc', concat_dim="time", combine="nested", parallel=True)

# Mask all values with less than half of possible pixels inside a coarser 0.5°
min_obs = 0.5*(resolution/(1/112))**2
obs['LAI_agg'] = obs['LAI_agg'].where(obs.LAI_count>min_obs,np.nan)

# ############### ONLY for STEP3 with monthly data ###################################################################
# grouper = xr.DataArray(pd.MultiIndex.from_arrays([obs['time'].dt.year.values, obs['time'].dt.month.values],
#                                                  names=['year','month'],), dims=['time'], coords=[obs['time']], )
# obs_month = xr.Dataset({"LAI_agg": obs['LAI_agg'].groupby(grouper).mean()})
# obs_month['group'] = [pd.Timestamp(year=group.item()[0], month=group.item()[1], day=1) for group in obs_month.group]
# # obs_month['group'] = obs_month['group'].dt.strftime('%Y-%m-%dT%H:%M:%S.%f000000')
# obs_month = obs_month.rename({'group':'time'}) 
# ####################################################################################################################

def metric_reduction(metric_prior, metric_post):
    return (1 - metric_post/metric_prior)*100
    
    
for cycleVars,variables in varsDict.items():
    
    if cycleVars!='lai':continue

    ds_new = extractVariables(ds_new, variables)
    ds_std = extractVariables(ds_std, variables)
#     ds_step3 = extractVariables(ds_step3, variables)
#     ds_step3['time'] = [pd.to_datetime(date).replace(day=1,hour=0) for date in ds_step3.time.values]
    
    ds_new['time'] = [pd.to_datetime(date).replace(hour=0) for date in ds_new.time.values]
    ds_std['time'] = [pd.to_datetime(date).replace(hour=0) for date in ds_std.time.values]

    simulations = {
        'PFTstd.optParam':ds_std,
        'PFTnew':ds_new,
#         'PFTstep3':ds_step3,
    }
    
    # Dict with Bias/RMSE
    biasDict = {}
    
    for sim in simulations.keys():
        
        # if sim!='PFTnew':continue
        
        # period =  f'{year_ini}-{year_end}'
        period =  f'{pd.to_datetime(obs.time.values[0]).year}-{pd.to_datetime(obs.time.values[-1]).year}'

        print("Align obs, sim:", sim)

        # print("Align obs, sim:", len(simulations[sim].time),len(np.unique(simulations[sim].time)) )
        
        ds_obs, ds_sim = xr.align(obs, simulations[sim])#, join='inner'

#         if sim!='PFTstep3':
#             ds_obs, ds_sim = xr.align(obs, simulations[sim])
#         else:
#             ds_obs, ds_sim = xr.align(obs_month, simulations[sim])

        if bySeason: 
            print("Prepare groups by season")
            groups_obs = ds_obs.groupby(ds_obs.time.dt.season)
            groups_sim = ds_sim.groupby(ds_sim.time.dt.season)
            
            simulations[sim] = {}
            biasDict[sim] = {}
            for (season, g_obs), (_, g_sim) in zip(groups_obs, groups_sim):
                
                #Update simulations Dict
                simulations[sim][season] = g_sim
                
                print("Compute %s errors for period: %s - season: %s" % (sim, period, season) )
                path_bias = outPath + "%s_BiasRMSE_ORC2.2_0.5deg_%s_%s-%s_%s%s.nc" % (region, sim, period, season, obsProduct, cycleVars)
                ds = compute_metrics(g_obs, g_sim, timevar, path_bias, sim)
                biasDict[sim][season] = ds
                
                #break # seasons
                if flagPlot:
                    for metric in ds.data_vars:
                        fig = plot_obs_sim_bias_zonal(g_obs, g_sim, ds[metric], f'{period} - {season}', path_bias, metric, experiment=sim, obsProduct=obsProduct, savePlot=savePlot)
                        # fig = plot_obs_sim_bias_zonal(g_obs, g_sim, ds[metric], f'{period} - {season}', path_bias, metric, experiment=sim, savePlot=savePlot)
                        #break
                        
        else:
            #Update simulations Dict
            simulations[sim] = ds_sim
        
    #         period = f'{ds_step3.time_counter[0].dt.year.values}-{ds_step3.time_counter[-1].dt.year.values}'
            path_bias = outPath + "%s_BiasRMSE_ORC2.2_0.5deg_%s_%s%s_%s%s.nc" % (region, sim, period, patternSeason, obsProduct, cycleVars)
            ds = compute_metrics(ds_obs, ds_sim, timevar, path_bias, sim)
            biasDict[sim] = ds
            if flagPlot:
                for metric in ds.data_vars:
                    fig = plot_obs_sim_bias_zonal(obs, ds_sim, ds[metric], period, path_bias, metric, experiment=sim, obsProduct=obsProduct, savePlot=savePlot)
                    # fig = plot_obs_sim_bias_zonal(ds_obs, ds_sim, ds[metric], period, path_bias, metric, experiment=sim, savePlot=savePlot)
        
        #break # simulations

#import sys
#sys.exit()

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

#         biasDict_reduction = {
#             season: metric_reduction(biasDict['PFTstd'][season], biasDict['PFTnew'][season]) for season in all_seasons if season in biasDict[sim] 
#         }

        # groups_obs is from the last simulations PFTstep3 at monthly scale instead of 5-day as used in PFTstd and PFTnew
        for season, g_obs in groups_obs:
            print("Plot bias for period: %s - season: %s" % (period, season) )

#             fig = plot_obs_bias_zonal(g_obs, simulations_inverted[season], biasDict_inverted[season], biasCol='bias', period=f'{period} - {season}', obsProduct=obsProduct)
#             fig.savefig(outPath + "%s_Bias_ORC2.2_0.5deg_2Sims_%s-%s_%s%s.png" % (region, period, season, obsProduct, cycleVars) , dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
            
            for metric in ds.data_vars:
                fig = plot_obs_bias_zonal(g_obs, simulations_inverted[season], biasDict_inverted[season], biasCol=metric, period=f'{period} - {season}', obsProduct=obsProduct, plotReduction=True, colPrior='PFTstd.optParam', colPost='PFTnew')
                fig.savefig(outPath + "%s_%s_ORC2.2_0.5deg_2Sims.optParam_%s-%s_%s%s_reduction.png" % (region, metric, period, season, obsProduct, cycleVars) , dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
                break
            
    else:
        fig = plot_obs_bias_zonal(ds_obs, simulations, biasDict, biasCol='bias', period=period, obsProduct=obsProduct)
        fig.savefig(outpath_Plots + "%s_Bias_ORC2.2_0.5deg_AllSims.optParam_%s%s_%s%s.png" % (region, period, patternSeason, obsProduct, cycleVars) ,
                    dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
