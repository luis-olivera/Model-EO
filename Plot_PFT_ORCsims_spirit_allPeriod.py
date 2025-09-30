## Edited from Plot_PFT_ORCsims_spirit_season.py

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
import argparse
#from Plot_PFT_LAI_functions import *

rcParams["axes.titlesize"] = 18
rcParams['font.size'] = 16
size=15


################ Inputs and Flags #################
#homePath = "/home/surface6/olivera/PFT/ORC2.2/"

parser = argparse.ArgumentParser(description = "")
parser.add_argument("region", action="store", type=str, help="REGION")
parser.add_argument("--years", type=int, nargs=2, help="Range of years to process (start and end).")
args = parser.parse_args()
# years = [args.year]
year_ini, year_end = args.years
region = args.region

# region = "amaz" # region = "siberia" # region = "sahel"


# To compare only the effect of albedo parameters
exp_std = "FG2nd.PFTstd.%(region)s.optParam"
exp_new = "FG2nd.PFTstd.%(region)s"

# To compare only the effect of PFT: same albedo parameters
exp_std = "FG2nd.PFTstd.%(region)s.optParam"
exp_new = "FG2nd.PFTnew.%(region)s"

# WARNING: exp_std has standard Albedo params, but the OPTIMIZED background albedo
exp_std = "FG2nd.PFTstd.%(region)s"
exp_new = "FG2nd.PFTnew.%(region)s"


# exp_step3 = "FG2PFTstep3"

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


timevar = 'time_counter'

####
bySeason = True
flagPlot = True
savePlot = True
####

# To estimate only for Summer period (JJA) : .sel(time_counter=slice('2019-06-01','2019-08-31'))
savePlot = True
summerFlag = False
winterFlag = False
relativeFlag = True
singlePlot = True
togetherPlot = True
springFlag = False
fallFlag = False

patternSeason = ""
if summerFlag: patternSeason = "_JJA"
elif winterFlag: patternSeason = "_JFM"

# year_ini, year_end = 2019, 2019

if year_ini==2010 and year_end==2019:
    pattern_file_std = pattern_file_std.replace('*','201*') # to search years 2010-2019
    pattern_file_new = pattern_file_new.replace('*','201*')

# Observation path ###################################################
resolution = 0.1
# homePath_obs = f'/data/lolivera/CCI_LAI/v1.0/{resolution}/'
# # homePath_obs = f'/home/surface6/olivera/DATA/CCI_LAI/v1.0/{resolution}/Merged/'
###################################################

try:
    os.makedirs(outpath_Plots)
except:
    print ("The output directory already exists %s" % outpath_Plots)


# file_opt = glob.glob(homePath + f'FG2nd.{region}.10mHF.usda/SRF/Output/MO/' + pattern_file_opt)
# file_std = glob.glob(homePath + f'FG2nd.{region}.30mHF.usda/SRF/Output/MO/' + pattern_file_std)
# file_opt.sort()
# file_std.sort()

varsDict = {#'energy' : ['alb_vis','alb_nir','temp_sol','netrad','fluxsens','fluxlat'], #,'swdown','lwdown'
#            'energyTotalAlb' : ['albedo','temp_sol','netrad','fluxsens','fluxlat'],
#            'carbon' : ['lai','gpp'],
#            'water' : ['mrsos','mrso','evapnu'],#'evap','LAImean', #,'humrel'
#            'waterVeget' : ['transpir','inter'],
            'snowAlb': ['albedo','DelSWE_daily','snow','frac_snow'],
           }

### Plot variables per experiment (PFTnew, PFTstd)
### Plot Bias per variable: PFTnew - PFTstd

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
        
#        if addByVeget:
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
#    ds_new = ds_new.rename({'time_counter': 'time'})
#     ds_new['time'] = ds_new['time'].astype('datetime64[ns]')

    if 'albedo' in variables:
        aux = variables.copy()
        aux.remove('albedo')
        ds_new =  ds_new[aux + ['alb_vis','alb_nir']]
        ds_new['albedo'] = (ds_new['alb_vis'] + ds_new['alb_nir'])*0.5
        ds_new = ds_new.drop_vars(['alb_vis','alb_nir'])
    else:
        ds_new =  ds_new[variables]
    
    print(ds_new[variables].dims)  # should be 2D coordinates
    if 'veget' in ds_new[variables].dims:
        if ('lai' not in variables) and ('gpp' not in variables):
            ds_new[variables] = ds_new[variables].sum(dim='veget')
        if 'gpp' in variables:
            ds_new['gpp'] = ds_new['gpp'].sum(dim='veget')
            ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
        if 'lai' in variables: ds_new['lai'] = ds_new['lai'].mean(dim='veget')

