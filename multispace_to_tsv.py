### Ignore this file, see infernal_to_tsv.py
### Turns out, this is wrong, BECAUSE, Infernal output does not
### actually sync the length definition line with longest data entry in column,
### causing some fields to overflow.

### Apparently, the way to parse Infernal files is to split by any number of spaces, EXCEPT for
### header line and last, 18-th column, where spaces appear as non-separators.
### This is, according to Infernal user manual, "just as trivial to parse as tab-delimited files"



## Author:
##   Jeremi Maciejewski

# This script converts a multi-space-separated file (with header line and field length definition line) into tab-separated file (TSV)
# Supports field length definition lines such as (white character-separated, fill-in symbol irrelevant):
# "----- ----------- ---- -- - ------------"

import sys

# Cumulative sum of numeric iterable
cumsum = lambda lst : [sum(lst[:i+1]) for i in range(len(lst))]

# This scary list-comprehending function cuts fields from line,
# basing on received list of accumulated field lenghts. Fields are stripped of trailing blank characters.
# As unreadable as it is, we're going to do that a lot, so that might be worth optimizing a little.
#   line - A line of text, separated into fields of lengths as defined in 'sizes'.
#   sizes - A list of accumulated lengths of fields in 'line'.
def cut_fields(line, sizes):
    if sizes[0] != 0: # We need a zero element to cover the start indice
        sizes.insert(0, 0)

    return([ line[ sizes[i-1] : sizes[i] ].strip(' ') for i in range(1, len(sizes)) ])


infname = sys.argv[1] # input file name is first argument
outfname = sys.argv[2] # output file name is second argument - this will be a proper TSV.

infile = open(infname, 'r')
outfile = open(outfname, 'w')

header_line = None # Line defining headers
headers = [] # List of headers
colsizes = [] # List of lengths of each column/field
cumcolsizes = [] # List of accumulated lenghts of columns
for line in infile:
    line = line.strip() # Remove trailing blank characters, just in case

    if line == "": # empty lines can be ignored
        continue

    elif header_line == None: # If there is no header line, we expect the 1st non-empty line to be it
        if line[0] == "#": # Such a line should start with hashtag, this is additional precaution
            header_line = line

    elif len(colsizes) == 0: # If there is header line, but field sizes are not known, we expect next non-empty line to define them
        if line[0] == "#": # Such a line should start with hashtag, this is additional precaution
            fields = line.split()

            # Obtain field sizes by testing their lengths in the definition line
            for field in fields:
                colsizes.append(len(field)+1) # 1 is added to account for the following field-separating space
            colsizes[-1] -= 1 # Last field is not followed by a separator

            cumcolsizes = cumsum(colsizes)

            headers = cut_fields(header_line, cumcolsizes)

            outfile.write('\t'.join(headers)+'\n\n') # Write header line to output

    else: # We have all necessary information, so following non-empty lines can be interpreted as data
        outfile.write( '\t'.join(cut_fields(line, cumcolsizes))+'\n' )

infile.close()
outfile.close()
