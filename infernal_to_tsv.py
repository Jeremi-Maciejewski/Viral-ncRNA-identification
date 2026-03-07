## Author:
##   Jeremi Maciejewski

# Since Infernal outputs data in some absurd, nearly non-parseable
# file, (and shamelessly gives it a .tsv extension)
# this is required to convert it to an actual, useable TSV.
# Be careful using this, it has to make lots of assumptions to work.

# Apparently, the way to parse Infernal files is to split by any number of spaces,
# EXCEPT for header line and last, 18-th column, where spaces appear as non-separators.
# This is, according to Infernal user manual, "just as trivial to parse as tab-delimited files"

import sys, pathlib, argparse

parser = argparse.ArgumentParser(prog="Metadata statistics gatherer",
                                    description="A tool for fetching statistics about data in TSV files.")

parser.add_argument("input",
                    nargs=1,
                    type=pathlib.Path,
                    required=True,
                    help="Path to input file.",
                    dest="in")

parser.add_argument("output",
                    nargs=1,
                    type=pathlib.Path,
                    required=True,
                    help="Path to input file.",
                    dest="out")

args = parser.parse_args()

infile = open(args.in, 'r')
outfile = open(args.out, 'w')


# Cumulative sum of numeric iterable                                                                       #\
cumsum = lambda lst : [sum(lst[:i+1]) for i in range(len(lst))]                                            #|
                                                                                                           #|
# This scary list-comprehending function cuts fields from line,                                            #|
# basing on received list of accumulated field lenghts. Fields are stripped of trailing blank characters.  #|
                                                                                                           #|
#   line - A line of text, separated into fields of lengths as defined in 'sizes'.                         #|
#   sizes - A list of accumulated lengths of fields in 'line'.                                             #|
def cut_fields(line, sizes):                                                                               #|
    if sizes[0] != 0: # We need a zero element to cover the start indice                                   #|
        sizes.insert(0, 0)                                                                                 #|
                                                                                                           #|
    return([ line[ sizes[i-1] : sizes[i] ].strip(' ') for i in range(1, len(sizes)) ])                     #|
                                                                                                           #|
header_line = None # Line defining headers                                                                 #|
headers = [] # List of headers                                                                             #|
colsizes = [] # List of lengths of each column/field                                                       #|
cumcolsizes = [] # List of accumulated lenghts of columns                                                  #/
                                                           # This is all needed just to retrieve the headers

fieldcount = 18
for line in infile:
    line = line.strip()

    if len(line) == 0: # empty lines can be ignored
        continue
    elif header_line == None: # If there is no header line, we expect the 1st non-empty line to be it
        if line[0] == "#": # Such a line should start with hashtag, this is additional precaution
            header_line = line

    elif len(colsizes) == 0: # If there is header line, but field sizes are not known, we expect next non-empty line to define them
        if line[0] == "#": # Such a line should start with hashtag, this is additional precaution
            parts = line.split()

            # Obtain field sizes by testing their lengths in the definition line
            for part in parts:
                colsizes.append(len(part)+1) # 1 is added to account for the following field-separating space
            colsizes[-1] -= 1 # Last field is not followed by a separator

            cumcolsizes = cumsum(colsizes)

            headers = cut_fields(header_line, cumcolsizes)

            outfile.write('\t'.join(headers)+'\n') # Write header line to output

    else: # All other lines are data
        fields = []
        parts = line.split()
        for idx, part in enumerate(parts):
            if idx < fieldcount: # If we haven't reached target field count, each part is a field
                fields.append(part)
            else: # Otherwise, remaining parts are concatenated as the final field
                fields[-1] = fields[-1] + ' ' + part

        outfile.write('\t'.join(fields) + '\n')

infile.close()
outfile.close()
