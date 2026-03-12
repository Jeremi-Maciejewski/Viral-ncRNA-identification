import sys
import pathlib
import argparse

# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Table join tool",
                                        description="This program operates on TSV files, to perform an inner join of 2 data tables. Note: order of rows in not retained.")

    parser.add_argument("-t1",
                        "--t1",
                        "--table1",
                        type=pathlib.Path,
                        required=True,
                        help="Input TSV file with the 1st table to join. A header line with column names is required.",
                        dest="t1")

    parser.add_argument("-t2",
                        "--t2",
                        "--table2",
                        type=pathlib.Path,
                        required=True,
                        help="Input TSV file with the 1st table to join. A header line with column names is required.",
                        dest="t2")

    parser.add_argument("-c1",
                        "--c1",
                        "--on-column1",
                        type=str,
                        required=True,
                        help="Column in the 1st table, on which to join. This column is used in output table.",
                        dest="c1")

    parser.add_argument("-c2",
                        "--c2",
                        "--on-column2",
                        type=str,
                        required=True,
                        help="Column in the 2nd table, on which to join. This column is replaced by -c1 in output table!",
                        dest="c2")

    return parser


def read_header(fileobj):
    pos = fileobj.tell()
    fileobj.seek(0)

    columns = []

    for line in fileobj:
        line = line.strip()
        if len(line) == 0: continue
        else: # assume that 1st line of content is the header
            parts = line.split('\t')
            columns = [p.lower() for p in parts]
            break

    fileobj.seek(pos)

    return columns


# Iterate over a TSV file and for a column with specified index,
# create a dictionary of values and seek()-able positions of lines,
# in which these values appear.
# Arguments:
#   fileobj - A textual TSV file object, as obtained through e.g. open() - generally io.TextIOBase or its subclasses
#   colidx - index (number) of column for which to gather value-positions pairs (int)
#   skip_header - if True, the 1st non-empty line is skipped, as if a header. (bool) (default: False)
#
#  returns: A dict of value (str) : positions (list of ints) pairs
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


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    tf1 = open(args.t1, 'r')
    tf2 = open(args.t2, 'r')
    out = sys.stdout

    cols1 = read_header(tf1)
    cols2 = read_header(tf2)

    id1 = cols1.index(args.c1.lower())
    id2 = cols2.index(args.c2.lower())

    id_value_pos = get_values_pos(tf1, id1, skip_header=True)

    # Write header line.
    # First, columns from t1, then from t2, excluding the id2 column (it is identical to id1)
    out.write("\t".join(cols1 + cols2[:id2] + cols2[id2+1:]) + '\n')

    got_header = False
    for line in tf2:
        line = line.strip()

        if len(line) == 0: continue
        elif not got_header:
            got_header = True
        else:
            parts2 = line.split('\t')
            val = parts2[id2]

            # For every match between table1 and table 2, write a joined line
            if val in id_value_pos:
                for pos in id_value_pos[val]:
                    tf1.seek(pos)
                    parts1 = tf1.readline().strip().split('\t')

                    try:
                        out.write( "\t".join(parts1+parts2[:id2]+parts2[id2+1:]) + '\n')
                    except BrokenPipeError: # Output was piped to another program, which already terminated
                        sys.exit(0)

    tf1.close()
    tf2.close()
