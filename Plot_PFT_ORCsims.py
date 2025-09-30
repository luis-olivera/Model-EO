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

rcParams["axes.titlesize"] = 18
rcParams['font.size'] = 16
size=15


homePath = "/home/surface6/olivera/HRLC/ORC2.2/"

region = "amaz"
# region = "siberia"
# region = "sahel"

print(region)

exp_std = f"FG2nd.{region}.30mHF.usda"
exp_new = f"FG2nd.{region}.10mHF.usda"

outPath = homePath + "Comparison/"
outpath_Plots = outPath + "Plots/"

pattern_file_opt = f'{exp_new}_*0101_*1231_1M_sechiba_history.nc'
pattern_file_std = f'{exp_std}_*0101_*1231_1M_sechiba_history.nc'

# variables = ['temp_sol','netrad','fluxsens','fluxlat','LAImean','alb_vis','alb_nir']

try:
    os.makedirs(outpath_Plots)
except:
    print ("The output directory already exists %s" % outpath_Plots)


timevar = 'time_counter'

# To estimate only for Summer period (JJA) : .sel(time_counter=slice('2019-06-01','2019-08-31'))
savePlot = True
summerFlag = False
winterFlag = False
relativeFag = True
singlePlot = False
plotMetrics = False

patternSeason = ""
if summerFlag: patternSeason = "_JJA"
elif winterFlag: patternSeason = "_JFM"
    
year_ini, year_end = 2019, 2019



file_opt = glob.glob(homePath + pattern_file_opt)
file_std = glob.glob(homePath + pattern_file_std)
file_opt.sort()
file_std.sort()

