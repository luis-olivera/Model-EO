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
import pandas as pd 
# %run StatsXarray.ipynb
from StatsXarray import *
from Plot_PFT_LAI_functions import *

import cftime

rcParams["axes.titlesize"] = 22
rcParams['font.size'] = 20
size=20

# Create job

parser = argparse.ArgumentParser()
parser.add_argument("region", action="store", type=str, help="region: amazonia, sahel, Siberia2, siberia, desert")
parser.add_argument("obsProduct", action="store", type=str, help="region: CCI, Copernicus, GLEAM, CCILST, AlbMODIS, CCISnow")

args = parser.parse_args()
region = args.region
obsProduct = args.obsProduct

year_ini, year_end = 2017, 2019

################ Inputs and Flags #################
#homePath = "/home/surface6/olivera/PFT/ORC2.2/"

# obsProduct = 'CCI'
# obsProduct = 'Copernicus'
# obsProduct = 'GLEAM'
# obsProduct = 'AlbMODIS'
# obsProduct = 'CCILST'
# obsProduct = 'CCISnow'

print(region)
print(obsProduct)

exp_std = "FG2nd.PFTstd.%(region)s"
exp_new = "FG2nd.PFTnew.%(region)s"
# exp_step3 = "FG2PFTstep3"

# To compare only the effect of PFT: same albedo parameters
#exp_std = "FG2nd.PFTstd.%(region)s.optParam"
#exp_new = "FG2nd.PFTnew.%(region)s"

exp_compared = ''.join(exp_new.split('.%(region)s')) + '_' + ''.join(exp_std.split('.%(region)s'))
exp_compared = exp_compared.replace('FG2nd.','')

print("Experiment compared:", exp_compared)

genPath = '/home/surface6/olivera/MRLC/'

# genPath = '/scratchu/lolivera/IGCM_OUT/OL2/TEST/secsto/%(experiment)s/SRF/Output/MO/'
pattern_file_std = f"{exp_std}_*0101_*1231_1M_sechiba_history_subset.nc" % dict(region=region)
pattern_file_new = f"{exp_new}_*0101_*1231_1M_sechiba_history_subset.nc" % dict(region=region)

if '.optParam' in exp_std:
    pattern_file_std = f"{exp_std.replace('.optParam','')}_*0101_*1231_1M_sechiba_history.nc" % dict(region=region)

# CCI-LST
if obsProduct=='CCILST':
    pattern_file_std = f"{exp_std}.HF_*0101_*1231_HF_sechiba_out_2.nc" % dict(region=region)
    pattern_file_new = f"{exp_new}.HF_*0101_*1231_HF_sechiba_out_2.nc" % dict(region=region)
    
outPath = "/home/lolivera/MRLC/0.1/Comparison/"
outPath = "/home/surface6/olivera/MRLC/Comparison/"
outpath_Plots = outPath + "Plots/"

homePath = genPath % dict(experiment=exp_std % dict(region=region))
print('homePath:', homePath)

timevar = 'time'

bySeason = True
flagPlot = True #True # to plot individual Metric Plots
savePlot = True

# To estimate only for Summer period (JJA) : .sel(time_counter=slice('2019-06-01','2019-08-31'))
summerFlag = False
winterFlag = False

patternSeason = ""
if summerFlag: patternSeason = "_JJA"
elif winterFlag: patternSeason = "_JFM"

if year_ini == year_end:
    year=year_ini
    
# year=2017
# Observation path
resolution = 0.1

varsDict = { 'lai': ['LAImean'] } # varsDict = { 'lai': 'LAImean' }

if obsProduct=='CCI':
    homePath_obs = f'/data/lolivera/CCI_LAI/v1.0/{resolution}/'
    #homePath_obs = f'/home/surface6/olivera/DATA/CCI_LAI/v1.0/{resolution}/Merged/'
    patternFileObs = 'LAI_X18X19'
    
elif obsProduct=='Copernicus':
    homePath_obs = f'/data/lolivera/LAI_Copernicus/v2.0./{resolution}/'
    patternFileObs = 'LAI'
    
