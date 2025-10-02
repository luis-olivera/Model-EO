#!/usr/bin/env python3
import cdsapi
import time
from datetime import datetime
import os

# --- Configuration ---
c = cdsapi.Client(
    url="https://cds.climate.copernicus.eu/api",
    key="d230b7cc-3a79-4916-9581-141fe2248670"  # Consider using environment variable instead
)

# Time range
year = "2010"
# years = [str(y) for y in range(2010, 2025)]  # 2010-2024
months = [f"{m:02d}" for m in range(1, 13)]  # All months

# Variables to download
variables = [
    "2m_dewpoint_temperature",
    "2m_temperature",
    "skin_temperature",
    "skin_reservoir_content",
    "volumetric_soil_water_layer_1",
    "volumetric_soil_water_layer_2",
    "volumetric_soil_water_layer_3",
    "volumetric_soil_water_layer_4",
    "total_precipitation",
    "leaf_area_index_low_vegetation",
    "surface_pressure",
    "surface_solar_radiation_downwards",
    "2m_temperature_max",
    "2m_temperature_min",
]

# Output directory
output_dir = "/home/surface6/olivera/DATA/ERA5Land_desert/"
os.makedirs(output_dir, exist_ok=True)

# --- Logging setup ---
log_file = os.path.join(output_dir, "download_log.txt")
def log_message(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_file, "a") as f:
        f.write(f"[{timestamp}] {message}\n")
    print(message)

# --- Download function with retries ---
def download_era5(variable, max_retries=3):
    statistic = "daily_mean"
    if variable.endswith("_max"):
        statistic = "daily_maximum"
    elif variable.endswith("_min"):
        statistic = "daily_minimum"
    
    base_var = variable.replace("_max", "").replace("_min", "")
    output_file = os.path.join(output_dir, f"era5_land_{variable}_2010-2024.nc")
    
    for attempt in range(max_retries):
        try:
            log_message(f"Attempt {attempt + 1}/{max_retries} for {variable}")
            
            c.retrieve(
                "derived-era5-land-daily-statistics",
                {
                    "format": "netcdf",
                    "variable": base_var,
                    "statistic": statistic,
                    "year": year,
                    "month": months,
                    "day": [f"{d:02d}" for d in range(1, 32)],
                    "time": "00:00",
                    "area": [-20.9, -71.8, -32.3, -66.8],
                },
                output_file
            )
            log_message(f"Successfully downloaded {variable}")
            return True
            
        except Exception as e:
            log_message(f"Error downloading {variable}: {str(e)}")
            if attempt < max_retries - 1:
                wait_time = 60 * (attempt + 1)  # Exponential backoff
                log_message(f"Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)
            else:
                log_message(f"Failed to download {variable} after {max_retries} attempts")
                return False

# --- Main execution ---
if __name__ == "__main__":
    log_message("=== Starting ERA5-Land download ===")
    
    # Download variables one by one with error handling
    for var in variables:
        log_message(f"Processing variable: {var}")
        success = download_era5(var)
        
        if not success:
            log_message(f"Warning: Failed to download {var}, moving to next variable")
            continue
            
        # Add delay between downloads to avoid rate limiting
        time.sleep(30)
    
    log_message("=== All downloads completed ===")



# import cdsapi
# c = cdsapi.Client(
# #     url="https://cds.climate.copernicus.eu/api/v2",
#     url="https://cds.climate.copernicus.eu/api",
#     key="d230b7cc-3a79-4916-9581-141fe2248670"
# )

# c.retrieve(
#     'reanalysis-era5-single-levels',
#     {
#         'product_type': 'reanalysis',
#         'variable': '2m_temperature',
#         'year': '2023',
#         'month': '01',
#         'day': '01',
#         'time': '12:00',
#         'format': 'netcdf',
#     },
#     'test_download.nc'
# )