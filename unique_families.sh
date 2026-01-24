#!/bin/bash

all_file=$1
data_dir=$2

all=$(cut -f1 "$all_file" | sed "/^#/d" | sort | uniq | wc -l)
echo -e "\nfile\tfamilies\tfamily%"
echo -e "${1}\t${all}\t100"

for file in "$data_dir"/*.tsv
do
    x=$(cut -f1 "$file" | sed "/^#/d" | sort | uniq | wc -l)
    y=$(bc <<< "scale=4; $x / $all" ) # First divide with high precision
    z=$(bc <<< "scale=2; ($y * 100)/1") # Then multiply to get percent, divide by 1 to cut trailing 0's
    echo -e "${file}\t${x}\t${z}"
done
