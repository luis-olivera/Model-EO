import dask

# === GLOBAL SETTINGS ===
REGION_FOLDERS = {
    "A01": "A01_Africa",
    "A02": "A02_Amazonia",
    "A03": "A03_Siberia",
}

PRODUCTS = [
    "MAP-CL01",
    "UNCERT-CL02",
    "UNCERT-IQIX",
    "UNCERT-PS01",
    "UNCERT-PS02",
]

BASE_PATH = "/home/surface6/olivera/HRLC/Data"
YEAR = "2019"
RESOLUTION = "10m"
TSTEP = 0.1

# Dask setup
def configure_dask(num_workers=1, scheduler="threads"):
    dask.config.set(scheduler=scheduler, num_workers=num_workers)
    print(f"Dask configured → {scheduler} with {num_workers} workers")

# --- Helper functions ---
def get_region_folder(region):
    if region not in REGION_FOLDERS:
        raise ValueError(f"Unknown region '{region}'. Must be one of {list(REGION_FOLDERS.keys())}")
    return REGION_FOLDERS[region]
