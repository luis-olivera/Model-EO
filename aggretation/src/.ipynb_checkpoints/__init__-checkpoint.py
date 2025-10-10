"""
HRLC (High Resolution Land Cover) Utilities
===========================================

A collection of tools to read, process, and visualize ESA CCI HRLC data.

Modules
--------
- config_hrlc:     general parameters and constants
- lc_definitions:  land cover class names, colors for mapping
- utils:           general-purpose and geospatial utility functions
- utils_raster:    geospatial utility functions
- plot_utils:      plotting and colorbar helpers
"""

# ---- Metadata ----
__version__ = "1.0.0"
__author__ = "L.E. Olivera-Guerra"

# ---- Public Imports ----
from .config import (
    REGION_FOLDERS,
    PRODUCTS,
    BASE_PATH,
    YEAR,
    RESOLUTION,
    TSTEP,
)

from .lc_definitions import (
    dictLC,
    LC_CLASSES,
    LC_COLORS,
)

from .utils import (
    read_tiff_lazy,
    get_latlon,
)

from .utils_raster import (
    read_tiff_lazy,
    create_xarray_from_tif,
    get_latlon,
    update_attrs,
)

from .plot_utils import (
    get_lc_colormap,
    plot_lc_map,
    plotHRLC_classes,
)
