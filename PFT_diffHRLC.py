#!/usr/bin/env python
# coding: utf-8

# In[5]:


import xarray as xr
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors


year = 2019
step = 0.1
resolution_name = '30m'

### Define Test Zone ####################
test_ini = 120
test_box = 20
### Define Test Zone ####################

## Specify the input and output files
## ==================================================================

region = 'Sahel'
id_region = 'A01'

# region = 'Amazonia'
# id_region = 'A02'

# region = 'Siberia'
# id_region = 'A03'

## ==================================================================

homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-{resolution_name}'

PATH_opt = f'{homePath}/../Plots/'
try:
    os.mkdir(PATH_opt)
except:
    print("The output directory already exists %s" % PATH_opt)
    

# ### Plot difference fraction per PFT at 0.1° between maps aggregated from 10m and 30m

ds10 = xr.open_dataset(f"PFT_{region}_{step}deg_{year}_from10m.nc", decode_times=False )
ds30 = xr.open_dataset(f"PFT_{region}_{step}deg_{year}_from30m.nc", decode_times=False )

vege2plot = ds30["veget"][:].values 

vmin, vmax = -0.6, 0.6
nrows, ncols = 3,5 # for fractions of 15 PFT

# Define 10 levels
num=13
levels = np.linspace(vmin, vmax, num=num)

# Create a discrete color normalization
norm = mcolors.BoundaryNorm(levels, ncolors=num)

gridspec_kw={'hspace': 0.3, 'wspace': 0.2}#, 'right':0.7
fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=False,sharex=False,figsize=(ncols*7,nrows*6), gridspec_kw= gridspec_kw)

for veg,ax in zip(vege2plot, axs.flatten()):
    difference = ds30["maxvegetfrac"].sel(veget=veg,time_counter=0) - ds10["maxvegetfrac"].sel(veget=veg,time_counter=0)
    difference.plot(ax=ax, cmap="coolwarm", vmin=vmin, vmax=vmax, norm=norm, extend='both')# ,levels=np.arange(vmin,vmax+0.05,0.025).tolist()) # 
    ax.set_title(f'PFT{veg}',size=24)
#     break
fig.savefig(f'{PATH_opt}PFT_difference_{region}_{step}deg_{year}_30m-10m.png', dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)



Classes = {
    "Soil" : [1],
    "TrDe" : [3,6,8,9],
    "TrEv" : [2,4,5,7],
    "Grass" : [10,11,14,15],
    "Crops" : [12,13],
    }

vege2plot = ds30["veget"][:].values 

vmin, vmax = -0.6, 0.6

# nrows, ncols = 3,2 # for fractions of 15 PFT
nrows, ncols = 2,3

gridspec_kw={'hspace': 0.3, 'wspace': 0.2, 'right':0.7}
fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=False,sharex=False,figsize=(ncols*10,nrows*6), gridspec_kw= gridspec_kw)
# fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=False,sharex=False,figsize=(ncols*15,nrows*5), gridspec_kw= gridspec_kw)

for veg,ax in zip(Classes.keys(), axs.flatten()):
    difference = ( ds30["maxvegetfrac"].sel(veget=Classes[veg],time_counter=0).sum(dim="veget",skipna=False) - 
                  ds10["maxvegetfrac"].sel(veget=Classes[veg],time_counter=0).sum(dim="veget",skipna=False) )

    difference.plot(ax=ax, cmap="coolwarm", vmin=vmin, vmax=vmax)#,levels=np.arange(vmin,vmax+0.025,0.05).tolist()
    ax.set_title('%s difference - %s' % (veg,year))

axs[-1,-1].remove()

fig.savefig(f'{PATH_opt}PFTagg_difference_{region}_{step}deg_{year}_30m-10m.png', dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
