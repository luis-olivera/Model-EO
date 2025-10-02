import netCDF4 as nc
import glob, os, time
import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
import matplotlib.colors as mcolors
from matplotlib import rcParams

rcParams["axes.titlesize"] = 22
rcParams['font.size'] = 18

homePath = "/home/surface5/vbastri/BDD/ESACCI-LC/PFTmap-300m-v2.0.8/0.1/"
homePath_old = "/home/surface5/vbastri/BDD/ESACCI-LC/ORCHIDEE_PFT/0.1/"
                
# Flag to compare OLD standard PFT (used before January 2023) 
PFTstd_OLD = False
patternOld = ""

if PFTstd_OLD:
    homePath_old = "/home/surface5/vbastri/BDD/ESACCI-LC/ORCHIDEE_OLD/0.1/"
    patternOld = "_OLD"

path_Output = "/home/surface6/olivera/PFT/"
os.makedirs(path_Output + 'Regions', exist_ok=True)

pattern_file = "PFTmap_*.nc"
file_out = glob.glob(homePath + pattern_file )
file_out.sort()

files_old = glob.glob(homePath_old + pattern_file )
files_old.sort()

# Europe region
max_lat, min_lat = 35, 55
max_lon, min_lon = 20, -10

def plot_diffLC(ds10, ds30, lc='PFT', Classes=None, vmin=-0.15, vmax=0.15, nrows=3, ncols=5, numLevels=None, addYear=None):
    """
    Plot differences in land cover classes. If lc=PFT, diffrences in PFT classes, otherwise in HRLC classes
    lc='PFT'
    lc='PFTagg'
    """
    
    if lc=='PFT': vege2plot=ds30["veget"][:].values
    else: vege2plot = ds30.data_vars

    if numLevels!=None:
        levels = np.linspace(vmin, vmax, num=numLevels)
    else:
        levels = np.array([-0.15, -0.125, -0.1  , -0.075, -0.05 , -0.025, -0.005,  0.005, 0.025, 0.05 ,  0.075,  0.1  ,  0.125,  0.15 ])
#         levels = np.array([-0.25, -0.15 , -0.125, -0.1  , -0.075, -0.05 , -0.025, -0.005,  0.005, 0.025, 0.05 ,  0.075,  0.1  ,  0.125,  0.15, 0.25 ])
    
    # Create a discrete color normalization
    norm = mcolors.BoundaryNorm(levels, ncolors=len(levels))

    gridspec_kw={'hspace': 0.3, 'wspace': 0.2}#, 'right':0.7
    fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=False,sharex=False,figsize=(ncols*7,nrows*6), gridspec_kw= gridspec_kw)

    if lc=='PFTagg':
        for veg,ax in zip(Classes.keys(), axs.flatten()):
            difference = ( ds30["maxvegetfrac"].sel(veget=Classes[veg]).isel(time_counter=[0]).sum(dim="veget",skipna=False) - 
                          ds10["maxvegetfrac"].sel(veget=Classes[veg]).isel(time_counter=[0]).sum(dim="veget",skipna=False) )
            im = difference.plot(ax=ax, cmap="RdBu_r", vmin=vmin, vmax=vmax, norm=norm, extend='both', add_colorbar=False)
            if addYear!=None: ax.set_title('%s - %s' % (veg,addYear), size=24)
            else: ax.set_title(veg, size=24) 
        if len(Classes) < nrows*ncols: axs[-1,-1].remove()
    else:
        for veg,ax in zip(vege2plot, axs.flatten()):
            if lc=='PFT':
                difference = ds30["maxvegetfrac"].sel(veget=veg,time_counter=0) - ds10["maxvegetfrac"].sel(veget=veg,time_counter=0)
                title =f'PFT{veg}'
            else:
                difference = ds30[veg] - ds10[veg]
                title = veg
                    
            im = difference.plot(ax=ax, cmap="RdBu_r", vmin=vmin, vmax=vmax, norm=norm, extend='both', add_colorbar=False)
            ax.set_title(title, size=24)
    plt.setp(axs, xlabel='', ylabel='')
    
    #     difference.plot(ax=ax, cmap="coolwarm", vmin=vmin, vmax=vmax, norm=norm, extend='both')# ,levels=np.arange(vmin,vmax+0.05,0.025).tolist()) # 
    fig.subplots_adjust(top=0.9, bottom=0.1, left=0.1, right=0.85, hspace=0.3, wspace=0.2)
    # Add a single vertical colorbar on the right
    cax = fig.add_axes([0.86, 0.10, 0.01, 0.8])  # [left, bottom, width, height] for colorbar
    cbar = fig.colorbar(im, cax=cax, orientation="vertical", ticks=levels)
    cbar.ax.set_yticklabels([f"{lvl:.2f}" for lvl in levels])  # Customize tick labels
    cbar.set_label('Fraction Differences (-)', size=22)
    cbar.ax.tick_params(labelsize=18)

    return fig


