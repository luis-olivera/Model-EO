import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
# from matplotlib.colors import ListedColormap
from src import lc_definitions as lc

from matplotlib import rcParams
rcParams["axes.titlesize"] = 28
rcParams['font.size'] = 24
size=15

def get_lc_colormap():
    """Return a Matplotlib colormap for LC classes"""
    colors = [lc.LC_COLORS[k] for k in sorted(lc.LC_COLORS.keys())]
    return mcolors.ListedColormap(colors)

def plot_lc_map(data, title="Land Cover Map"):
    """Quickly plot a classified land cover array"""
    cmap = get_lc_colormap()
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(data, cmap=cmap)
    ax.set_title(title)
    plt.show()
    
def plotHRLC_classes(data, lat, lon, title='Land Cover Class'):
    """Plot a classified land cover array from HRLC definitions"""
#     unique_classes = np.unique(lccs_class)
#     class_colors = [colors.get(cls, (1, 1, 1)) for cls in unique_classes]  # Default to white if class not in the dictionary
#     class_colors = [colors.get(cls, (1, 1, 1)) for cls in colors.keys()] 
#     cmap = plt.matplotlib.colors.ListedColormap(class_colors)
    
    cmap = get_lc_colormap()
    
    # Create a discrete normalization (each class gets its own color)
    bounds = np.array(sorted(lc.LC_COLORS.keys()) + [max(sorted(lc.LC_COLORS.keys())) + 1])  # one more for upper edge
    norm = mcolors.BoundaryNorm(bounds, cmap.N)
    
    fig, ax = plt.subplots(figsize=(24,20))
    im = ax.imshow(
        data,
        cmap=cmap,
        norm=norm,
        origin='lower',
        extent=[lon.min(), lon.max(), lat.min(), lat.max()]
    )
    
    # Create a colorbar with discrete ticks
    cbar = plt.colorbar(im, ax=ax, boundaries=bounds, ticks=list(lc.LC_COLORS.keys()))
    cbar.ax.set_yticklabels([c['short'] for c in lc.LC_CLASSES.values()])
    cbar.set_label('Land Cover Class', size=26)

    ax.set_title(title)
    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=6))
    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=6))
    plt.show()
    
    
def plot_lc_uncert(data, lat, lon, title="Land Cover Uncertainty"):
    """Plot uncertainty land cover array"""
    fig, ax = plt.subplots(figsize=(16, 12))
    im = ax.imshow(
        data, 
        cmap="RdYlBu_r",
        origin='lower',
        extent=[lon.min(), lon.max(), lat.min(), lat.max()]
    )
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Land Cover Class', size=26)
    ax.set_title(title)
    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=6))
    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=6))
    
    plt.show()
    