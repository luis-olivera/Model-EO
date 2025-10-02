#!/bin/bash

module load cdo

# Define input and output paths
path_input="/home/surface6/olivera/DATA/CCI_LAI/v1.0/0.1/"
path_output="/home/surface6/olivera/DATA/CCI_LAI/v1.0/0.1/Merged/"

# Create output directory if it doesn't exist
mkdir -p "$path_output"

# Loop through each year
for year in {2017..2018}; do
# for year in "$path_input"/*; do
    
    path_output_year=${path_output}${year}
    mkdir -p "$path_output_year"

    path_year=${path_input}${year}

    if [[ -d ${path_year} ]]; then  # Check if it's a directory
        
        echo "Processing year: $year"

        # Loop through each transect in the year
        for path_transect in "$path_year"/*; do

        	echo $path_transect

            if [[ -d $path_transect ]]; then
                transect=$(basename "$path_transect")  # Extract transect name
                echo "Processing transect: $transect"

                # Merge all files in the transect directory in time
                cdo -O mergetime "$path_transect"/*.nc "$path_output_year/LAI_${transect}_${year}_merged.nc"

                echo "Merged files for $year - $transect"
            fi
        done
    fi
done

echo "Merging completed!"