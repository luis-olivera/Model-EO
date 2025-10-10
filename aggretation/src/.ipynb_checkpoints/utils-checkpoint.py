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


def get_latlon(da, tstep):
    lat_ini = np.round(da["lat"][0].values, 3)
    lat_end = np.round(da["lat"][-1].values, 3)
    lon_ini = np.round(da["lon"][0].values, 3)
    lon_end = np.round(da["lon"][-1].values, 3)
    print(f"Lat range: {lat_ini} to {lat_end}")    # Latitude range
    print(f"Lon range: {lon_ini} to {lon_end}")    # Longitude range
    tlat = np.round(np.arange(lat_ini - tstep/2., lat_end, -tstep), 2)
    tlon = np.round(np.arange(lon_ini + tstep/2., lon_end, tstep), 2)
    print(f"Lat range at {tstep} resolution : {tlat[0]} to {tlat[-1]}")    # Latitude range
    print(f"Lon range at {tstep} resolution : {tlon[0]} to {tlon[-1]}")    # Longitude range
    return tlat, tlon

def plotHRLC_classes(lccs_class, colors, lat, lon):
    
    unique_classes = np.unique(lccs_class)
    class_colors = [colors.get(cls, (1, 1, 1)) for cls in unique_classes]  # Default to white if class not in the dictionary
#     class_colors = [colors.get(cls, (1, 1, 1)) for cls in colors.keys()] 

    fig, ax = plt.subplots(figsize=(24,20))

    cmap = plt.matplotlib.colors.ListedColormap(class_colors)
    im = ax.imshow(lccs_class, cmap=cmap, origin='lower', extent=[lon.min(), lon.max(), lat.min(), lat.max()])
    cbar = plt.colorbar(im, ax=ax, label='Land Cover Class')
    ax.set_title('Land Cover Classification')
    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=6))  # Adjust the number of ticks as needed
    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=6))
    plt.show()
    