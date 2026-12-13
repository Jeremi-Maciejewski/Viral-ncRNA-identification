#!/bin/bash

all_file=$1
data_dir=$2
meta_file=$3

all=$(cat "$all_file" | sed "s/|[^\t]\+//g" | python3 table_stats.py -f /dev/stdin -i "$meta_file" --id-column-filter "query name" -c "isolate_id" -N "Species" | tail -n 1 | cut -f3)
echo -e "\nfile\tspecies\tspecies%"
echo -e "${1}\t${all}\t100"

for file in "$data_dir"/*.tsv
do
    x=$(cat "$file" | sed "s/|[^\t]\+//g" | python3 table_stats.py -f /dev/stdin -i "$meta_file" --id-column-filter "query name" -c "isolate_id" -N "Species" | tail -n 1 | cut -f3)
    y=$(bc <<< "scale=4; $x / $all" ) # First divide with high precision
    z=$(bc <<< "scale=2; ($y * 100)/1") # Then multiply to get percent, divide by 1 to cut trailing 0's
    echo -e "${file}\t${x}\t${z}"
done
