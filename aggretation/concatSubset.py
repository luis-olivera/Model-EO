import os, glob, argparse
import xarray as xr
import numpy as np
import time

start_time = time.time()

parser = argparse.ArgumentParser()
parser.add_argument("file", action="store", type=str, help="TIF file name ")
args = parser.parse_args()
file = args.file

print("Output file for pattern:",file)

# homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-10m/UNCERT-CL02-A02_subsets/' # tiles_5x5/
# patternFile = "ESACCI-HRLC-L4-UNCERT-CL02-A02MOSAIC-0.1deg-P1Y-2019_*.nc"

homePath = os.path.dirname(file)
patternFile = os.path.basename(file).replace('.nc','_*.nc')

print('pattern:',os.path.join(homePath,patternFile))
files = sorted(glob.glob(os.path.join(homePath,patternFile)))

#print("Files to concatenate:",files)

lons = np.unique([float(f.split('_')[-2]) for f in files])
print(lons)

#Concatenate across latitud. Take all files per 1 longitude
dsList = []
for lon in sorted(lons, reverse=True):
    print("concatenate for longitude:",lon)
    patternFile_lon = f'{patternFile.replace("*.nc","")}{"%.2f" % lon}'
    files_lon = sorted(glob.glob(f'{homePath}/{patternFile_lon}*'))
    lats = sorted(np.unique([float(f.split('_')[-1].split('.nc')[0]) for f in files_lon]), reverse=True)
    
    print(lats)
    
    files_lon_sort = []
    for lat in lats:
        print("concatenate for latitud:",lat)
        files_lon_sort.append(f'{homePath}/{patternFile_lon}_{"%.2f" % lat}.nc')
    
    ds_lon = xr.open_mfdataset(files_lon_sort, concat_dim="lat", combine="nested", parallel=True)
    dsList.append(ds_lon)
    ds_lon.close()

# Concatenate across longitude
ds = xr.concat(dsList, dim="lon")

ds = ds.sortby(["lat", "lon"])

def unique_latlon(lon_values):
    # Find the indices of the duplicated lat or lon values
    lon_values = lon_values.values[::-1]  # Reverse the array
    _, unique_indices = np.unique(lon_values, return_index=True)
    unique_indices = len(lon_values) - 1 - unique_indices  # Reverse the indices
    return unique_indices
           
unique_indices_lon = unique_latlon(ds['lon'])
unique_indices_lat = unique_latlon(ds['lat'])

if (len(ds['lat']) != len(unique_indices_lat)) or (len(ds['lon']) != len(unique_indices_lon)):
        
    print('Correct the duplicated lat or lon: keep the last recurrence' )
    print('Total lon in file VS unique lon values: %s - %s' % (len(ds['lon']), len(unique_indices_lon)) )
    print('Total lon in file VS unique lon values: %s - %s' % (len(ds['lon']), len(unique_indices_lon)) ) 

    # Keep only unique lat/lon values: for this case, I keep the last (2nd) lat/lon recurrence
    ds = ds.isel(lon=unique_indices_lon)
    ds = ds.isel(lat=unique_indices_lat)

# ds.to_netcdf(f'{homePath}{patternFile.replace("_*","")}')
ds.to_netcdf(file)

# Plot aggregated map

import matplotlib.pyplot as plt

# cbar_kwargs={"label": "PFT difference: PFTv2 - PFTv1", "pad": 0.02}#, "shrink": 0.8,
PFT_stacked = ds.to_array(dim='PFTs')
vmin,vmax = 0,1
ncols,nrows = 6, 3
grid = PFT_stacked.plot(x="lon", y="lat",
                         col="PFTs",
                         col_wrap=ncols,
                         figsize=(ncols*7,nrows*6),
                         cmap="viridis",
                         levels=np.linspace(vmin,vmax, round((vmax-vmin)/0.1+1)),
                         extend="both",
        #                  cbar_kwargs=cbar_kwargs
                       )
plt.setp(grid.axs, xlabel='', ylabel='');

# grid.fig.savefig(f'{homePath}{patternFile.replace("_*.nc",".png")}', dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
grid.fig.savefig(f'{file.replace(".nc",".png")}', dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)

print("--- Total processing time for concatenation: %.2f minutes ---" % ((time.time() - start_time) / 60))