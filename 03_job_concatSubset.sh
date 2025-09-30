#!/bin/bash
#PBS -N out.concatSubset
#PBS -q medium
#PBS -S /bin/bash
#PBS -j eo
#PBS -v BATCH_NUM_PROC_TOT=1
#PBS -l nodes=1:ppn=1
##PBS -l mem=4gb

#module list

source /usr/share/Modules/init/bash

module load python/3.9
cd /home/users/lolivera/Code/HRLC

# # It doesn't work launched from 02_jobLauncherAgg.sh after all aggregation jobs :
# echo "Files to be concatenated: $file"

# python concatSubset.py $file
# # python concatSubset.py /home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-10m/UNCERT-IQIX-A02_subsets/ESACCI-HRLC-L4-UNCERT-IQIX-A02MOSAIC-0.1deg-P1Y-2019.nc


# So, "03_job_concatSubset.sh" has to be directly launched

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

OUT_DIR="./${regionFolder}/home/surface6/olivera/HRLC/Data/ESACCI-HRLC-L4-MOSAIC-10m/${product}-${region}_subsets" 
outputFile="ESACCI-HRLC-L4-${product}-${region}MOSAIC-0.1deg-P1Y-2019.nc"

python concatSubset.py "${OUT_DIR}/${outputFile}"