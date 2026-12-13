import sys
import os
import pathlib
import argparse

import table_join as tjoin

# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Multijoin for Table Join Tool",
                                        description="An utility for Table Join Tool, this program performs a join of MULTIPLE TSV data tables. Note: order of rows in not retained unless in positional join mode.")

    parser.add_argument("-t",
                        "--t",
                        "--tables",
                        type=pathlib.Path,
                        required=True,
                        nargs='*',
                        action='append',
                        help="Input TSV files with tables to join. Header lines with column names are required, unless in positional join.",
                        dest="t")

    parser.add_argument("-c",
                        "--c",
                        "--columns",
                        type=str,
                        required=False,
                        nargs='+',
                        action='append',
                        help="Columns in the tables, on which to join, in order corresponding to --tables. Only the 1st column is used in output table. If fewer are specified than number of tables, the values will be recycled in order, e.g. [a, b] for 6 tables becomes [a, b, a, b, a, b]",
                        dest="c")

    parser.add_argument("-p",
                        "--p",
                        "--positional",
                        action="store_true",
                        help="Instead of joining by values in select columns, join positionally (by line number). All tables must have equal number of rows.",
                        dest="pos")

    parser.add_argument("-o",
                        "--o",
                        "--outer",
                        action="store_true",
                        help="Instead of Inner Join, perform a Full Outer Join (include all rows from all tables, even if not matched). The missing columns will be filled with special value, as specified by '-N'.",
                        dest="outer")

    parser.add_argument("-N",
                        "--N",
                        "--null-value",
                        type=str,
                        default="NULL",
                        help="When used in conjunction with '-o', specifies the fill value for missing columns. Defaults to \"NULL\".",
                        dest="null")

    return parser

def main(args=None):
    parser = create_parser()
    args = parser.parse_args()

    args.t = [j for i in args.t for j in i]
    if args.c:
        args.c = [j for i in args.c for j in i]

    if len(args.t) < 2:
        raise ValueError("Too few files in argument --tables: Need at least 2 tables to join.")

    if not args.pos and not args.c:
        parser.print_help()
        raise ValueError("Argument -c is required, unless performing positional join (-p).")

    # Reuse column names if necessary
    if not args.pos:
        if len(args.t) > len(args.c):
            copies = len(args.t) // len(args.c)
            new_c = args.c * copies

            missing = len(args.t) - len(new_c)
            new_c = new_c + args.c[:missing]

            args.c = new_c


    tmp1 = pathlib.Path("./multijoin_tmp1.tsv")
    tmp2 = pathlib.Path("./multijoin_tmp2.tsv")

    try:
        open(tmp1, "x")
    except FileExistsError:
        raise FileExistsError(f"Error while creating temporary file \'{tmp1}\': File already exists. Multijoin cannot proceed safely.")
    try:
        open(tmp2, "x")
    except FileExistsError:
        if os.path.exists(tmp1):
            os.remove(tmp1)

        raise FileExistsError(f"Error while creating temporary file \'{tmp2}\': File already exists. Multijoin cannot proceed safely.")

    try:
        inf = args.t[0]
        if not args.pos:
            inc = args.c[0]
        else:
            inc = None

        outf = tmp1
        for idx, file in enumerate(args.t[1:]):
            subparser = tjoin.create_parser()

            if args.pos:
                # We don't need to add -N here, since outer join does not make sense together
                # with positional anyway
                arglist = ['-t1', str(inf.absolute()), '-t2', str(file.absolute()), '-p']
            else:
                arglist = ['-t1', str(inf.absolute()), '-t2', str(file.absolute()),
                            '-c1', inc, '-c2', args.c[idx], '-N', args.null]

            if args.outer:
                arglist.append('-o')

            subargs = subparser.parse_args(arglist)

            last = False
            if idx == len(args.t)-2:
                text_out = sys.stdout
                last = True
            else:
                text_out = open(outf, 'w')

            tjoin.main(args=subargs, out=text_out)

            if not last:
                text_out.close()

            if idx % 2 == 0:
                inf = tmp1
                outf = tmp2
            else:
                inf = tmp2
                outf = tmp1


        if os.path.exists(tmp1):
            os.remove(tmp1)
        if os.path.exists(tmp2):
            os.remove(tmp2)

    except Exception as e:
        if os.path.exists(tmp1):
            os.remove(tmp1)
        if os.path.exists(tmp2):
            os.remove(tmp2)

        raise e


if __name__ == "__main__":
    main()
