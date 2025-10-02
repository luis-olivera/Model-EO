#!/bin/bash
#PBS -N out.subset
#PBS -q medium
#PBS -S /bin/bash
#PBS -j eo
#PBS -v BATCH_NUM_PROC_TOT=1
#PBS -l nodes=1:ppn=1
#PBS -l mem=60gb 
##3gb
##32gb

source /usr/share/Modules/init/bash
module purge
module load gdal

cd /home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-10m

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

INPUT_TIF="./${regionFolder}/ESACCI-HRLC-L4-${product}-${region}MOSAIC-10m-P1Y-2019-fv01.2.tif"
OUT_DIR="./${regionFolder}/${product}-${region}_subsets"
mkdir -p "$OUT_DIR"

# echo "Image bounds: UL($ULX,$ULY), LR($LRX,$LRY)"

tstep=0.1
half_step=$(echo "$tstep / 2" | bc -l)

# Get bounds of the image
read ULX ULY <<< $(gdalinfo "$INPUT_TIF" | grep "Upper Left" | sed -E 's/.*\(\s*([-0-9.]+),\s*([-0-9.]+)\).*/\1 \2/')
read LRX LRY <<< $(gdalinfo "$INPUT_TIF" | grep "Lower Right" | sed -E 's/.*\(\s*([-0-9.]+),\s*([-0-9.]+)\).*/\1 \2/')

# Align
round() {
    local val=$1
    local step=$2
    awk -v v="$val" -v s="$step" 'BEGIN { printf "%.2f", s * int((v / s) + 0.5) }'
}

ULX_ALIGNED=$(round $ULX $tstep)
ULY_ALIGNED=$(round $ULY $tstep)
LRX_ALIGNED=$(round $LRX $tstep)
LRY_ALIGNED=$(round $LRY $tstep)

echo "Aligned ULX: $ULX_ALIGNED"
echo "Aligned ULY: $ULY_ALIGNED"

STEP=5

lat=$ULY_ALIGNED
while (( $(echo "$lat > $LRY_ALIGNED - $half_step" | bc -l) )); do
  lon=$ULX_ALIGNED
  while (( $(echo "$lon < $LRX_ALIGNED + $half_step" | bc -l) )); do
    next_lon=$(echo "$lon + $STEP" | bc)
    next_lat=$(echo "$lat - $STEP" | bc)

    if (( $(echo "$next_lon > $LRX_ALIGNED" | bc -l) )); then
        next_lon=$(echo "$LRX_ALIGNED + $half_step" | bc)
    fi
    if (( $(echo "$next_lat < $LRY_ALIGNED" | bc -l) )); then
        next_lat=$(echo "$LRY_ALIGNED - $half_step" | bc)
    fi

    out_name="${OUT_DIR}/ESACCI-HRLC-L4-${product}-${region}MOSAIC-10m-P1Y-2019_${lon}_${lat}.tif"

    echo "Generating tile: $out_name"
    gdal_translate \
       -projwin $lon $lat $next_lon $next_lat \
       -of GTiff \
       -co "COMPRESS=DEFLATE" \
       -co "TILED=YES" \
       "$INPUT_TIF" \
       "$out_name"

    lon=$next_lon
  done
  echo "lat=$lat, next_lat=$next_lat"
  lat=$next_lat
done