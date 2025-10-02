import xarray as xr
import numpy as np
import matplotlib.pyplot as plt

import time
import os.path

start_time = time.time()

# num_workers = 6

year = '2019'
# Output resolution (ex:'10m' even if the file is in degrees)
resolution_name = '10m'

# Output resolution (in degrees)
# tstep = 0.125
tstep = 0.1

# Specify the input and output files
region = 'Sahel'
id_region = 'A01'

# region = 'Amazonia'
# id_region = 'A02'

region = 'Siberia'
id_region = 'A03'

homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-{resolution_name}'
# patternFile = f'ESACCI-HRLC-L4-MAP-CL01-{id_region}MOSAIC-{resolution_name}-P1Y-{year}-fv01.2'
patternFile = f'ESACCI-HRLC-L4-MAP-CL01-{id_region}MOSAIC-{resolution_name}-P1Y-{year}-fv01.2_to30m'
patternDBF = 'Te_Classes_CCI_HRLC.vat.dbf'

input_dbf = f'{homePath}/../{patternDBF}'
input_tif = f'{homePath}/{region}/{patternFile}.tif'
output_nc = f'{homePath}/{region}/{patternFile}.nc'

PATH_opt = f'{homePath}/../Plots/'
try:
    os.mkdir(PATH_opt)
except:
    print("The output directory already exists %s" % PATH_opt)
    
colors = {
    0: (0, 0, 0),
    10: (0, 100/255, 0),
    20: (0, 60/255, 0),
    30: (0, 160/255, 0),
    40: (40/255, 80/255, 0),
    50: (150/255, 100/255, 0),
    60: (170/255, 115/255, 0),
    70: (255/255, 180/255, 50/255),
    80: (255/255, 255/255, 100/255),
    90: (27/255, 203/255, 174/255),
    100: (0, 220/255, 130/255),
    110: (255/255, 220/255, 210/255),
    120: (255/255, 245/255, 215/255),
    130: (195/255, 20/255, 0),
    140: (0, 70/255, 200/255),
    141: (91/255, 149/255, 255/255),
    142: (0, 70/255, 200/255),
    150: (255/255, 255/255, 255/255)
}

ncout = xr.open_dataset(output_nc, decode_times=False, chunks={'lat': 1000, 'lon': 1000} )
#ncout = ncout.sortby("lat", ascending=True)

# latn,latx = 55,58
# lonn,lonx = 80,83

# latn,latx = -3.5,-0.5
# lonn,lonx = -48,-45

#latn,latx = 63,67
#lonn,lonx = 66,80
# latn,latx = 62,69
# lonn,lonx = 84,89

# latn,latx = 62,62.5
# lonn,lonx = 84,84.5

# # Extract the land cover class data
# filename = '%s%s_latlon_%s-%s_%s-%s' % (PATH_opt,patternFile,latn,latx,lonn,lonx)

# lccs_class = ncout['lccs_class'].sel(lat=slice(latn,latx),lon=slice(lonn,lonx))
# lat = lccs_class['lat'].values
# lon = lccs_class['lon'].values

# print("--- Processing ...: %.2f minutes ---" % ((time.time()  - start_time) / 60))

# ncout['lccs_class'].sel(lat=slice(latn,latx),lon=slice(lonn,lonx)).load().to_netcdf(filename+'.nc')
# print("--- Processing time in saving subset: %.2f minutes ---" % ((time.time()  - start_time) / 60))

# import sys
# sys.exit("NetCDF created - FINISH SCRIPT")


# lccs_class = lccs_class.values

# # Extract the land cover class data
# # lccs_class = ncout['lccs_class'].sel(lat=slice(-20,-15),lon=slice(-55,-50)).values
# lccs_class = ncout['lccs_class'].sel(lat=slice(latn,latx),lon=slice(lonn,lonx)).values
# lat = ncout['lat'].sel(lat=slice(latn,latx)).values
# lon = ncout['lon'].sel(lon=slice(lonn,lonx)).values

# print("--- Processing ...: %.2f minutes ---" % ((time.time()  - start_time) / 60))

# Extract the land cover class data
lccs_class = ncout['lccs_class'].values
lat = ncout['lat'].values
lon = ncout['lon'].values

# Create a custom colormap
# unique_classes = np.unique(lccs_class)
class_colors = [colors.get(cls, (1, 1, 1)) for cls in colors.keys()]  # Default to white if class not in the dictionary


fig, ax = plt.subplots(figsize=(12,10))

cmap = plt.matplotlib.colors.ListedColormap(class_colors)
im = ax.imshow(lccs_class, cmap=cmap, origin='upper', extent=[lon.min(), lon.max(), lat.min(), lat.max()])
cbar = plt.colorbar(im, ax=ax, label='Land Cover Class')
ax.set_title('Land Cover Classification')
ax.set_xlabel('Longitude')
ax.set_ylabel('Latitude')
# ax.set_xticks(np.linspace(lon.min(), lon.max(), num=8))  # Adjust the number of ticks as needed
# ax.set_yticks(np.linspace(lat.min(), lat.max(), num=5))
ax.set_xticks(np.arange((lon.min()//5+1)*5, (lon.max()//5+1)*5, 5))
ax.set_yticks(np.arange((lat.min()//5+1)*5, (lat.max()//5+1)*5, 5))

fig.savefig(f'{PATH_opt}{patternFile}.png', dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
# fig.savefig('%s%s_latlon_%s-%s_%s-%s_v.png' % (PATH_opt,patternFile,latn,latx,lonn,lonx), dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)

print("--- Processing time in Aggregation: %.2f minutes ---" % ((time.time()  - start_time) / 60))

# ncout['lccs_class'].sel(lat=slice(latn,latx),lon=slice(lonn,lonx)).load().to_netcdf(filename+'.nc')
# print("--- Processing time in saving subset: %.2f minutes ---" % ((time.time()  - start_time) / 60))
