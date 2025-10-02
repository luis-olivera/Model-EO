#!/bin/bash
# Launcher for jobs aggregating the subset (TIF) files to 0.1deg. After aggregatation, the concatenation job is lanched to merge all aggregation 
# To be launched after all subset (TIF) files are present in the TIF_DIR (produced by job_subset.sh).
# Afte job_subset.sh

# Directory containing the .tif files
region="A02"
product="MAP-CL01"
# product="UNCERT-CL02"
# product="UNCERT-IQIX"
# product="UNCERT-PS01"
# product="UNCERT-PS02"

case "$region" in
  A01) regionFolder="A01_Africa" ;;
  A02) regionFolder="A02_Amazonia" ;;
  A03) regionFolder="A03_Siberia" ;;
  *) echo "Unknown region: $region" ; exit 1 ;;
esac

TIF_DIR="/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-10m/${regionFolder}/${product}-${region}_subsets" #/tiles_5x5
JOB_SCRIPT="021_job_AggSubset.sh"

JOB_CONCAT="03_job_concatSubset.sh"
outputFile="ESACCI-HRLC-L4-${product}-${region}MOSAIC-0.1deg-P1Y-2019.nc"

# Store submitted job IDs
job_ids=()

for tif_file in "$TIF_DIR"/*.tif; do
    # Get filename without extension
    base_name=$(basename "$tif_file" .tif)
    base_name=${base_name//10m/0.1deg}
    
    nc_file="${TIF_DIR}/${base_name}.nc"
#     echo $nc_file
    
    # Check if .nc already exists
    if [[ ! -f "$nc_file" ]]; then
        echo "Submitting job for: $tif_file"
        # Submit the job and capture the job ID
        job_id=$(qsub -v file="$tif_file" "$JOB_SCRIPT")
#         qsub -v file="$tif_file" "$JOB_SCRIPT"
    else
        echo "Skipping existing file: $nc_file"
    fi
done

# # Submit the final job with dependency if there were jobs submitted
# if (( ${#job_ids[@]} > 0 )); then
#     # Join job IDs with colon
#     deps=$(IFS=:; echo "${job_ids[*]}")

#     echo "Submitting final concat job with dependency on: $deps"
#     qsub -W depend=afterok:$deps -v file="${TIF_DIR}/${outputFile}" "$JOB_CONCAT"
# else
#     echo "All files already processed. Submitting concat job immediately: $JOB_CONCAT"
#     qsub -v file="${TIF_DIR}/${outputFile}" "$JOB_CONCAT"
# fi