elif obsProduct=='GLEAM':
#     homePath_obs = f'/home/surface6/olivera/DATA/GLEAMv4.2a/daily/201[8-9]/'
    homePath_obs = f'/home/surface6/olivera/DATA/GLEAMv4.2a/daily/{year}/'
#     patternFileObs defined in Loop per variables
    varsDict = {
        'transpir': 'Et',
        'evap': 'E',
        'fluxsens': 'H',
        'evapnu': 'Eb',
        'inter': 'Ei',
        'mrsos': 'SMs',
        'mrso': 'SMrz',
       }

elif obsProduct == 'AlbMODIS':
    homePath_obs = "/home/surface8/rsanmart/MODIS/Albedo/MCD43C3/v061/netcdf/merged/"
    patternFileObs = "MCD43C3_v061_0.05_daily_*.nc"
    fraction_direct = 0.5
    varsDict = {'alb_vis': 'alb_vis',
                'alb_nir': 'alb_nir',
               }     
elif obsProduct == 'CCILST':
    homePath_obs = f'/home/surface6/olivera/DATA/CCI_LST/v1.00/{resolution}/Merged/'
    patternFileObs = f'LST_*_{region}.nc'
    original_resolution = 0.05  # 1/12
    maxObs = int((resolution/(original_resolution))**2)
    varsDict = { 'temp_sol': 'lst_agg'} #varsDict = { 'temp_sol': 'lst'}

elif obsProduct == 'CCISnow':
    homePath_obs = "/home/surface4/acuynet/CCI_Snow/SWE/0.1deg/"
    patternFileObs = "*_0.1deg_ESACCI-L3C_SNOW-SWE-SSMIS_DMSP-fv3.1.nc"
    varsDict = { 'snow': 'swe'}
    
###################################################


try:
    os.makedirs(outpath_Plots)
except:
    print ("The output directory already exists %s" % outpath_Plots)


### BIAS / RMSE for the entire period: 2010 - 2019

def preprocess_albedo(ds):
    return ds[['Albedo_BSA_nir', 'Albedo_WSA_nir', 'Albedo_BSA_vis', 'Albedo_WSA_vis', 'Albedo_Quality']]

def compute_metrics(ds_obs, ds_sim, timevar, path_bias, sim, colSim='fluxsens', colObs='H', obsProduct=None):     
    # Estimate bias if it is not already done
    
    if not os.path.exists(path_bias) or os.path.exists(path_bias): # path_bias.replace('Bias','RMSD')
        print("Estimate Bias/RMSE")
        bias = bias_ds(ds_sim[colSim].chunk(dict(time=-1)), ds_obs[colObs].chunk(dict(time=-1)), timevar).compute()
        rmse = rmse_ds(ds_sim[colSim].chunk(dict(time=-1)), ds_obs[colObs].chunk(dict(time=-1)), timevar).compute()

        ds = xr.Dataset({"bias": bias, "rmse": rmse})
        ds.to_netcdf( path_bias )
    # Read bias
    else:
        print("Read Bias/RMSD:", path_bias)
        ds = xr.open_dataset(path_bias)

    return ds

print(f'Merging files in: { genPath }{ pattern_file_new }')
print(f'Merging files in: { genPath }{ pattern_file_std }')

if year_ini != year_end:
    ds_new_all = xr.open_mfdataset(
    #     f'{genPath % dict(experiment=exp_new % dict(region=region))}{pattern_file_new}',
        f'{genPath}{pattern_file_new}',
        concat_dim="time_counter",
        combine="nested",
        parallel=False,  # Disable parallel reading
        lock=False,     # Disable locking if not needed
        engine='h5netcdf'  # Try alternative engine
    )

    ds_std_all = xr.open_mfdataset(
    #     f'{genPath % dict(experiment=exp_std % dict(region=region))}{pattern_file_std}',
        f'{genPath}{pattern_file_std}',
        concat_dim="time_counter",
        combine="nested",
        parallel=False,  # Disable parallel reading
        lock=False,     # Disable locking if not needed
        engine='h5netcdf'  # Try alternative engine
    )
