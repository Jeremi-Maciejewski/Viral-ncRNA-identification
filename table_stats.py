import sys
import pathlib
import argparse
import warnings

# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Table data statistics gatherer",
                                        description="A tool for fetching statistics about data contained in TSV files.")

    parser.add_argument("-i",
                        "--i",
                        "--input",
                        type=pathlib.Path,
                        required=True,
                        help="Name of an input TSV file with the data to analyse. A header line with column names is required.",
                        dest="input")

    parser.add_argument("-c",
                        "--c",
                        "--id-column",
                        type=str,
                        required=False,
                        help="Name of column in the input file, where IDs are found. Used in conjunction with -f, -e or --ignore-duplicates .",
                        dest="id_main")

    parser.add_argument("-s",
                        "--s",
                        "--sort",
                        type=str,
                        choices=['value', 'name'],
                        required=False,
                        help="How to sort output data within a category. By default sorting is descending/alphabetical, this can be inverted using -r.",
                        dest="sort")

    parser.add_argument("-r",
                        "--r",
                        "--reverse",
                        action="store_true",
                        help="If used alongside -s, inverts the order of sorting (default is descending/alphabetic).",
                        dest="rev")

    parser.add_argument("-N",
                        "--n",
                        "--numberof-column",
                        type=str,
                        nargs='+',
                        default=list(),
                        help="Name of column in the input file, for which a number of distinct values should be gathered. Multiple can be specified.",
                        dest="num_columns")

    parser.add_argument("-F",
                        "--F",
                        "--fill-column",
                        type=str,
                        nargs='+',
                        default=list(),
                        help="Name of column in the input file, for which a percent of filled (non-empty) cells should be calculated. Multiple can be specified.",
                        dest="fill_columns")

    parser.add_argument("-S",
                        "--S",
                        "--summary-column",
                        type=str,
                        nargs='+',
                        default=list(),
                        help="Name of column in the input file, for which a summary of occuring values should be calculated. Multiple can be specified. (Warning: with multiple uniqe values present, output may be very large!)",
                        dest="summ_columns")

    parser.add_argument("-f",
                        "--f",
                        "--filter-by",
                        type=pathlib.Path,
                        required=False,
                        help="Name of a filtering TSV file with IDs. A header line with column names is required. While evaluating input file, only lines with IDs matching those found in filtering file will be considered. If specified, then -c and --id-column-filter must be too.",
                        dest="filt")

    parser.add_argument("--id-column-filter",
                        type=str,
                        required=False,
                        help="Name of column in a filtering file, where IDs to include in results are found. Used in conjunction with -f .",
                        dest="id_id")

    parser.add_argument("-e",
                        "--e",
                        "--exclude-by",
                        type=pathlib.Path,
                        required=False,
                        help="Name of an exclusion TSV file with IDs. A header line with column names is required. Reverse of -f, only IDs NOT found in the file will be evaluated. If specified, then -c and --id-column-exclude must be too.",
                        dest="excl")

    parser.add_argument("--id-column-exclude",
                        type=str,
                        required=False,
                        help="Name of column in an exclusion file, where IDs to be excluded from results are found. Used in conjunction with -e .",
                        dest="id_excl")

    parser.add_argument("--no-header",
                        action="store_true",
                        help="Skips the header line.",
                        dest="nohead")

    parser.add_argument("--total",
                        action="store_true",
                        help="Appends an additional value specifying number of evaluated (not filtered out) rows.",
                        dest="addtotal")

    parser.add_argument("--ignore-duplicates",
                        action="store_true",
                        help="If used alongside -c, only the first line matching any given ID will be considered. Subsequent lines with same ID will be skipped.",
                        dest="nodups")

    return parser

