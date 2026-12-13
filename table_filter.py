import sys
import pathlib
import argparse

# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Table filtering tool",
                                        description="A tool for filtering a TSV file by including or excluding rows with certain values, using an accessory TSV file.")

    parser.add_argument("-i",
                        "--i",
                        "--input",
                        type=pathlib.Path,
                        required=True,
                        help="Name of an input TSV file which is to be filtered. A header line with column names is required.",
                        dest="input")

    parser.add_argument("-c",
                        "--c",
                        "--id-column",
                        type=str,
                        required=True,
                        help="Name of column in the input file, by which it is to be filtered.",
                        dest="id_main")

    parser.add_argument("-f",
                        "--f",
                        "--filter-by",
                        type=pathlib.Path,
                        required=True,
                        help="Name of a TSV file with values matching those in -c. A header line with column names is required. Must contain column -C. In the input file, only lines with values in -c matching those found in -C (this file) will be kept.",
                        dest="filt")

    parser.add_argument("-C",
                        "--C",
                        "--id-column-filter",
                        type=str,
                        required=True,
                        help="Name of column in the filtering file (-f), where values from -c to be kept are found.",
                        dest="id_id")

    parser.add_argument("-e",
                        "--e",
                        "--exclude",
                        action="store_true",
                        help="If set, inverts the filtering mechanism - while normally -C specifies which values in -c are to be kept, with this flag values from -C will be excluded and all others will be kept.",
                        dest="exclude")

    return parser


# Gather a set of values in a specific column of a TSV file with a header.
def get_ids(idfile, col):
    ids = set()
    id_col = None
    for line in idfile:
        line = line.strip()

        if len(line) == 0: # Empty line
            continue
        elif id_col == None: # ID column not known, header should be next
            parts = line.split('\t')
            header = [p.strip().lower() for p in parts] # List of lowercased column names

            try:
                id_col = header.index(args.id_id.lower()) # Which of the column names matches specified ID column?
            except ValueError: # None of them, turns out - error
                raise ValueError(f"Error: Column \'{col}\' could not be found in the header of file \'{idfile}\'!")

        else: # Normal line, get ID
            parts = line.split('\t')

            ids.add(parts[id_col])

    idfile.close()
    return ids


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    idfile = open(args.filt, 'r')
    ids = get_ids(idfile, args.id_id)

    infile = open(args.input, 'r')
    id_col = None # Index of -c column
    for line in infile:
        line = line.strip('\n')

        toprint = None
        if len(line) == 0: # Line is empty, so just print a newline (always appended by print)
            toprint = ""
        elif id_col is None: # Column index is not yet known, next line should be the header
            parts = line.split('\t')
            header = [p.strip() for p in parts] # As a failsafe, trailing whitespaces are stripped from column names (for the purpose of matching, they are retained in output)

            try:
                id_col = header.index(args.id_main.strip())
            except ValueError:
                raise ValueError(f"Column -c (\'{args.id_main}\') could not be found in the header of input file (\'{args.input}\')!")

            toprint = line
        else: # Data row
            parts = line.split('\t')

            if parts[id_col] in ids: # The row's -c value is present in the filtering file
                include = not args.exclude # Keep the row if we're to filter by 'ids', or discard if we're to exclude by them
            else: # The row's -c value is NOT present in the filtering file
                include = args.exclude # Discard the row if we're to filter by 'ids', or keep it if we're to exclude by them

            if include:
                toprint = line

        if toprint is not None:
            try:
                print(toprint)
            except BrokenPipeError:
                sys.exit(0)
