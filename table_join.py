import sys
import pathlib
import argparse

# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Table Join Tool",
                                        description="This program operates on TSV files, to perform an inner join of 2 data tables. Note: order of rows in not retained.")

    parser.add_argument("-t1",
                        "--t1",
                        "--table1",
                        type=pathlib.Path,
                        required=True,
                        help="Input TSV file with the 1st table to join. A header line with column names is required, unless in positional join.",
                        dest="t1")

    parser.add_argument("-t2",
                        "--t2",
                        "--table2",
                        type=pathlib.Path,
                        required=True,
                        help="Input TSV file with the 1st table to join. A header line with column names is required, unless in positional join.",
                        dest="t2")

    parser.add_argument("-c1",
                        "--c1",
                        "--on-column1",
                        type=str,
                        required=False,
                        help="Column in the 1st table, on which to join. This column is used in output table.",
                        dest="c1")

    parser.add_argument("-c2",
                        "--c2",
                        "--on-column2",
                        type=str,
                        required=False,
                        help="Column in the 2nd table, on which to join. This column is replaced by -c1 in output table!",
                        dest="c2")

    parser.add_argument("-p",
                        "--p",
                        "--positional",
                        action="store_true",
                        help="Instead of joining by values in select columns, join positionally (by line number). Tables must have equal number of rows.",
                        dest="pos")

    parser.add_argument("-o",
                        "--o",
                        "--outer",
                        action="store_true",
                        help="Instead of Inner Join, perform a Full Outer Join (include all rows from both tables, even if not matched). The missing columns will be filled with special value, as specified by '-N'.",
                        dest="outer")

    parser.add_argument("-N",
                        "--N",
                        "--null-value",
                        type=str,
                        default="NULL",
                        help="When used in conjunction with '-o', specifies the fill value for missing columns. Defaults to \"NULL\".",
                        dest="null")

    return parser


def read_header(fileobj):
    pos = fileobj.tell()
    fileobj.seek(0)

    columns = []

    parts = []
    columns = []
    for line in fileobj:
        line = line.strip()
        if len(line) == 0: continue
        else: # assume that 1st line of content is the header
            parts = line.split('\t')
            columns = [p.lower() for p in parts]
            break

    fileobj.seek(pos)

    return (columns, parts)


# Iterate over a TSV file and for a column with specified index,
# create a dictionary of values and seek()-able positions of lines,
# in which these values appear.
# Arguments:
#   fileobj - A textual TSV file object, as obtained through e.g. open() - generally io.TextIOBase or its subclasses
#   colidx - index (number) of column for which to gather value-positions pairs (int)
#   skip_header - if True, the 1st non-empty line is skipped, as if a header. (bool) (default: False)
#
# returns: A dict of value (str) : positions (list of ints) pairs
def get_values_pos(fileobj, colidx, skip_header=False):
    pos = fileobj.tell()
    fileobj.seek(0)

    valdict = {}
    offset = 0 # This is faster than iter() + .tell()
    got_header = False
    for idx, line in enumerate(fileobj):
        lth = len(line)
        line = line.strip()

        if len(line) == 0:
            pass
        elif skip_header and not got_header: # assume that 1st line of content is the header
            got_header = True
        else:
            val = line.split('\t')[colidx]
            valdict[val] = valdict.get(val, []) + [offset]

        offset += lth

    fileobj.seek(pos)
    return valdict


# Get list of seek()-able offset positions for starts of
# rows (non-empty lines) in a file.
# Arguments:
#   fileobj - A textual file object, as obtained through e.g. open() - generally io.TextIOBase or its subclasses
#
# returns: A list of ints (file offsets)
def get_row_start_pos(fileobj):
    pos = fileobj.tell()
    fileobj.seek(0)

    poslst = []
    offset = 0 # This is faster than iter() + .tell()
    for idx, line in enumerate(fileobj):
        lth = len(line)
        line = line.strip()

        if len(line) == 0:
            pass
        else:
            poslst.append(offset)

        offset += lth

    fileobj.seek(pos)
    return poslst

