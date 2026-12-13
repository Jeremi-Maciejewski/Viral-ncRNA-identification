#!/bin/bash

# TSV file with RNA ID column (id_column), taxonomy column (tax_level_name),
# species name column (species_column) and header
rna_file=$1

tax_level_name=$2
id_column=$3
species_column=$4

# Directory for output and temporary files
work_dir=$5

# Output file name
out=$6

# Verify that all arguments are present
if [ -z "$rna_file" ] || [ -z "$tax_level_name" ] || [ -z "$id_column" ] ||\
        [ -z "$species_column" ] || [ -z "$work_dir" ] || [ -z "$out" ]; then
    echo -e "rfamilies_per_tax_unit.sh: Error: Insufficient number of arguments!\n\nUsage:\nrfamilies_per_tax_unit.sh rna_file tax_level_name id_column species_column work_dir"
    exit 1
fi

# Find out indexes of relevant columns
field_tax=$(head -n1 "$rna_file" | sed -e "s/\t${tax_level_name}.\+$//" -e "s/\t/\n/g" | wc -l | sed "s/$/ + 1/" | bc)
field_id=$(head -n1 "$rna_file" | sed -e "s/\t${id_column}.\+$//" -e "s/\t/\n/g" | wc -l | sed "s/$/ + 1/" | bc)
field_species=$(head -n1 "$rna_file" | sed -e "s/\t${species_column}.\+$//" -e "s/\t/\n/g" | wc -l | sed "s/$/ + 1/" | bc)

# We'll need to know in which order those 2 columns appear
if (( field_species > field_id )); then
    order_id=1
else
    order_id=2
fi

# Create temp file with all taxonomy units in the requested taxonomy level
tmpfile="${work_dir}/temp_${tax_level_name}.txt"
cut -f"$field_tax" "$rna_file" | sed -z "s/\n\n\+/\n/g" | sed -z "s/^[^\n]\+\n//" | sort | uniq > "$tmpfile"

# Create/clear output file and write a header to it
outfile="${work_dir}/${out}"
echo -e "rfam_id\tk\ttax_level\ttax_name" > "$outfile"

# Loop over all taxonomy units in temp file and do as pipeline:
# (every line corresponds to a line)
#
#do
#   Create helper table for the following filtering command
#   Take those entries (lines) from RNA file, which use $unit as their requested tax level
#   Keep only the RNA ID and species columns
#   Remove header line
#   Remove duplicate ID+species pairs
#   Remove species line, achieving such number of duplicate RNA IDs as number of species with that RNA
#   Remove duplicates, but add column documenting how many of them we had
#   uniq -c adds that column in weird format, so we need to fix it
#   Rearrange columns - number of duplicates used to be 1st, now we make it 2nd - and add general info
#   Append results to output file
#done
for unit in $(cat "$tmpfile")
do
    echo -e "${tax_level_name}\n${unit}" |\
        python3 table_filter.py -i "$rna_file" -c "$tax_level_name" -f /dev/stdin -C "$tax_level_name" |\
        cut -f"${field_id},${field_species}" |\
        sed -z "s/^[^\n]\+\n//" |\
        sort | uniq |\
        cut -f "$order_id" |\
        sort | uniq -c |\
        sed -e "s/^\s\+//" -e "s/^\([0-9]\+\)\s/\1\t/" |\
        sed "s/^\([^\t]\+\)\t\([^\t]\+\)$/\2\t\1\t${tax_level_name}\t${unit}/" \
        >> "$outfile"
done

# Delete the temporary file
rm "$tmpfile"
