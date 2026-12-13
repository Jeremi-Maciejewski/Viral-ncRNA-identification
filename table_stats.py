import sys
import pathlib
import argparse
import contextual_argparse as cargparse
import warnings

# Output stat markers:
# NUM - Number of unique values in the column - "NUM <tab> column_name <tab> num_vals"
# FIL - Percent of rows with non-empty value in the column - "FIL <tab> column_name <tab> perc_filled"
# CNT - Sum of numeric values in the column - "CNT <tab> column_name <tab> sum"
# MAX - Maximum of numeric values in the column - "MAX <tab> column_name <tab> max"
# SMH - Header of a Summary section - "SMH <tab> column_name <tab> ("
# SMD - Data row of a Summary section - "SMD <tab> <tab> number_of_occurencies <tab> value"
# SME - End of a Summary section - "SME <tab> <tab> )"
# GRH - Header of Grouped data section - "GRH <tab> column_name <tab> grouping_column <tab> ("
# GRD - Data row of Grouped data section - "GRD <tab> <tab> grouped_stat_marker <tab> group <tab> stat_value1 <tab> (stat_value2) <tab> (...)"
# GRE - End of a Grouped data section - "GRE <tab> <tab> <tab> )"


# Constructs an argument parser for this program
# Note: this is not a default argparse.ArgumentParser, it is a subclass of it,
# contextual_argparse.ContextualParser
def create_parser():
    parser = cargparse.ContextualParser(prog="Table data statistics gatherer",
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

    nact = parser.add_argument("-N",
                                "--n",
                                "--numberof-column",
                                type=str,
                                nargs='+',
                                action='append',
                                default=list(),
                                help="Name of column in the input file, for which a number of DISTINCT values should be gathered. Multiple can be specified.",
                                dest="num_columns")

    fact = parser.add_argument("-F",
                                "--F",
                                "--fill-column",
                                type=str,
                                nargs='+',
                                action='append',
                                default=list(),
                                help="Name of column in the input file, for which a percent of filled (non-empty) cells should be calculated. Multiple can be specified.",
                                dest="fill_columns")

    cact = parser.add_argument("-C",
                                "--C",
                                "--count-column",
                                type=str,
                                nargs='+',
                                action='append',
                                default=list(),
                                help="Name of column in the input file, for which a sum of numeric values should be calculated. All values in column MUST be numeric. Multiple can be specified.",
                                dest="cnt_columns")

    mact = parser.add_argument("-M",
                                "--M",
                                "--max-column",
                                type=str,
                                nargs='+',
                                action='append',
                                default=list(),
                                help="Name of column in the input file, for which a maximum of numeric values should be calculated. All values in column MUST be numeric. Multiple can be specified.",
                                dest="max_columns")

    sact = parser.add_argument("-S",
                                "--S",
                                "--summary-column",
                                type=str,
                                nargs='+',
                                action='append',
                                default=list(),
                                help="Name of column in the input file, for which a summary of occuring values should be calculated. Multiple can be specified. (Warning: with multiple uniqe values present, output may be very large!)",
                                dest="summ_columns")

    gact = parser.add_argument("-g",
                                "--g",
                                "--group",
                                type=str,
                                action=cargparse.ContextualAction,
                                context=[nact, fact, cact, mact],
                                help="Column, by whose values to group the preceding column by. Specified following -N, -F, -C or -M, it causes the result of those statistics to be split into groups basing on values of -g column in the same row. Note: this is slower and output is much more convoluted than without grouping.",
                                dest="group_map")

    aact = parser.add_argument("-a",
                                "--a",
                                "--aggregate",
                                type=pathlib.Path,
                                action=cargparse.ContextualAction,
                                context=[gact],
                                help="A TSV file to be used to aggregate groups. The grouping column (-g) preceding this flag will be aggregated. The file must contain columns --aggregate-parent and --aggregate-members. Aggregation allows to join multiple groups specified in -g into one parent-group specified in --aggregate-parent. The column --aggregate-members should contain a list of group names (from -g) which should be aggregated into corresponding --aggregate-parent . Members in this list are separated by symbol specified via --aggregate-separator .",
                                dest="aggregate_map")

    parser.add_argument("--aggregate-parent",
                        type=str,
                        action=cargparse.ContextualAction,
                        context=[aact],
                        help="Column in -a that specifies the parent-group into which --aggregate-members groups will be aggregated.",
                        dest="agg_parent_map")

    parser.add_argument("--aggregate-members",
                        type=str,
                        action=cargparse.ContextualAction,
                        context=[aact],
                        help="Column in -a that specifies the member groups of --aggregate-parent group. This is a list separated by --aggregate-separator in which every member corresponds to a group from -g.",
                        dest="agg_members_map")

    parser.add_argument("--aggregate-separator",
                        type=str,
                        action=cargparse.ContextualAction,
                        context=[aact],
                        help="Separator of the list in --aggregate-members column of -a.",
                        dest="agg_sep_map")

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
    if len(args.num_columns) + len(args.fill_columns) + len(args.summ_columns) +\
            len(args.cnt_columns) + len(args.max_columns) == 0:
        err = ValueError("No columns to fetch data for were specified. You must specify at least one of: -N -F -S -M .")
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


    # If there is an aggregation request, verify that it has all the required sub-flags
    if args.aggregate_map:
        idx = -1
        for val in args.aggregate_map["group_map"]:
            if val is None: continue
            else:   idx += 1

            try:
                assert args.agg_parent_map["aggregate_map"][idx] is not None
            except (KeyError, IndexError, AssertionError):
                err = ValueError(f"-a used without corresponding --aggregate-parent. The aggregation file {str(val)} has no parent-group column specified.")
                errorlist = error(errorlist)

            try:
                assert args.agg_members_map["aggregate_map"][idx] is not None
            except (KeyError, IndexError, AssertionError):
                err = ValueError(f"-a used without corresponding --aggregate-members. The aggregation file {str(val)} has no member groups list column specified.")
                errorlist = error(errorlist)

            try:
                assert args.agg_sep_map["aggregate_map"][idx] is not None
            except (KeyError, IndexError, AssertionError):
                err = ValueError(f"-a used without corresponding --aggregate-separator. The member groups lists column in aggregation file {str(val)} has no separator specified and so cannot be parsed.")
                errorlist = error(errorlist)


    return errorlist


def prepare_aggregation_dict(fileobj, parent, members, separator):
    agg_dict = dict()
    pcol = None
    memcol = None
    for line in fileobj:
        line = line.rstrip('\n')

        if not line:
            continue
        elif pcol is None:
            parts = line.split('\t')
            header = [p.strip().lower() for p in parts] # List of lowercased column names

            try:
                pcol = header.index(parent.lower())
            except ValueError:
                error = ValueError(f"Parent column '{parent}' could not be found in header of aggregation file!")
                raise error

            try:
                memcol = header.index(members.lower())
            except ValueError:
                error = ValueError(f"Members column '{members}' could not be found in header of aggregation file!")
                raise error
        else:
            parts = line.split('\t')

            pt = parts[pcol]
            for m in parts[memcol].split(separator):
                agg_dict[m.strip()] = pt

    return agg_dict


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    validate_args(args)


    # Flatten lists of columns.
    # Case should not matter in column names, so lowercase them.
    for ctype in ("num_columns", "fill_columns", "cnt_columns", "max_columns", "summ_columns"):
        dat = args.__dict__[ctype]

        dat_n = []

        dat_mod_grp = None
        dat_mod_grp_n = []
        if ctype in args.group_map:
            dat_mod_grp = args.group_map[ctype].copy()

        for i, arg in enumerate(dat):
            if dat_mod_grp:
                dat_mod_grp_n += [dat_mod_grp[i]]*len(arg)

            dat_n += arg

        if dat_mod_grp:
            args.group_map[ctype] = dat_mod_grp_n

        args.__dict__[ctype] = [c.lower() for c in dat_n]

    # Lowercase column names in group maps,
    # as well as gather grouping columns into list
    group_cols = set()
    grouped_cols = dict()
    group_map = args.group_map.copy()
    group_map.clear()
    for subjstat, groupcols in args.group_map.items():
        # Populate a lowercased version of this dict
        group_map[subjstat] = [gc.lower() if gc is not None else None for gc in groupcols]

        group_cols = group_cols.union([gc for gc in group_map[subjstat] if gc is not None])
        for idx, gcol in enumerate(group_map[subjstat]):
            if gcol is None: continue

            subj_col = args.__dict__[subjstat][idx]

            gcols_set = grouped_cols.get(subj_col, set())
            gcols_set.add(gcol)
            grouped_cols[subj_col] = gcols_set

    args.group_map = group_map
    group_cols = list(group_cols)

    # Lowercase column names in other contextual maps
    for maptype in ("agg_parent_map", "agg_members_map"):
        group_map = dict()
        for subjstat, relcols in args.__dict__[maptype].items():
            group_map[subjstat] = [rc.lower() if rc is not None else None for rc in relcols]

        args.__dict__[maptype] = group_map

    del group_map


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
    # Note, group_cols NEED to go first, since evaluation of other columns
    # depends on their values
    all_cols = {n : None for n in group_cols + args.num_columns + args.fill_columns +
                                    args.summ_columns + args.cnt_columns + args.max_columns}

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
                    raise ValueError(f"Error: Specified ID column (\'{args.id_main}\') could not be found in the header of input file \'{args.input}\'!")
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
                    if cname in group_cols:
                        warnings.warn(f"The above removed column (\'{cname}\') was a grouping column for one or more columns - stats for these columns will not be grouped.")

            all_cols = {k : v for k, v in all_cols.items() if v is not None} # Remove missing columns

            # Arrange meta_data as dict of:
            #   col_name : [FILLED_NUM/FILLED_DICT, SUMMARY_DICT/GROUPED_DICT, CURRENT_VAL]
            #
            # (SUMMARY_DICT is also used by -N
            #  FILLED_DICT and GROUPED_DICT are used instead if the column is to be grouped)
            # (CURRENT_VAL is used by grouping columns)
            meta_data = {k : [0, {}, None] for k in all_cols.keys()}
            meta_data[id_name] = [0, {}, None]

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
                    grouping = n in group_cols

                    if grouping: # If grouping column, record its current value. This goes before emptiness check
                        meta_data[n][2] = val

                    #if len(val) == 0: continue # If empty, skip

                    # Check if column is to be grouped
                    grouped = n in grouped_cols

                    # If needed, record number of occurencies of value
                    if len(val) > 0 and n in args.num_columns + args.summ_columns +\
                            args.cnt_columns + args.max_columns:
                        if grouped:
                            for gcol in grouped_cols[n]:
                                group = meta_data[gcol][2]

                                if not meta_data[n][1].get(gcol): # If dict for this groupcol does not exist
                                    meta_data[n][1][gcol] = dict()

                                if not meta_data[n][1][gcol].get(group): # If dict for this group does not exist
                                    meta_data[n][1][gcol][group] = dict()

                                meta_data[n][1][gcol][group][val] = \
                                    meta_data[n][1][gcol][group].get(val, 0) + 1
                        else:
                            meta_data[n][1][val] = meta_data[n][1].get(val, 0) + 1

                    # If needed, record that value is not empty
                    if n in args.fill_columns:
                        if grouped:
                            for gcol in grouped_cols[n]:
                                group = meta_data[gcol][2]

                                if meta_data[n][0] == 0: # If stat was not yet set up as grouped
                                    meta_data[n][0] = dict()

                                if not meta_data[n][0].get(gcol): # If dict for this groupcol does not exist
                                    meta_data[n][0][gcol] = dict()

                                if not meta_data[n][0][gcol].get(group): # If key for this group does not exist
                                    meta_data[n][0][gcol][group] = (0, 0) # filled, total

                                isfilled = len(val) > 0
                                tmp = meta_data[n][0][gcol][group]
                                meta_data[n][0][gcol][group] = (tmp[0]+isfilled, tmp[1]+1) # filled, total
                        else:
                            meta_data[n][0] += 1

                # If ID column is specified, always record how many times an ID was encountered
                # (for --ignore-duplicates purposes)
                if args.id_main and not \
                        (id_name in (args.num_columns + args.summ_columns + args.cnt_columns)):
                    meta_data[id_name][1][parts[id_col]] = meta_data[id_name][1].get(parts[id_col], 0) + 1


    # Perform group aggregation
    if args.aggregate_map:

        aidx = -1
        for idx, aggfname in enumerate(args.aggregate_map["group_map"]):
            if aggfname is None:    continue
            else:   aidx += 1

            aggf = open(aggfname, 'r')

            aggpar = args.agg_parent_map["aggregate_map"][aidx]
            aggmems = args.agg_members_map["aggregate_map"][aidx]
            aggsep = args.agg_sep_map["aggregate_map"][aidx]

            agg_dict = prepare_aggregation_dict(aggf, aggpar, aggmems, aggsep)

            ref = args.group_map.get_order()[idx]
            gcol = args.group_map[ref[0]][ref[1]]
            col = args.__dict__[ref[0]][ref[1]]

            if col in args.fill_columns:
                dctpos = 0
            else:
                dctpos = 1

            new_dict = {}
            for group in meta_data[col][dctpos][gcol]:
                if group in agg_dict:
                    destgroup = agg_dict[group]
                else:
                    destgroup = group

                if col in args.fill_columns:
                    tmp_src = meta_data[col][dctpos][gcol][group]
                    tmp_dst = new_dict.get(destgroup, (0, 0))
                    new_dict[destgroup] =  (tmp_src[0]+tmp_dst[0], tmp_src[1]+tmp_dst[1])
                else:
                    new_dict[destgroup] = new_dict.get(destgroup, dict())

                    for k, v in meta_data[col][dctpos][gcol][group].items():
                        new_dict[destgroup][k] = new_dict[destgroup].get(k, 0) + v

            meta_data[col][dctpos][gcol] = new_dict


    # Sort by name if applicable
    if args.sort == "name":
        first = lambda x : x[0]
        # Create list of tuples corresponding to meta_data, but with its internal dict sorted (by value texts)
        tmp_data = [(k, [v[0], dict(sorted(v[1].items(), reverse=args.rev, key=first))] ) for k, v in meta_data.items()]
        # Sort the list of tuples itself (by name of column) and convert back to dict; replace meta_data
        meta_data = dict(sorted(tmp_data, reverse=args.rev, key=first))

    if not args.nohead:
        head = "stat\tcolumn\tvalue"
        if args.summ_columns or args.group_map:
            head += "\tvalue2"
            if args.group_map:
                head += "\tvalue3"

        print(head)

    # Lists of strings representing each column, one list for every stat type
    numstat = []
    fillstat = []
    cntstat = []
    maxstat = []
    summstat = []
    if args.addtotal: numstat.append( ("NUM\t-\t{1}", (None, num_found)) )

    # Verifies if, and by which columns, is current column grouped in current stat
    def check_grouping(colname, stat):
        if colname not in grouped_cols:
            return False, set()

        grouped = False
        by = set()

        for idx, gc in enumerate(args.group_map[stat]):
            subj_col = args.__dict__[stat][idx]
            if subj_col == colname:
                if gc is not None:
                    grouped = True

                by.add(gc)

        return grouped, by

    def num_evaluator(c):
        numstat.append( ("NUM\t{0}\t{1}", (c, len(meta_data[c][1]))) )

    def num_evaluator_grouped(c, grouped_by):
        sections = []
        for gc in grouped_by:
            if gc is None: # Special case - user requested both grouped AND ungrouped (this here) version
                val = 0
                firstgroup = list(meta_data[c][1].keys())[0] # Doesn't matter which group column we take
                for group, valdict in meta_data[c][1][firstgroup].items():
                    val += len(valdict)

                sections.append( ("NUM\t{0}\t{2}", (c, '\u0000', val)) ) # 2nd is to always get priority in sorting
                continue

            section = []
            for group in meta_data[c][1][gc].keys():
                val = len(meta_data[c][1][gc][group])
                section.append( ("GRD\t\tNUM\t{0}\t{1}", (group, val)) )

            # sort by 2nd format parameter (which is the value of NUM in a group)
            if args.sort == "value":
                section = sorted(section, reverse=args.rev, key=lambda x: x[1][1])
            # sort by 1st format parameter (which is the name of group)
            elif args.sort == "name":
                section = sorted(section, reverse=args.rev, key=lambda x: x[1][0])

            # Apply format
            section = [l[0].format(*l[1]) for l in section]

            # Append to sections
            sections.append( ("GRH\t{0}\t{1}\t(\n" + '\n'.join(section) +
                            "\nGRE\t\t\t)", (c, gc)) )

        # sort by 2nd format parameter (which is the name of group)
        if args.sort == "name":
            sections = sorted(sections, reverse=args.rev, key=lambda x: x[1][1])

        # Apply format
        sections = [l[0].format(*l[1]) for l in sections]

        numstat.append( ('\n'.join(sections), (None, 0)) )


    def max_evaluator(c):
        maxstat.append( ("MAX\t{0}\t{1}", (c, max([float(k) for k in meta_data[c][1].keys()]) )) )


    def max_evaluator_grouped(c, grouped_by):
        sections = []
        for gc in grouped_by:
            if gc is None: # Special case - user requested both grouped AND ungrouped (this here) version
                maxvals = []
                firstgroup = list(meta_data[c][1].keys())[0] # Doesn't matter which group column we take
                for group, valdict in meta_data[c][1][firstgroup].items():
                    maxvals.append(max(float(k) for k in valdict))

                sections.append( ("MAX\t{0}\t{2}", (c, '\u0000', max(maxvals))) ) # 2nd is to always get priority in sorting
                continue

            section = []
            for group in meta_data[c][1][gc].keys():
                val = max([float(k) for k in meta_data[c][1][gc][group]])
                section.append( ("GRD\t\tMAX\t{0}\t{1}", (group, val)) )

            # sort by 2nd format parameter (which is the value of MAX in a group)
            if args.sort == "value":
                section = sorted(section, reverse=args.rev, key=lambda x: x[1][1])
            # sort by 1st format parameter (which is the name of group)
            elif args.sort == "name":
                section = sorted(section, reverse=args.rev, key=lambda x: x[1][0])

            # Apply format
            section = [l[0].format(*l[1]) for l in section]

            # Append to sections
            sections.append( ("GRH\t{0}\t{1}\t(\n" + '\n'.join(section) +
                            "\nGRE\t\t\t)", (c, gc)) )

        # sort by 2nd format parameter (which is the name of group)
        if args.sort == "name":
            sections = sorted(sections, reverse=args.rev, key=lambda x: x[1][1])

        # Apply format
        sections = [l[0].format(*l[1]) for l in sections]

        maxstat.append( ('\n'.join(sections), (None, 0)) )


    for k in meta_data:
        #grouped = k in grouped_cols

        if k in args.num_columns:
            grouped_here, grouped_by = check_grouping(k, "num_columns")

            if grouped_here:
                num_evaluator_grouped(k, grouped_by)

            else:
                num_evaluator(k)

        if k in args.fill_columns:
            grouped_here, grouped_by = check_grouping(k, "fill_columns")

            if grouped_here:
                sections = []
                for gc in grouped_by:
                    if gc is None: # Special case - user requested both grouped AND ungrouped (this here) version
                        val = 0
                        firstgroup = list(meta_data[k][0].keys())[0] # Doesn't matter which group column we take
                        for group, v in meta_data[k][0][firstgroup].items():
                            val += v[0]

                        val = val / num_found * 100
                        sections.append( ("FIL\t{0}\t{2:.2f}%", (k, '\u0000', val)) ) # 2nd is to always get priority in sorting
                        continue

                    section = []
                    for group in meta_data[k][0][gc].keys():
                        val = meta_data[k][0][gc][group][0] / meta_data[k][0][gc][group][1] * 100
                        section.append( ("GRD\t\tFIL\t{0}\t{1:.2f}%", (group, val)) )

                    # sort by 2nd format parameter (which is the value of FIL in a group)
                    if args.sort == "value":
                        section = sorted(section, reverse=args.rev, key=lambda x: x[1][1])
                    # sort by 1st format parameter (which is the name of group)
                    elif args.sort == "name":
                        section = sorted(section, reverse=args.rev, key=lambda x: x[1][0])

                    # Apply format
                    section = [l[0].format(*l[1]) for l in section]

                    # Append to sections
                    sections.append( ("GRH\t{0}\t{1}\t(\n" + '\n'.join(section) +
                                    "\nGRE\t\t\t)", (k, gc)) )

                # sort by 2nd format parameter (which is the name of group)
                if args.sort == "name":
                    sections = sorted(sections, reverse=args.rev, key=lambda x: x[1][1])

                # Apply format
                sections = [l[0].format(*l[1]) for l in sections]

                fillstat.append( ('\n'.join(sections), (None, 0)) )

            else:
                fillstat.append( ("FIL\t{0}\t{1:.2f}%", (k, meta_data[k][0] / num_found * 100)) )

        if k in args.cnt_columns:
            grouped_here, grouped_by = check_grouping(k, "cnt_columns")

            if grouped_here:
                sections = []
                for gc in grouped_by:
                    if gc is None: # Special case - user requested both grouped AND ungrouped (this here) version
                        val = 0
                        firstgroup = list(meta_data[k][1].keys())[0] # Doesn't matter which group column we take
                        for group, valdict in meta_data[k][1][firstgroup].items():
                            val += sum(float(i)*num for i, num in valdict.items())

                        sections.append( ("CNT\t{0}\t{2}", (k, '\u0000', val)) ) # 2nd is to always get priority in sorting
                        continue

                    section = []
                    for group in meta_data[k][1][gc].keys():
                        val = sum(float(i)*num for i, num in meta_data[k][1][gc][group].items())
                        section.append( ("GRD\t\tCNT\t{0}\t{1}", (group, val)) )

                    # sort by 2nd format parameter (which is the value of CNT in a group)
                    if args.sort == "value":
                        section = sorted(section, reverse=args.rev, key=lambda x: x[1][1])
                    # sort by 1st format parameter (which is the name of group)
                    elif args.sort == "name":
                        section = sorted(section, reverse=args.rev, key=lambda x: x[1][0])

                    # Apply format
                    section = [l[0].format(*l[1]) for l in section]

                    # Append to sections
                    sections.append( ("GRH\t{0}\t{1}\t(\n" + '\n'.join(section) +
                                    "\nGRE\t\t\t)", (k, gc)) )

                # sort by 2nd format parameter (which is the name of group)
                if args.sort == "name":
                    sections = sorted(sections, reverse=args.rev, key=lambda x: x[1][1])

                # Apply format
                sections = [l[0].format(*l[1]) for l in sections]

                cntstat.append( ('\n'.join(sections), (None, 0)) )

            else:
                cntstat.append( ("CNT\t{0}\t{1}", (k, sum(float(i)*num for i, num in meta_data[k][1].items()))) )

        if k in args.max_columns:
            grouped_here, grouped_by = check_grouping(k, "max_columns")

            if grouped_here:
                max_evaluator_grouped(k, grouped_by)

            else:
                max_evaluator(k)

        if k in args.summ_columns:
            section = [] # list of data lines within one column's summary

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

    for stat in (numstat, fillstat, cntstat, maxstat, summstat):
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
