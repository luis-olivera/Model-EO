import xarray as xr
import time
import numpy as np
start_time = time.time()

#####
year = '2019'
resolution_name = '10m'
tstep = 0.1

scale_factor = 3

# region = 'Sahel'
# id_region = 'A01'

region = 'Amazonia'
id_region = 'A02'

region = 'Siberia'
id_region = 'A03'

homePath = f'/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-{resolution_name}'
patternFile = f'ESACCI-HRLC-L4-MAP-CL01-{id_region}MOSAIC-{resolution_name}-P1Y-{year}-fv01.2'
# output_nc = f'{homePath}/{region}/{patternFile}_old_v4_test0_4x.nc'
#output_nc = f'{homePath}/{region}/{patternFile}_latlon_63-67_66-80.nc'
#output_nc = f'{homePath}/{region}/{patternFile}_latlon_62-69_84-89.nc'
output_nc = f'{homePath}/{region}/{patternFile}.nc'
#output_nc = f'{homePath}/{region}/{patternFile}_latlon_62-62.5_84-84.5.nc'
#####

# Load the NetCDF file
#input_file = "land_cover_10m.nc"  # Replace with your file name
input_file = output_nc
ds = xr.open_dataset(input_file, chunks={'lat': 1000, 'lon': 1000})

# Access the land cover class variable
lccs_class = ds['lccs_class']  # Replace 'lccs_class' with the actual variable name
# lccs_class = lccs_class.astype(int)


def dominant_class(block):
    """
    Determines the dominant class in a block of data.
    """
    # Flatten the block into a 1D array
    block = block.ravel()

    # Find unique values and their counts
    unique, counts = np.unique(block, return_counts=True)

    # Return the value with the highest count (dominant class)
    dominant = unique[np.argmax(counts)]
    return dominant

# Coarsening function
def coarse_dominant(data, scale_factor):
    """
    Coarsen the dataset using the dominant class rule for blocks of size `scale_factor`.
    """

    # Trim the dataset dimensions to be divisible by the scale factor
    lat_trim = data.shape[0] - (data.shape[0] % scale_factor)
    lon_trim = data.shape[1] - (data.shape[1] % scale_factor)
    trimmed_data = data.isel(lat=slice(0, lat_trim), lon=slice(0, lon_trim))

    # Reshape the data into blocks
    reshaped = trimmed_data.values.reshape(
        trimmed_data.shape[0] // scale_factor, scale_factor,
        trimmed_data.shape[1] // scale_factor, scale_factor
    )

    # Compute the dominant class for each block
    coarsened = np.zeros((reshaped.shape[0], reshaped.shape[2]), dtype=trimmed_data.dtype)
    for i in range(reshaped.shape[0]):  # Iterate over block rows
        for j in range(reshaped.shape[2]):  # Iterate over block columns
            block = reshaped[i, :, j, :]  # Extract the 10x10 block
            coarsened[i, j] = dominant_class(block)  # Apply the dominant_class function

    # Convert the coarsened result back to an xarray DataArray
    lat = np.linspace(data.lat.min(), data.lat.max(), coarsened.shape[0])
    lon = np.linspace(data.lon.min(), data.lon.max(), coarsened.shape[1])
    coarsened_da = xr.DataArray(
        coarsened, dims=("lat", "lon"), coords={"lat": lat, "lon": lon}, name="dominant_class"
    )
    return coarsened_da

# Apply the coarsening function
aggregated = coarse_dominant(lccs_class, scale_factor=scale_factor)

# Output the result
# print(coarsened_da)

# Save the aggregated data to a new NetCDF file
output_file = output_nc.replace(".nc", "_to30m.nc")
aggregated = aggregated.compute()
aggregated.to_dataset(name="lccs_class").to_netcdf(output_file)

print(f"Aggregated data saved to {output_file}")
print("--- Processing time in Aggregation: %.2f minutes ---" % ((time.time()  - start_time) / 60))


# ======================================
## PLOT aggregated image

def plotHRLC(aggregated, output_file):
    
    import matplotlib.pyplot as plt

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

    class_colors = [colors.get(cls, (1, 1, 1)) for cls in colors.keys()]  # Default to white if class not in the dictionary

    lat = aggregated['lat'].values
    lon = aggregated['lon'].values

    fig, ax = plt.subplots(figsize=(12,10))

    cmap = plt.matplotlib.colors.ListedColormap(class_colors)
    im = ax.imshow(aggregated.values, cmap=cmap, origin='upper', extent=[lon.min(), lon.max(), lat.min(), lat.max()])
    cbar = plt.colorbar(im, ax=ax, label='Land Cover Class')
    ax.set_title('Land Cover Classification')
    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=int(lon.max()-lon.min()+1) ))  # Adjust the number of ticks as needed
    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=int(lat.max()-lat.min()+1) ))
#    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=6 ))  # Adjust the number of ticks as needed
#    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=6 ))

    fig.savefig( output_file.replace(".nc", ".png"), dpi=200, bbox_inches='tight', pad_inches=0.5, facecolor='w', transparent=False)
    print("--- Processing time in Plot aggregated file: %.2f minutes ---" % ((time.time()  - start_time) / 60))

### apply function to PLOT

plotHRLC(aggregated, output_file)

# ======================================
