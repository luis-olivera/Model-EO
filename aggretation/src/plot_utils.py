import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
# from matplotlib.colors import ListedColormap
from src import lc_definitions as lc

from matplotlib import rcParams
rcParams["axes.titlesize"] = 18
rcParams['font.size'] = 18
size=16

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
    
    
    
def plotHRLC_classes(data, lat, lon, title='Land Cover Class', ax=None, add_colorbar=True):
    """Plot a classified land cover array from HRLC definitions"""
    cmap = get_lc_colormap()

    # Create a discrete normalization (each class gets its own color)
    bounds = np.array(sorted(lc.LC_COLORS.keys()) + [max(sorted(lc.LC_COLORS.keys())) + 1])  # one more for upper edge
    norm = mcolors.BoundaryNorm(bounds, cmap.N)

    created_fig = False
    if ax is None:
        fig, ax = plt.subplots(figsize=(18,15))
        created_fig = True
    im = ax.imshow(
        data,
        cmap=cmap,
        norm=norm,
        origin='upper',
        extent=[lon.min(), lon.max(), lat.min(), lat.max()]
    )

    # Create a colorbar with discrete ticks if requested
    if add_colorbar:
        cbar = plt.colorbar(im, ax=ax, boundaries=bounds, ticks=list(lc.LC_COLORS.keys()))
        cbar.ax.set_yticklabels([c['short'] for c in lc.LC_CLASSES.values()])
#         cbar.set_label('Land Cover Class')#, size=26

    ax.set_title(title)
#     ax.set_xlabel('Longitude')
#     ax.set_ylabel('Latitude')
    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=6))
    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=6))
    # Only show the figure if this function created it. When an ax is supplied
    # the caller is responsible for layout and showing.
    if created_fig:
        plt.show()
    return im


def plot_lc_uncert(data, lat, lon, title="Land Cover Uncertainty", ax=None, add_colorbar=True):
    """Plot uncertainty land cover array"""
    created_fig = False
    if ax is None:
        fig, ax = plt.subplots(figsize=(16, 12))
        created_fig = True
    im = ax.imshow(
        data, 
        cmap="RdYlBu_r",
        origin='upper',
        extent=[lon.min(), lon.max(), lat.min(), lat.max()]
    )
    if add_colorbar:
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Probability (%)')#, size=26
    ax.set_title(title)
#     ax.set_xlabel('Longitude')
#     ax.set_ylabel('Latitude')
    ax.set_xticks(np.linspace(lon.min(), lon.max(), num=6))
    ax.set_yticks(np.linspace(lat.min(), lat.max(), num=6))
    
    if created_fig:
        plt.show()
    return im


def add_colorbarLC(fig, axes, im, pad=0.01, width=0.02, ylabel=None):
    """Place a single discrete colorbar next to the union bbox of `axes`.

    Parameters:
    - fig: matplotlib.Figure
    - axes: list of Axes (e.g., top-row axes)
    - im: the mappable returned by imshow
    - pad: horizontal gap between axes bbox and colorbar (fraction of figure)
    - width: colorbar width (fraction of figure)
    """
    # compute union bbox in figure coordinates using min/max of corners
    bboxes = [ax.get_position() for ax in axes]
    x0 = min(bb.x0 for bb in bboxes)
    y0 = min(bb.y0 for bb in bboxes)
    x1 = max(bb.x1 for bb in bboxes)
    y1 = max(bb.y1 for bb in bboxes)
    x = x1 + pad
    height = y1 - y0
    cax = fig.add_axes([x, y0, width, height])
    plt.colorbar(im, cax=cax, boundaries=np.array(sorted(lc.LC_COLORS.keys()) + [max(sorted(lc.LC_COLORS.keys())) + 1]), ticks=list(lc.LC_COLORS.keys()))
    cax.set_yticklabels([c['short'] for c in lc.LC_CLASSES.values()])
    cax.set_ylabel(ylabel)


def add_colorbarUncert(fig, axes, im, pad=0.01, width=0.02, ylabel='Probability (%)'):
    """Place a single continuous colorbar next to the union bbox of `axes`."""
    bboxes = [ax.get_position() for ax in axes]
    x0 = min(bb.x0 for bb in bboxes)
    y0 = min(bb.y0 for bb in bboxes)
    x1 = max(bb.x1 for bb in bboxes)
    y1 = max(bb.y1 for bb in bboxes)
    x = x1 + pad
    height = y1 - y0
    cax = fig.add_axes([x, y0, width, height])
    plt.colorbar(im, cax=cax)
    cax.set_ylabel(ylabel,size=size+2)
    
    
def plotLCfraction(ds2plot, robust=True, vmin=0, vmax=1, cmap="viridis"):
    vege2plot = ds2plot.data_vars
    ncols = 6
    if len(vege2plot)%6==0: nrows = len(vege2plot)//6
    else: nrows = len(vege2plot)//6 + 1
    gridspec_kw={'hspace': 0.3, 'wspace': 0.2}#, 'right':0.7
    fig, axs = plt.subplots(nrows=nrows, ncols=ncols,sharey=True,sharex=True,figsize=(ncols*7,nrows*6), gridspec_kw= gridspec_kw)
    for veg,ax in zip(vege2plot, axs.flatten()):
        ds2plot[veg].plot(ax=ax, cmap=cmap , robust=robust, vmin=vmin, vmax=vmax, levels=11 ) 
        ax.set_title(veg,size=24)
    return fig