varsDict = {'energy' : ['alb_vis','alb_nir','temp_sol','netrad','fluxsens','fluxlat'], #,'swdown','lwdown'
            'water' : ['mrsos','mrso','evapnu'],#'evap','LAImean', #,'humrel'
            'waterVeget' : ['transpir','inter'],
            'carbon' : ['lai','gpp'],#,'npp'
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
    
def getVariables(file_opt, variables, year, addByVeget=False, summerFlag=False, winterFlag=False):
    with xr.open_dataset(file_opt) as ds_new:
        ds_new =  ds_new[variables]
    #             ds_new =  ds_new[variables].sel(lat=slice(min_lat, max_lat), lon=slice(min_lon, max_lon))
        # Select only summer period
        if summerFlag: ds_new = ds_new.sel(time_counter=slice('%s-06-01' % year, '%s-08-31' % year))
        # Select only winter period
        elif winterFlag: ds_new = ds_new.sel(time_counter=slice('%s-01-01' % year, '%s-03-31' % year))
        
        if addByVeget:
            ds_new[variables] = ds_new[variables].sum(dim='veget')
        
#         ds_new['albedo'] = (ds_new['alb_vis'] + ds_new['alb_nir'])*0.5
#         ds_new = ds_new.drop_vars(['alb_vis','alb_nir'])
        
    return ds_new


def plotSingleVar(ds, var2plot, timevar, year, outpath_Plots, patternSim='', patternSeason='', savePlot=True):
    fig, ax= plt.subplots(figsize=(8,6))
    ds[var2plot].mean(dim=timevar).plot(ax=ax, cmap="viridis", robust=True)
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

    
def plotBias(bias, metric, variables, year, outpath_Plots, patternSim='', patternSeason='', cycleVars='', savePlot=True, cmap="RdBu_r", vmin=None, vmax=None, num_levels=None, timevar=None ):
    
    if num_levels != None:
        levels = np.linspace(vmin, vmax, num=num_levels).astype(int)
        norm = mcolors.BoundaryNorm(levels, ncolors=len(levels))
    if timevar != None: bias = bias.mean(dim=timevar)
        
    if len(variables)<3: ncols=2
    else: ncols=3
    nrows = int(np.ceil(len(variables)/ncols)) # for fractions of 15 PFT
    gridspec_kw={'hspace': 0.2, 'wspace': 0.1}#, 'right':0.7
    fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=False,sharex=False,figsize=(ncols*8,nrows*6), gridspec_kw= gridspec_kw)
    for var,ax in zip(variables, axs.flatten()):
        if num_levels==None:
            im = bias[var].plot(ax=ax, cmap=cmap, robust=True, vmin=vmin, vmax=vmax, add_colorbar=False)
            cbar = plt.colorbar(im, ax=ax)
            cbar.set_label('')
        else: im = bias[var].plot(ax=ax, cmap=cmap, robust=True, vmin=vmin, vmax=vmax, norm=norm, extend='both', add_colorbar=False)
        ax.set_title('%s - %s' % (var,year))
        ax.set_xlabel(""), ax.set_ylabel("")
        ax.grid(True, linestyle='--', linewidth=1., color='gray', alpha=0.7)

    if num_levels != None: adjustColorbar(fig, im, orientation="vertical", vmin=vmin, vmax=vmax, num=16)
    if savePlot:
        fig.savefig(outpath_Plots + "%s_ORC2.2_0.1deg_PFT10m_30m_%s%s_%s.png" % (patternSim, year,patternSeason,cycleVars),
                    dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    plt.close()


for cycleVars,variables in varsDict.items():
    
#     if cycleVars=="energy":continue
    print(f'Ploting for {cycleVars} variables:', variables)

    if cycleVars in ['waterVeget','carbon']: addByVeget=True
    else: addByVeget=False
        
    for year in range(year_ini, year_end+1):

    #     if year==2010: continue

        path_bias = outPath + "%s_%s_ORC2.2_0.1deg_PFT10m_30m_%s%s_%s.nc" % (region,'Bias',year,patternSeason,cycleVars)
        
        file_opt = homePath + (str(year)).join(pattern_file_opt.split('*'))
        file_std = homePath + (str(year)).join(pattern_file_std.split('*'))

        ds_new = getVariables(file_opt, variables, year, addByVeget=addByVeget, summerFlag=summerFlag, winterFlag=summerFlag)

        ds_std = getVariables(file_std, variables, year, addByVeget=addByVeget, summerFlag=summerFlag, winterFlag=summerFlag)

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
        
#         if cycleVars in ['waterVeget','carbon']:
        if savePlot:
            if singlePlot:
                for var in variables:
                    print("Plotting", var)
                    plotSingleVar(ds=ds_new, var2plot=var, timevar=timevar, year=year, outpath_Plots=outpath_Plots, 
                                  patternSim=exp_new, patternSeason=patternSeason, savePlot=savePlot)
                    plotSingleVar(ds=ds_std, var2plot=var, timevar=timevar, year=year, outpath_Plots=outpath_Plots, 
                                  patternSim=exp_std, patternSeason=patternSeason, savePlot=savePlot)
            else:
                plotBias(ds_new, None, variables, year, outpath_Plots, patternSim=exp_new, patternSeason=patternSeason, cycleVars=cycleVars, 
                     savePlot=savePlot, cmap='viridis',timevar=timevar)
            
            if plotMetrics:
                for metric in metricDict.keys():
    #                 if metric=='Bias':continue

                    if metric=="Bias":
                        vmin=-15 
                        cmap="RdYlBu_r"
                    elif metric=="RMSD":
                        vmin=0
                        cmap="viridis"#"Reds"#"RdYlBu_r"#"YlOrRd"

                    # Plot Bias
                    plotBias(metricDict[metric], metric, variables, year, outpath_Plots, patternSim=f"{region}_{metric}", patternSeason=patternSeason, cycleVars=cycleVars, savePlot=savePlot, cmap=cmap)

                    # Plot relative Bias
                    if relativeFag:
                        print("Compute Relative Bias:", year)
                        biasRel = 100*metricDict[metric]/ds_new.mean(dim="time_counter")
                        plotBias(biasRel, metric, variables, year, outpath_Plots, patternSim=f"{region}_{metric}Percent", patternSeason=patternSeason, cycleVars=cycleVars, 
                                 savePlot=True, cmap=cmap, vmin=vmin, vmax=15, num_levels=16)