def main(args=None, out=None):
    if args is None:
        parser = create_parser()
        args = parser.parse_args()

    if not args.pos and not (args.c1 and args.c2):
        parser.print_help()
        raise ValueError("Arguments -c1 and -c2 are required, unless performing positional join (-p).")

    if args.pos and args.outer:
        raise ValueError("Positional and outer joins are mutually exclusive! You can only choose one of '-p', '-o'.")

    tf1 = open(args.t1, 'r')
    tf2 = open(args.t2, 'r')

    if out is None:
        out = sys.stdout

    if not (tf1.seekable() and tf2.seekable()):
        tf1.close()
        tf2.close()
        raise ValueError("One of input tables is not a normal file and does not support necessary operations (seeking).")


    if not args.pos:
        cols1, colnames1 = read_header(tf1)
        cols2, colnames2 = read_header(tf2)

        if not cols1:
            tf1.close()
            tf2.close()
            raise ValueError(f"File {args.t1} appears to be empty!")
        if not cols2:
            tf1.close()
            tf2.close()
            raise ValueError(f"File {args.t2} appears to be empty!")

        id1 = cols1.index(args.c1.lower())
        id2 = cols2.index(args.c2.lower())

        id_value_pos = get_values_pos(tf1, id1, skip_header=True)

        # In case we're performing an outer join, we'll need to remember which rows were used
        id_value_pos = {k : [v, False] for k, v in id_value_pos.items()}

        # Write header line.
        # First, columns from t1, then from t2, excluding the id2 column (it is identical to id1)
        out.write("\t".join(colnames1 + colnames2[:id2] + colnames2[id2+1:]) + '\n')

    else:
        row_start_pos = get_row_start_pos(tf1)


    got_header = False
    ridx = 0
    for line in tf2:
        line = line.strip()

        if len(line) == 0: continue
        elif not args.pos and not got_header: # skip header, unless positional join
            got_header = True
        else:
            if not args.pos:
                parts2 = line.split('\t')
                val = parts2[id2]

                # For every match between table1 and table 2, write a joined line
                if val in id_value_pos:
                    id_value_pos[val][1] = True # Also remember that this value has been included already

                    for pos in id_value_pos[val][0]:
                        tf1.seek(pos)
                        parts1 = tf1.readline().strip().split('\t')

                        try:
                            out.write( "\t".join(parts1+parts2[:id2]+parts2[id2+1:]) + '\n')
                        except BrokenPipeError: # Output was piped to another program, which already terminated
                            tf1.close()
                            tf2.close()
                            sys.exit(0)
                elif args.outer: # In case of outer join, we write the line out either way
                    try:
                        out.write( "\t".join([args.null]*id1 +\
                                                [parts2[id2]] +\
                                                [args.null]*(len(cols1)-id1-1) +\
                                                parts2[:id2] +\
                                                parts2[id2+1:]) + '\n')
                    except BrokenPipeError: # Output was piped to another program, which already terminated
                        tf1.close()
                        tf2.close()
                        sys.exit(0)

            else:
                if ridx >= len(row_start_pos):
                    tf1.close()
                    tf2.close()
                    raise ValueError("Number of rows in tables is different, this is not permitted in positional join. The output table had been written, but excess lines from one of the input tables were skipped.")

                try:
                    tf1.seek(row_start_pos[ridx])
                    line1 = tf1.readline().strip()
                    out.write(line1 + '\t' + line + '\n')
                except BrokenPipeError: # Output was piped to another program, which already terminated
                    tf1.close()
                    tf2.close()
                    sys.exit(0)

            ridx += 1

    # In case of outer join, we now need to write out all rows from 1st file,
    # which were not included so far
    if args.outer:
        for val in id_value_pos:
            if not id_value_pos[val][1]:
                for pos in id_value_pos[val][0]:
                    tf1.seek(pos)
                    parts1 = tf1.readline().strip().split('\t')

                    try:
                        out.write( "\t".join( parts1+[args.null]*(len(cols2)-1) ) + '\n')
                    except BrokenPipeError: # Output was piped to another program, which already terminated
                        tf1.close()
                        tf2.close()
                        sys.exit(0)

    tf1.close()
    tf2.close()

    if args.pos and ridx < len(row_start_pos):
        raise ValueError("Number of rows in tables is different, this is not permitted in positional join. The output table had been written, but excess lines from one of the input tables were skipped.")


if __name__ == "__main__":
    main()