else:
    year=year_ini
    ds_new_all = xr.open_dataset(
    #     f'{genPath % dict(experiment=exp_new % dict(region=region))}{pattern_file_new}',
        f'{genPath}{pattern_file_new}'.replace('*',str(year)), engine='h5netcdf'
    )

    ds_std_all = xr.open_dataset(
    #     f'{genPath % dict(experiment=exp_std % dict(region=region))}{pattern_file_std}',
        f'{genPath}{pattern_file_std}'.replace('*',str(year)), engine='h5netcdf'
    )

    
if obsProduct == 'AlbMODIS':
    if year_ini == year_end:
        obs = xr.open_dataset(f'{homePath_obs}{patternFileObs}'.replace('*', str(year)), engine='h5netcdf')
    else:
        patternFileObs = f"MCD43C3_v061_0.05_daily_201*_{region}.nc"
        obs = xr.open_mfdataset(
            f'{homePath_obs}{patternFileObs}',
            concat_dim="time",
            combine="nested",
            parallel=False,
            lock=False,
            engine='h5netcdf',
            preprocess=preprocess_albedo,
            )

    obs = obs.rename({'latitude':'lat', 'longitude':'lon'})
    obs = obs.interp(lat=ds_new_all.lat, lon=ds_new_all.lon)
    #new_chunks = {'time': 30, 'lat': 100, 'lon': 100}
    #obs = obs.chunk(new_chunks)
    #print('Chunks obs:',obs.chunks)

    obs['alb_vis'] = obs['Albedo_BSA_vis'] * fraction_direct + (1 - fraction_direct) * obs['Albedo_WSA_vis']
    obs['alb_nir'] = obs['Albedo_BSA_nir'] * fraction_direct + (1 - fraction_direct) * obs['Albedo_WSA_nir']

    obs['alb_vis'] = obs['alb_vis'].where(obs['Albedo_Quality'] == 0, np.nan)
    obs['alb_nir'] = obs['alb_nir'].where(obs['Albedo_Quality'] == 0, np.nan)

    vars2drop = [x for x in obs.data_vars if x not in ['alb_vis', 'alb_nir']]
    obs = obs.drop_vars(vars2drop)

    
for cycleVars,variables in varsDict.items():
    
#     if variables == 'alb_vis':continue
    
    print(f'Merging files in: {homePath_obs}{patternFileObs}')
    
    ds_new = extractVariables(ds_new_all, [cycleVars, 'evap'])
    ds_std = extractVariables(ds_std_all, [cycleVars, 'evap'])  
    
    if 'mrso' in ds_new.data_vars: 
        ds_new['mrso'] = ds_new['mrso'] / (1000*2.0)   # 2 m
        ds_std['mrso'] = ds_std['mrso'] / (1000*2.0)   # 2 m
    if 'mrsos' in ds_new.data_vars: 
        ds_new['mrsos'] = ds_new['mrsos'] / (1000*0.1) # top 10cm
        ds_std['mrsos'] = ds_std['mrsos'] / (1000*0.1) # top 10cm
        
    if obsProduct != 'CCILST':
        ds_new['time'] = [pd.to_datetime(date).replace(hour=0) for date in ds_new.time.values]
        ds_std['time'] = [pd.to_datetime(date).replace(hour=0) for date in ds_std.time.values]
    
    if obsProduct == 'GLEAM' or obsProduct == 'CCISnow':
        
        if obsProduct == 'GLEAM': patternFileObs = f'{variables}_*_GLEAM_v4.2a.nc' # 'H_2019_GLEAM_v4.2a.nc', 
        
        print(f'Merging files in: {homePath_obs}{patternFileObs}')

        if year_ini == year_end:
            obs = xr.open_dataset(f'{homePath_obs}{patternFileObs}'.replace('*',str(year)), engine='h5netcdf')
        else:
