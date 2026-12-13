import sys
import shutil
import pathlib
import argparse
import warnings

# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Table reordering tool",
                                        description="A tool for changing the order of columns in a TSV table. Order of rows is retained.")

    parser.add_argument("-i",
                        "--i",
                        "--input",
                        type=pathlib.Path,
                        required=True,
                        help="Name of an input TSV file to reorder.",
                        dest="input")

    parser.add_argument("-o",
                        "--o",
                        "--order",
                        type=str,
                        required=False,
                        help="String specifying the order of columns, consisting of column numbers (first column has number 1) separated by spaces or commas. If some column numbers are missing, they are assumed to be appended at the end, in current order. Mutually exclusive with '-r'.",
                        dest="order")

    parser.add_argument("-r",
                        "--r",
                        "--reverse",
                        action="store_true",
                        help="Simply inverts the order of columns. Mutually exclusive with '-o'.",
                        dest="rev")

    parser.add_argument("-O",
                        "--O",
                        "--omit-missing",
                        action="store_true",
                        help="If specified alongside '-o', columns not specified in '-o' will not be appended, resulting in their removal from the table.",
                        dest="omit")

    return parser


if __name__ == "__main__":
    o_r_exclusivity = "Arguments '-o' and '-r' are mutually exclusive - you can only use one!"
    too_few_lines = "Column number {0} requested, but line {1} in input file \"{2}\" only has {3} columns!"

    no_order_warn = "No column order was specified, returning the file unchanged!"


    parser = create_parser()
    args = parser.parse_args()

    if args.rev and args.order:
        o_r_exclusivity_error = ValueError(o_r_exclusivity)

        raise o_r_exclusivity_error
    elif not (args.rev or args.order):
        warnings.warn(no_order_warn)

        with open(args.input, 'r') as f:
            try:
                shutil.copyfileobj(f, sys.stdout)
            except BrokenPipeError:
                pass
            sys.exit()


    if args.order:
        colidxs = [int(j.strip())-1 for i in args.order.split(' ') for j in i.split(',')]

        if not args.omit:
            maxi = max(colidxs)

            for i in range(0, maxi+1):
                if i not in colidxs:
                    colidxs.append(i)
    else:
        colidxs = []


    file = open(args.input, 'r')
    for li, line in enumerate(file):
        line = line.rstrip('\n')
        if not line: continue

        parts = line.split('\t')
        if args.rev and not colidxs:
            last = len(parts) - 1
            colidxs = list(range(last, -1, -1))

        elif not args.omit and len(parts) > len(colidxs):
            colidxs += list(range(len(colidxs), len(parts)))

        try:
            parts_reordered = [parts[i] for i in colidxs]
        except IndexError:
            contentl = len(parts)
            maxoffender = max(colidxs) + 1
            linenum = li + 1

            errordata = (maxoffender, linenum, args.input, contentl)
            too_few_lines_error = ValueError(too_few_lines.format(*errordata))

            raise too_few_lines_error

        try:
            print('\t'.join(parts_reordered))
        except BrokenPipeError:
            sys.exit()


    file.close()
