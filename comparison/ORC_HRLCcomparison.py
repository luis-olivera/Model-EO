#!/usr/bin/env python
# coding: utf-8

# ##  Compare simulations over Amazon using : PFT from HRLC_30m v/s PFT from HRLC_10m

import netCDF4 as nc
import glob, os
import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import time
import datetime as dt
from matplotlib import rcParams
get_ipython().run_line_magic('run', 'StatsXarray.ipynb')


homePath = "/home/surface6/olivera/HRLC/ORC2.2/"

region = "amaz"
region = "siberia"
# region = "sahel"

timevar = 'time_counter'

outpath_Plots = f'{homePath}Plots/'

pattern_file_opt = f'FG2nd.{region}.10mHF.usda_*'  #"CRUERA4.ORC22v7896.luis.1800s_*"
pattern_file_std = f'FG2nd.{region}.30mHF.usda_*'       #"CRUERA4.ORC22v7896.std.1800s_*"

# file_HF_opt = glob.glob(homePath + pattern_file_opt + "_HF_sechiba_out_2.nc")
file_1M_opt = glob.glob(homePath + pattern_file_opt + "_1M_sechiba_history.nc")

# file_HF_std = glob.glob(homePath + pattern_file_std + "_HF_sechiba_out_2.nc")
file_1M_std = glob.glob(homePath + pattern_file_std + "_1M_sechiba_history.nc")

# file_HF_opt.sort()
# file_HF_std.sort()
file_1M_opt.sort()
file_1M_std.sort()


try:
    os.makedirs(outpath_Plots)
except:
    print ("The output directory already exists %s" % outpath_Plots)

    
dict_var = {
    'temp_sol' : {'name':'Land Surface Temperature', 'unit':'K'},   
    'fluxlat':  {'name':'Latent Heat Flux', 'unit':'W/$m^2$'},
    'fluxsens': {'name':'Sensible Heat Flux', 'unit':'W/$m^2$'},
    'alb_vis': {'name':'Albedo visible', 'unit':'-'},
    'alb_nir': {'name':'Albedo near infrared', 'unit':'-'},
    'netrad':  {'name':'Net radiation', 'unit':'W/$m^2$'},
    'LAImean':{'name':'Mean Leaf Area Index', 'unit':'-'},
}

dictVars = {
    "daily":["fluxlat","fluxsens","temp_sol",'alb_vis','alb_nir','netrad','LAImean'],
    "30min":["temp_sol"],
}

folderDict = {
    "daily":{"opt":file_1M_opt,
             "std":file_1M_std},
#     "30min":{"opt":file_HF_opt,
#              "std":file_HF_std},
}


rcParams["axes.titlesize"] = 18
plt.rcParams['savefig.facecolor']='w'

def plot_var_month(cci_sel_std, data2plot=None, x='lon', y='lat', col='month', col_wrap=4, figsize=(22,8), cmap="viridis", title=None, 
                   robust=True, vmin=None, vmax=None):
    """ Plot Datavariable per month in a FacetGrid """
    if data2plot:
        g = cci_sel_std[data2plot].plot(x=x, y=y, col=col, col_wrap=col_wrap, figsize=figsize, cmap=cmap, robust=robust, vmin=vmin, vmax=vmax)
    else:
        g = cci_sel_std.plot(x=x, y=y, col=col, col_wrap=col_wrap, figsize=figsize, cmap=cmap, robust=robust, vmin=vmin, vmax=vmax)
    # Adjust spacing between subplots
    plt.subplots_adjust(hspace=0.15, wspace=0.05, right=0.83)  
    
    g.cbar.set_label(label = title, size=18) #'Number of mean sub-pixels'
    g.cbar.ax.tick_params(labelsize=18)
    g.cbar.ax.set_position([0.85, 0.1, 0.03, 0.90])
    g.set_ticks(fontsize=14)
    g.set_xlabels(''), g.set_ylabels('')
    return g

def setTitle(g, time2group):
    if time2group == 'month':
        for ax1, month in zip(g.axs.flatten(), range(1,13)):
            ax1.axes.set_title(dt.date(1900, month, 1).strftime('%B'))
    else:
        for ax1, title in zip(g.axs.flatten(), ['JFM','AMJ','JAS','OND']):
            ax1.axes.set_title(title)