# Tests whether arguments specified in input argparse.Namespace are valid.
# If supress_errors is set to True, returns a list of errors which would have occured.
# Otherwise, the first encountered error is raised.
def validate_args(args : argparse.Namespace, supress_errors=False):
    def error(errorlist):
        if supress_errors:
            errorlist.append(err)
            return errorlist

        else:
            parser.print_help()
            raise err

    errorlist = []

    # Verify that there is at least one column to be analysed
    if len(args.num_columns) + len(args.fill_columns) + len(args.summ_columns) == 0:
        err = ValueError("No columns to fetch data for were specified. You must specify at least one of: -N -F -S .")
        errorlist = error(errorlist)

    # -f and -e require -c
    if (args.filt or args.excl) and not args.id_main:
        err = ValueError("Either -f or -e were used, but -c is missing. Name of input column with IDs must be known to filter or exclude.")
        errorlist = error(errorlist)

    # -f requires --id-column-filter
    if args.filt and not args.id_id:
        err = ValueError("-f used, but --id-column-filter is missing. Name of column with included IDs must be known to filter.")
        errorlist = error(errorlist)

    # -e requires --id-column-exclude
    if args.excl and not args.id_excl:
        err = ValueError("-e used, but --id-column-exclude is missing. Name of column with excluded IDs must be known to exclude.")
        errorlist = error(errorlist)

    # --ignore-duplicates requires -c
    if args.nodups and not args.id_main:
        err = ValueError("--ignore-duplicates used, but -c is missing. Name of input column with IDs must be known to detect duplicated IDs.")
        errorlist = error(errorlist)

    return errorlist


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    validate_args(args)

    # Case should not matter in column names, so lowercase them
    args.num_columns = [c.lower() for c in args.num_columns]
    args.fill_columns = [c.lower() for c in args.fill_columns]
    args.summ_columns = [c.lower() for c in args.summ_columns]

    # If results are to be filtered, gather IDs from -f
    if args.filt or args.excl:
        if args.filt:
            idfile = open(args.filt, 'r')
        else:
            idfile = open(args.excl, 'r')

        ids = set() # No need to store duplicate IDs, so store it in set
        id_col = None
        for line in idfile:
            line = line.strip()

            if len(line) == 0: # Empty line
                continue
            elif id_col == None: # ID column not known, header should be next
                parts = line.split('\t')
                header = [p.strip().lower() for p in parts] # List of lowercased column names

                try:
                    if args.filt:
                        id_col = header.index(args.id_id.lower()) # Which of names matches specified ID column
                    else:
                        id_col = header.index(args.id_excl.lower()) # Which of names matches specified ID column
                except ValueError: # None, turns out - error
                    print(f"Error: Specified ID column (\'{args.id_id}\') could not be found in the header of filtering file \'{args.filt}\'! Aborting...")
                    sys.exit(1)

            else: # Normal line, get ID
                parts = line.split('\t')

                ids.add(parts[id_col])

        idfile.close()

    # We'll need list of names of all evaluated columns
    all_cols = {n : None for n in args.num_columns + args.fill_columns + args.summ_columns}

    inputfile = open(args.input, 'r')

    id_col = None # Number of column with IDs
    num_found = 0 # Number of all columns which were not filtered out
    meta_data = {} # Dict of all gathered data
    for line in inputfile:
        line = line.strip()

        if len(line) == 0: # Empty line
            continue
        elif id_col == None: # ID column not known, header should be next
            parts = line.split('\t')
            header = [p.strip().lower() for p in parts] # List of lowercased column names

            if args.id_main: # If ID column was specified, get its number
                try:
                    id_name = args.id_main.lower()
                    id_col = header.index(id_name)
                except ValueError:
                    print(f"Error: Specified ID column (\'{args.id_main}\') could not be found in the header of input file \'{args.input}\'! Aborting...")
            else:
                # Placeholders
                id_name = ""
                id_col = 0


            # Get numbers of all relevant columns
            for cname in all_cols.keys():
                try:
                    all_cols[cname] = header.index(cname)
                except ValueError: # Skip missing columns with a warning
                    warnings.warn(f"Column \'{cname}\' could not be found in the header of input file \'{args.input}\' - stats for this column will not be generated.")

            all_cols = {k : v for k, v in all_cols.items() if v is not None} # Remove missing columns

            # Arrange meta_data as dict of:
            #   col_name : [FILLED_NUM, SUMMARY_DICT]
            #
            # (SUMMARY_DICT is also used by -N)
            meta_data = {k : [0, {}] for k in all_cols.keys()}
            meta_data[id_name] = [0, {}]

        else: # Normal line
            parts = line.split('\t') # List of column values

            # Only evaluate if (line matches filtering IDs OR -f not specified) AND
            # (line's ID is not a duplicate OR --ignore-duplicates not specified)
            filter_out = (args.filt and parts[id_col] not in ids) or (args.excl and parts[id_col] in ids)
            skip_duplicate = args.nodups and meta_data[id_name][1].get(parts[id_col], 0) > 0
            if not filter_out and not skip_duplicate:
                num_found += 1

                for n, pos in all_cols.items(): # For every relevant column
                    val = parts[pos] # Get its value

                    if len(val) == 0: continue # If empty, skip

                    # If needed, record number of occurencies of value
                    if n in args.num_columns or n in args.summ_columns:
                        meta_data[n][1][val] = meta_data[n][1].get(val, 0) + 1

                    # If needed, record that value is not empty
                    if n in args.fill_columns:
                        meta_data[n][0] += 1

                # If ID column is specified, always record how many times an ID was encountered
                # (for --ignore-duplicates purposes)
                if args.id_main and not (id_name in (args.num_columns + args.summ_columns)):
                    meta_data[id_name][1][parts[id_col]] = meta_data[id_name][1].get(parts[id_col], 0) + 1


    if args.sort == "name":
        first = lambda x : x[0]
        # Create list of tuples corresponding to meta_data, but with its internal dict sorted (by value texts)
        tmp_data = [(k, [v[0], dict(sorted(v[1].items(), reverse=args.rev, key=first))] ) for k, v in meta_data.items()]
        # Sort the list of tuples itself (by name of column) and convert back to dict; replace meta_data
        meta_data = dict(sorted(tmp_data, reverse=args.rev, key=first))

    if not args.nohead:
        print("stat\tcolumn\tvalue\t(value2)")

    # Lists of strings representing each column, one list for every stat type
    numstat = []
    fillstat = []
    summstat = []
    if args.addtotal: numstat.append( ("NUM\t-\t{1}", (None, num_found)) )

    for k in meta_data:
        if k in args.num_columns:
            numstat.append( ("NUM\t{0}\t{1}", (k, len(meta_data[k][1]))) )

        if k in args.fill_columns:
            fillstat.append( ("FIL\t{0}\t{1:.2f}%", (k, meta_data[k][0] / num_found * 100)) )

        if k in args.summ_columns:
            section = [] # list of data lines within one column's summary
            just = '\t' + ' '*len(k) + '\t' # Justification, to output values aesthetically and in valid columns

            # Add format strings and data of every evaluated column
            for val, num in meta_data[k][1].items():
                section.append( ("SMD\t\t{0}\t{1}", (num, val)) )

            # sort by 1st format parameter (which is the number of occurencies of column value)
            if args.sort == "value":
                section = sorted(section, reverse=args.rev, key=lambda x: x[1][0])

            # Apply format
            section = [l[0].format(*l[1]) for l in section]

            # Construct summary's string and add to stat's list
            summstat.append((f"SMH\t{k}\t(\n" + '\n'.join(section) + "\nSME"+"\t\t)", (None, 0)))

    for stat in (numstat, fillstat, summstat):
        if not stat: continue # Skip if no columns were evaluated by this stat

        # Sort by numeric value (of stat, not column)
        # Warning: this assumes that this value is a 2nd format value!
        if args.sort == "value":
            stat = sorted(stat, reverse=args.rev, key=lambda x : x[1][1])

        stat = [l[0].format(*l[1]) for l in stat]
        try:
            print('\n'.join(stat))
        except BrokenPipeError: # Output was piped to another program, which already terminated
            sys.exit(0)