#            homePath_obs = f'/home/surface6/olivera/DATA/GLEAMv4.2a/daily/201*/'
            if obsProduct == 'GLEAM': homePath_obs = f'/data/lolivera/GLEAMv4.2a/daily/201*/'
        
            obs = xr.open_mfdataset(
                f'{homePath_obs}{patternFileObs}',
                concat_dim="time",
                combine="nested",
                parallel=False,
                lock=False,
                engine='h5netcdf',
                )
        print('Interpolate Obs lat/lon to ORCHIDEE lat/lon')
        obs = obs.interp(lat=ds_new.lat, lon=ds_new.lon)
        # convert soil moisture from kg/m2 to m3/m3
        
    elif obsProduct == 'CCILST':
        
        if year_ini != year_end:
                obs = xr.open_mfdataset(
                    f'{homePath_obs}{patternFileObs}',
                    concat_dim="time",
                    combine="nested",
                    parallel=False,  # Disable parallel reading
                    lock=False,     # Disable locking if not needed
                    engine='h5netcdf',  # Try alternative engine
                )
        else:
            obs = xr.open_dataset(f'{homePath_obs}{patternFileObs}'.replace('*', str(year)), engine='h5netcdf')
            
#         with xr.open_dataset(f'{homePath_obs}{patternFileObs}'.replace('*', str(year)), engine='h5netcdf') as obs:
        obs[variables] = obs[variables] - 273.15
        mask = (obs['lst_count'] > maxObs*0.5) * (obs['lst_uncertainty'] <= 3)
        obs[variables] = obs[variables].where(mask, np.nan)
        # Adjust time to the center of Time observation: +30 min
        obs['time'] = pd.to_datetime(obs['time'].values) + dt.timedelta(minutes=30)  
        
        ds_new['time'] = [pd.to_datetime(date).replace(minute=0) for date in ds_new.time.values]
        ds_std['time'] = [pd.to_datetime(date).replace(minute=0) for date in ds_std.time.values]
        