def plot_faceGrit(bias, var2plot="Bias", cbar_kwargs=None, levels=None, cmap="RdBu_r"):
    print("Plotting", var2plot)
    g = bias["maxvegetfrac"].load().plot(x="lon", y="lat", col="veget",figsize=(5*5,3*3), col_wrap=5, cmap=cmap, 
                                         levels=levels, extend="both", robust=True, cbar_kwargs=cbar_kwargs)
    for veg, ax in zip(bias['veget'].values,g.axs.flat):
        ax.set_title(f'PFT{veg}', size=24)
    pathPlot = path_Output + '%s_1992-2020_PFTfraction_FacetGrid%s.png' % (var2plot,patternOld)
    print('Plot saved in:', pathPlot)
    g.fig.savefig(pathPlot, dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)


boxesHRLC = {
    'sahel': {"min_lat": 18, "max_lat": 0, "min_lon": 10, "max_lon": 43.5},
    'siberia':{"min_lat": 75.75, "max_lat": 51.25, "min_lon":  64.5, "max_lon": 93.5},
    'amazonia':{"min_lat": 0, "max_lat": -24, "min_lon": -62, "max_lon": -43},
    'USA':{"min_lat": 50, "max_lat": 20, "min_lon": -125, "max_lon": -95},
    'Europe':{"min_lat": 55, "max_lat": 35, "min_lon": -10, "max_lon": 20},
    'India':{"min_lat": 35, "max_lat": 5, "min_lon": 65, "max_lon": 90},
}

Classes = {
    "Soil" : [1],
    "TrDe" : [3,6,8,9],
    "TrEv" : [2,4,5,7],
    "Grass" : [10,11,14,15],
    "Crops" : [12,13],
    }


### Estimate Bias: mean(PFTv2 - PFFTv1) and Sigma: std(PFTv2 - PFFTv1)
print('opening PFT maps')
ds_all = xr.open_mfdataset( homePath + "PFTmap_*.nc" , concat_dim="time_counter", combine="nested", parallel=True)
ds_old_all = xr.open_mfdataset( homePath_old + "PFTmap_*.nc" , decode_times=False , concat_dim="time_counter", combine="nested", parallel=True)
if PFTstd_OLD:
    ds_old_all['time_counter'] = [np.datetime64(f'{int(yr)}-01-01', 'ns') for yr in  ds_old_all["time_counter"]]
else:
    years = [int(file.split('PFTmap_')[-1].split('.')[0]) for file in glob.glob(homePath_old + "PFTmap_*.nc" )]
    ds_old_all['time_counter'] = [np.datetime64(f'{int(yr)}-01-01', 'ns') for yr in  years]
    
print('Estimating Biasand Sigma')
# bias = (ds_all - ds_old_all).mean(dim="time_counter",skipna=False)
sigma = (ds_all - ds_old_all).std(dim="time_counter",skipna=False)

max_lat, min_lat = -65, 85
# cbar_kwargs={"label": "PFT difference: PFTv2 - PFTv1", "shrink": 0.8, "pad": 0.02}
# plot_faceGrit(bias.sel(lat=slice(min_lat, max_lat)), var2plot="Bias", cbar_kwargs=cbar_kwargs, levels=np.linspace(-0.95, 0.95, 20))

cbar_kwargs={"label": "Sigma: std(PFTv2 - PFTv1)", "shrink": 0.8, "pad": 0.02}
plot_faceGrit(sigma.sel(lat=slice(min_lat, max_lat)), var2plot="Sigma", cbar_kwargs=cbar_kwargs, levels=20, cmap="viridis")