timeScale = "daily"
# timeScale = "30min"

time2group = 'quarter'
# time2group = 'month'

relativeFlag = False
meanPlotFlag = True

patternSim = ''


if time2group == 'month': figsize=(24,12)
else: figsize=(24,5)
    
toGroup = f'time_counter.{time2group}'


# for timeScale in ["daily", "30min"]:
for file_opt,file_std in zip(folderDict[timeScale]["opt"],folderDict[timeScale]["std"]):
    print(file_opt)
    with  xr.open_dataset( file_opt ) as ds_opt:
        ds_opt = ds_opt[dictVars[timeScale]]
    with xr.open_dataset( file_std ) as ds_std:
        ds_std = ds_std[dictVars[timeScale]]
    
#     date = file_opt.split('HF_')[-1].split('_HF')[0].split('_1M')[0]
    date = file_opt.split('usda_')[-1].split('_1M')[0]
    
    path_bias = homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'Bias', timeScale, time2group, date)
#     path_bias = homePath+'Comparison/' + '%s_ORC2.2_%s_%s_%s.nc' % ('Bias', timeScale, time2group, date)
    # Estimate bias/rms/corr if it is not already done
    if not os.path.exists(path_bias):
        print("Estimate Bias")
        bias = bias_ds(ds_opt.groupby(toGroup), ds_std.groupby(toGroup), timevar).compute()
        bias.to_netcdf( homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'Bias', timeScale, time2group, date) )
        print("Estimate RMSD")
        rmse = rmse_ds(ds_opt.groupby(toGroup), ds_std.groupby(toGroup), timevar).compute()
        rmse.to_netcdf( homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'RMSD', timeScale, time2group, date) )
        print("Estimate R")
        # corr = pearson_correlation(ds_opt.groupby(toGroup), ds_std.groupby(toGroup), timevar).compute()
        # corr.to_netcdf( homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'Corr', timeScale, time2group, date) )

    # Read bias
    else:
        print("Read Bias/RMSD/Corr")
        bias = xr.open_dataset(homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'Bias', timeScale, time2group, date)) 
        rmse = xr.open_dataset(homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'RMSD', timeScale, time2group, date)) 
        # corr = xr.open_dataset(homePath+'Comparison/' + '%s_%s_ORC2.2_%s_%s_%s.nc' % (region, 'Corr', timeScale, time2group, date))

        
    metricDict = {
        'Bias': bias,
        'RMSD': rmse,
        # 'Corr': corr,
    }
    
    mean_opt = ds_opt.groupby(toGroup).mean()
    mean_std = ds_std.groupby(toGroup).mean()
    
    for data2plot in dictVars[timeScale]: #[-2:]
        print("Plot:",data2plot)
        
        if meanPlotFlag:        
            for meanValues,sim in zip([mean_opt, mean_std],[pattern_file_opt, pattern_file_std]):
                g = plot_var_month(meanValues, data2plot=data2plot, x='lon', y='lat', col=time2group, col_wrap=4, figsize=figsize, 
                               cmap="coolwarm", title='%s (%s)' % (data2plot,dict_var[data2plot]["unit"]) , robust=True)
                setTitle(g, time2group)
                g.fig.savefig(outpath_Plots + '%s_%s_ORC2.2_group%s_%s.png' % (sim.replace('*',data2plot) , timeScale, time2group, date), dpi=200, bbox_inches='tight', pad_inches=0.5)
                plt.close(g.fig)

        for metric in metricDict.keys():

            metricRel = 100*metricDict[metric]/mean_opt

            g = plot_var_month(metricDict[metric], data2plot=data2plot, x='lon', y='lat', col=time2group, col_wrap=4, figsize=figsize, 
                               title='%s (%s)' % (metric,dict_var[data2plot]["unit"]) , robust=True)
            setTitle(g, time2group)               
            g.fig.savefig(outpath_Plots + '%s_%s_%s_%s_ORC2.2_group%s_%s.png' % (region, metric, data2plot, timeScale, time2group, date), dpi=200, bbox_inches='tight', pad_inches=0.5)
            plt.close(g.fig)
                
            if relativeFlag:
                # if metric=='Corr':continue
                if data2plot=="fluxlat" or data2plot=="LAImean": vmin,vmax = -100,100
                
                g = plot_var_month(metricRel, data2plot=data2plot, x='lon', y='lat', col=time2group, col_wrap=4, figsize=figsize, 
                                   cmap="coolwarm",title='Percentage %s (%%)' % metric, robust=True) #, vmin=vmin,vmax=vmax
                setTitle(g, time2group)
                g.fig.savefig(outpath_Plots + '%s_%s_%s_%s_ORC2.2_group%s_%s.png' % (region, metric+'Percent', data2plot, timeScale, time2group, date), dpi=200, bbox_inches='tight', pad_inches=0.5)
                plt.close(g.fig)
                