#    if addByVeget:
        #ds_new[variables] = ds_new[variables].sum(dim='veget')
        #if 'gpp' in variables: ds_new['gpp'] = ds_new['gpp']*24*3600 # gC/m2/s => gC/m2/d
    
    print(ds_new[variables].dims)  # should be 2D coordinates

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
        path_plot = outpath_Plots + "%s_%s-%s_%s.png" % (patternSim, year,patternSeason,cycleVars)
        print('Save:', path_plot)
        fig.savefig(path_plot, dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    plt.close()


def compute_metrics(ds_new, ds_std, timevar, path_bias, year):
    # Estimate bias if it is not already done
    if not os.path.exists(path_bias.replace('Bias','RMSD')): # or os.path.exists(path_bias.replace('Bias','RMSD')): #MODIFY !!
        print("Estimate Bias:", year)
        bias = bias_ds(ds_new.chunk(dict(time_counter=-1)), ds_std.chunk(dict(time_counter=-1)), timevar).compute()
        bias.to_netcdf( path_bias )

        print("Estimate RMSD")
        rmse = rmse_ds(ds_new.chunk(dict(time_counter=-1)), ds_std.chunk(dict(time_counter=-1)), timevar).compute()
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


# To do it for entire period ####################################################################

# path_bias = outPath + "%s_%s_ORC2.2_0.1deg_PFTnew_std_%s%s_%s.nc" % (region,'Bias',year,patternSeason,cycleVars)
        
file_opt = f'{ genPath % dict(experiment=exp_new % dict(region=region)) }{ pattern_file_new }'
file_std = f'{ genPath % dict(experiment=exp_std % dict(region=region)) }{ pattern_file_std }'
print("Open file_opt:",file_opt)
print("Open file_std:",file_std)
    
#files_sample = glob.glob(file_opt)
#ds_sample = xr.open_dataset(files_sample[0])  # check first file
#print('Dims',ds_sample.dims)
#print('Coords',ds_sample.coords)

#ds_new_all = xr.open_mfdataset(file_opt, concat_dim=timevar, combine="nested", parallel=True)
#ds_std_all = xr.open_mfdataset(file_std, concat_dim=timevar, combine="nested", parallel=True)

ds_new_all = xr.open_mfdataset(
    file_opt,
    concat_dim="time_counter",
    combine="nested",
    parallel=True,
    drop_variables=["time_centered"],  # Explicitly drop if not needed
)

ds_std_all = xr.open_mfdataset(
    file_std,
    concat_dim="time_counter",
    combine="nested",
    parallel=True,
    drop_variables=["time_centered"],  # Explicitly drop if not needed
)

###################################################################################################################

for cycleVars,variables in varsDict.items():
    
#     if cycleVars!="energy":continue
    print(f'Ploting for {cycleVars} variables:', variables)

#    if cycleVars in ['waterVeget','carbon']: addByVeget=True
#    else: addByVeget=False
    

    ds_new = extractVariables(ds_new_all, variables)
    ds_std = extractVariables(ds_std_all, variables)

    print("Equal?", np.array_equal(ds_new.time_counter, ds_std.time_counter))

#    ds_new = ds_new.chunk({"time_counter": -1})  # Merge all chunks along time_counter
#    ds_std = ds_std.chunk({"time_counter": -1})

    period =  f'{year_ini}-{year_end}'

#     ds_new = getVariables(file_opt, variables, year, addByVeget=addByVeget, summerFlag=summerFlag, winterFlag=winterFlag, springFlag=springFlag, fallFlag=fallFlag)
#     ds_std = getVariables(file_std, variables, year, addByVeget=addByVeget, summerFlag=summerFlag, winterFlag=winterFlag, springFlag=springFlag, fallFlag=fallFlag)

    # BY SEASON #####################################################################

    if bySeason: 
        print("Prepare groups by season")
        groups_new = ds_new.groupby(ds_new[timevar].dt.season)
        groups_std = ds_std.groupby(ds_std[timevar].dt.season)

#             simulations[sim] = {}
#             biasDict[sim] = {}
        for (season, g_new), (_, g_std) in zip(groups_new, groups_std):

#                 #Update simulations Dict
#                 simulations[sim][season] = g_std

            print("Compute errors for period: %s - season: %s" % (period, season) )
            
            path_bias = outPath + "%s_Bias_ORC2.2_0.1deg_%s_%s-%s_%s.nc" % (region, exp_compared, period,season,cycleVars)

            metricDict = compute_metrics(g_new, g_std, timevar, path_bias, period)
#                 biasDict[sim][season] = ds

#                 break # seasons
            if savePlot:
                if togetherPlot:
                    print("Plotting all together:", variables)
                    #plotBias(g_new, variables, period, outpath_Plots, patternSim=exp_new % dict(region=region), 
                    #         patternSeason=season, cycleVars=cycleVars, savePlot=True, cmap="Spectral_r",timevar=timevar)
                    plotBias(g_std, variables, period, outpath_Plots, patternSim=exp_std % dict(region=region),
                             patternSeason=season, cycleVars=cycleVars, savePlot=True, cmap="Spectral_r",timevar=timevar)

                for metric in metricDict.keys():
    #                 if metric=='Bias':continue

                    if metric=="Bias": vmin=-15 ; cmap="RdBu_r"#"RdYlBu_r"#"Reds"#"" vmin=-15 ;
                    elif metric=="RMSD": vmin=0 ; cmap="viridis"#"Reds"#"RdYlBu_r"#"YlOrRd" vmin=0 ;

                    # Plot Bias
                    plotBias(metricDict[metric],variables, period, outpath_Plots, patternSim=f"{region}_{metric}_ORC2.2_0.1deg_{exp_compared}", 
                             patternSeason=season, cycleVars=cycleVars, savePlot=savePlot, cmap=cmap)

                    # Plot relative Bias
                    if relativeFlag:
                        print("Compute Relative Bias:", period)
                        biasRel = 100*metricDict[metric]/g_std.mean(dim=timevar)

                        plotBias(biasRel,variables, period, outpath_Plots, patternSim=f"{region}_{metric}Percent_ORC2.2_0.1deg_{exp_compared}", 
                                 patternSeason=season, cycleVars=cycleVars, savePlot=True, cmap=cmap, vmin=vmin, vmax=15, num_levels=16)

    else:    

        # BY YEAR #############################################################

        metricDict = compute_metrics(ds_new, ds_std, timevar, path_bias, period)

#         if cycleVars in ['waterVeget','carbon']:
        if savePlot:          
            if singlePlot:
                for var in variables:
                    print("Plotting", var)
                    plotSingleVar(ds=ds_new, var2plot=var, timevar=timevar, year=period, outpath_Plots=outpath_Plots, 
                                  patternSim=exp_new % dict(region=region), patternSeason=patternSeason, savePlot=savePlot, cmap="Spectral_r")
                    plotSingleVar(ds=ds_std, var2plot=var, timevar=timevar, year=period, outpath_Plots=outpath_Plots, 
                                  patternSim=exp_std % dict(region=region), patternSeason=patternSeason, savePlot=savePlot, cmap="Spectral_r")

            if togetherPlot:
                print("Plotting all together:", variables)
                plotBias(ds_new,variables, period, outpath_Plots, patternSim=exp_new % dict(region=region), patternSeason=patternSeason,
                         cycleVars=cycleVars, savePlot=True, cmap="Spectral_r",timevar=timevar)


            for metric in metricDict.keys():
#                 if metric=='Bias':continue

                if metric=="Bias":vmin=-15 ; cmap="RdBu_r"#"RdYlBu_r"#"Reds"#""
                elif metric=="RMSD":vmin=0 ; cmap="viridis"#"Reds"#"RdYlBu_r"#"YlOrRd"

                # Plot Bias
                plotBias(metricDict[metric],variables, period, outpath_Plots, patternSim=f"{region}_{metric}_ORC2.2_0.1deg_{exp_compared}", 
                         patternSeason=patternSeason, cycleVars=cycleVars, savePlot=savePlot, cmap=cmap)

                # Plot relative Bias
                if relativeFlag:
                    print("Compute Relative Bias:", period)
                    biasRel = 100*metricDict[metric]/ds_std.mean(dim=timevar)

                    plotBias(biasRel,variables, period, outpath_Plots, patternSim=f"{region}_{metric}Percent_ORC2.2_0.1deg_{exp_compared}", 
                             patternSeason=patternSeason, cycleVars=cycleVars, savePlot=True, cmap=cmap, num_levels=16)
