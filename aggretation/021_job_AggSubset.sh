#!/bin/bash
#PBS -N out.subset.aggA02.0.10deg
#PBS -q short
#PBS -S /bin/bash
#PBS -j eo
#PBS -v BATCH_NUM_PROC_TOT=1
#PBS -l nodes=1:ppn=1
#PBS -l mem=4gb

#module list

source /usr/share/Modules/init/bash

module load python/3.9
cd /home/users/lolivera/Code/HRLC

python aggregate_HRLC_pool_fromTIFsubset.py $file