# # In[30]:


# timeScale = "daily"
# # timeScale = "30min"

# time2group = 'quarter'
# # time2group = 'month'

# if time2group == 'month': figsize=(24,12)
# else: figsize=(24,5)
    
# toGroup = f'time_counter.{time2group}'

# dict_var = {
#     'temp_sol' : {'name':'Land Surface Temperature', 'unit':'Bias/$ORCHIDEE_{10m,mean}$'},   
#     'fluxlat':  {'name':'Latent Heat Flux', 'unit':'W/$m^2$'},
#     'fluxsens': {'name':'Sensible Heat Flux', 'unit':'W/$m^2$'}
# }

# # for timeScale in ["daily", "30min"]:
# for file_opt,file_std in zip(folderDict[timeScale]["opt"],folderDict[timeScale]["std"]):
#     print(file_opt)
#     with  xr.open_dataset( file_opt ) as ds_opt:
#         ds_opt = ds_opt[dictVars[timeScale]]
#     with xr.open_dataset( file_std ) as ds_std:
#         ds_std = ds_std[dictVars[timeScale]]
    
#     print("Estimate Bias")
#     bias = bias_ds(ds_opt.groupby(toGroup), ds_std.groupby(toGroup), timevar).compute()
#     print("Estimate RMSD")
#     rmse = rmse_ds(ds_opt.groupby(toGroup), ds_std.groupby(toGroup), timevar).compute()
# #     print("Estimate R")
# #     corr = pearson_correlation(ds_opt.groupby(toGroup), ds_std.groupby(toGroup), timevar).compute()

#     date = file_opt.split('HF_')[-1].split('_HF')[0].split('_1M')[0]

#     metricDict = {
#         'Bias': bias,
#         'RMSD': rmse,
# #         'Corr': corr,
#     }
    
#     mean_opt = ds_opt.groupby(toGroup).mean()
    
#     for metric in metricDict.keys():
#         for data2plot in dictVars[timeScale]: #[-2:]
#             print("Plot:",data2plot)
            
#             reduction = (ds_std - ds_opt)/ds_std
    
# #             if metric=="Bias": vmin,vmax = -100,100
# #             elif metric=="RMSD": vmin,vmax = -100,100
#             if data2plot=="fluxlat" or data2plot=="LAImean": vmin,vmax = -100,100
#             else: vmin,vmax = -30,30
                
#             g = plot_var_month(metricDict[metric]/mean_opt*100, data2plot=data2plot, x='lon', y='lat', col=time2group, col_wrap=4, figsize=figsize, 
#                                cmap="coolwarm",title='Percentage %s (%%)' % metric , vmin=vmin,vmax=vmax) # (% $ORC_{10m,mean}$)
#             if time2group == 'month':
#                 for ax1, month in zip(g.axs.flatten(), range(1,13)):
#                     ax1.axes.set_title(dt.date(1900, month, 1).strftime('%B'))
#             else:
#                 for ax1, title in zip(g.axs.flatten(), ['JFM','AMJ','JAS','OND']):
#                     ax1.axes.set_title(title)
                    
#             g.fig.savefig(outpath_Plots + '%spercent_%s_%s_ORC2.2_group%s_%s.png' % (metric, data2plot, timeScale, time2group, date), dpi=200, 
#                           bbox_inches='tight', pad_inches=0.5)
# #             plt.close(g.fig)