#     else:
#         obs = xr.open_dataset(f'{homePath_obs}{patternFileObs}'.replace('*',str(year)), engine='h5netcdf')
#         obs = obs.interp(lat=ds_new.lat, lon=ds_new.lon)
        
        
    simulations = {
        'PFTstd':ds_std,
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

#         ds_obs, ds_sim = xr.align(obs, simulations[sim])#, join='inner'
        ds_obs, ds_sim = xr.align(obs, simulations[sim])#, join='override', join='inner'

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
#                 path_bias = outPath + "%s_BiasRMSE_ORC2.2_0.5deg_%s_%s-%s_%s%s.nc" % (region, sim, period, season, obsProduct, cycleVars)
                path_bias = outPath + "%s_BiasRMSE_ORC2.2_%sdeg_%s_%s-%s_%s%s.nc" % (region, resolution, sim, period, season, obsProduct, variables)
                ds = compute_metrics(g_obs, g_sim, timevar, path_bias, sim, colSim=cycleVars, colObs=variables, obsProduct=obsProduct)
                biasDict[sim][season] = ds
                
                #break # seasons
                if flagPlot:
                    for metric in ds.data_vars:
                        fig = plot_obs_sim_bias_zonal(g_obs, g_sim, ds[metric], f'{period} - {season}', path_bias, metric, experiment=sim, 
                                                      obsProduct=obsProduct, colSim=cycleVars, colObs=variables, savePlot=savePlot)
                        # fig = plot_obs_sim_bias_zonal(g_obs, g_sim, ds[metric], f'{period} - {season}', path_bias, metric, experiment=sim, savePlot=savePlot)
#                         break
#                 break
                        
        else:
            #Update simulations Dict
            simulations[sim] = ds_sim
        
    #         period = f'{ds_step3.time_counter[0].dt.year.values}-{ds_step3.time_counter[-1].dt.year.values}'
#             path_bias = outPath + "%s_BiasRMSE_ORC2.2_0.5deg_%s_%s%s_%s%s.nc" % (region, sim, period, patternSeason, obsProduct, cycleVars)
            path_bias = outPath + "%s_BiasRMSE_ORC2.2_%sdeg_%s_%s%s_%s%s.nc" % (region, resolution, sim, period, patternSeason, obsProduct, variables)
            ds = compute_metrics(ds_obs, ds_sim, timevar, path_bias, sim, colSim=cycleVars, colObs=variables, obsProduct=obsProduct)
            biasDict[sim] = ds
            if flagPlot:
                for metric in ds.data_vars:
                    fig = plot_obs_sim_bias_zonal(obs, ds_sim, ds[metric], period, path_bias, metric, experiment=sim, 
                                                  obsProduct=obsProduct,  colSim=cycleVars, colObs=variables, savePlot=savePlot)
                    # fig = plot_obs_sim_bias_zonal(ds_obs, ds_sim, ds[metric], period, path_bias, metric, experiment=sim, savePlot=savePlot)
        
#         break # simulations

#     import sys
#     sys.exit()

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
            
            path_bias = outPath + "%s_BiasRMSE_ORC2.2_%sdeg_%s_%s-%s_%s%s.nc" % (region, resolution, sim, period, season, obsProduct, variables)
            for metric in ds.data_vars:
                
                fig = plot_obs_bias_zonal(g_obs, simulations_inverted[season], biasDict_inverted[season], path_bias, biasCol=metric, period=f'{period} - {season}', 
                                          obsProduct=obsProduct, plotReduction=True, colPrior=list(simulations.keys())[0], colPost=list(simulations.keys())[1],
                                         colSim=cycleVars, colObs=variables)
#                 fig.savefig(outPath + "%s_%s_ORC2.2_0.5deg_2Sims.optParam_%s-%s_%s%s_reduction.png" % (region, metric, period, season, obsProduct, cycleVars) ,
                fig.savefig(outPath + "%s_%s_ORC2.2_%sdeg_2Sims.optParam_%s-%s_%s%s_reduction.png" % (region, resolution, metric, period, season, obsProduct, variables) ,
                            dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
#                 break
                
            # PLOT OBS
            if obsProduct == 'CCILST':
                nobs=np.isfinite(g_obs[variables]).sum(dim='time')
                uncert = g_obs['lst_uncertainty'].where(g_obs['lst_uncertainty']<=3,np.nan).mean(dim='time')
                obs_mean = g_obs[variables].mean(dim='time')

                fig, axes = plt.subplots(nrows=1, ncols=3, figsize=(24,5), sharey=True)#,constrained_layout=True
                obs_mean.plot(ax=axes[0],levels=20)
                uncert.plot(ax=axes[1],levels=20)
                nobs.plot(ax=axes[2],levels=20)
                axes[0].set_title('Average %s - %s' % (obsProduct,season));
                axes[1].set_title('lst_uncertainty %s - %s' % (obsProduct,season));
                axes[2].set_title('No.observation %s - %s' % (obsProduct,season));
    #             fig.savefig(outPath + "%s_%s_ORC2.2_0.5deg.optParam_%s-%s_%s%s_reduction.png" % (region, 'Mean', period, season, obsProduct, cycleVars) , 
                fig.savefig(outPath + "%s_%s_ORC2.2_%sdeg.optParam_%s-%s_%s%s_reduction.png" % (region, resolution, 'Mean', period, season, obsProduct, variables) , 
                            dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
            
    else:
        fig = plot_obs_bias_zonal(ds_obs, simulations, biasDict, biasCol='bias', period=period, obsProduct=obsProduct,colSim=cycleVars, colObs=variables)
#         fig.savefig(outpath_Plots + "%s_Bias_ORC2.2_0.5deg_AllSims.optParam_%s%s_%s%s.png" % (region, period, patternSeason, obsProduct, cycleVars) ,
        fig.savefig(outpath_Plots + "%s_Bias_ORC2.2_%sdeg_AllSims.optParam_%s%s_%s%s.png" % (region, resolution, period, patternSeason, obsProduct, variables) ,
                    dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    
#     break