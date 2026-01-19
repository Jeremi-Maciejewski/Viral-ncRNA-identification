import sys
import pathlib
import argparse
import warnings

parser = argparse.ArgumentParser(prog="Metadata statistics gatherer",
                                    description="A tool for fetching statistics about metadata matching set of IDs.")

parser.add_argument("-i",
                    "--i",
                    "--in",
                    type=pathlib.Path,
                    required=True,
                    help="Name of an input TSV file with IDs. A header line with column names is required.",
                    dest="input")

parser.add_argument("-m",
                    "--m",
                    "--meta",
                    type=pathlib.Path,
                    required=True,
                    help="Name of an input TSV file with metadata. A header line with column names is required.",
                    dest="meta")

parser.add_argument("-c",
                    "--c",
                    "--id-column",
                    type=str,
                    required=True,
                    help="Name of column in the ID file where IDs are found.",
                    dest="id_id")

parser.add_argument("-C",
                    "--C",
                    "--id-column-meta",
                    type=str,
                    required=True,
                    help="Name of column in the metadata file where IDs for matching are found.",
                    dest="id_meta")

parser.add_argument("-n",
                    "--n",
                    "--numberof-column",
                    type=str,
                    nargs='+',
                    default=list(),
                    help="Name of column in metadata file, for which number of distinct values should be gathered. Multiple can be specified.",
                    dest="num_columns")

parser.add_argument("-f",
                    "--f",
                    "--fill-column",
                    type=str,
                    nargs='+',
                    default=list(),
                    help="Name of column in metadata file, for which percent of filled (non-empty) cells should be calculated. Multiple can be specified.",
                    dest="fill_columns")


if __name__ == "__main__":
    args = parser.parse_args()

    if len(args.num_columns) + len(args.fill_columns) == 0:
        parser.print_help()
        print("Error: No columns to fetch data for were specified. You must specify at least one of: -n -f")
        sys.exit(1)

    args.num_columns = [c.lower() for c in args.num_columns]
    args.fill_columns = [c.lower() for c in args.fill_columns]

    infile = open(args.input, 'r')
    metafile = open(args.meta, 'r')

    ids = set()
    id_col = None
    for line in infile:
        line = line.strip()

        if len(line) == 0:
            continue
        elif id_col == None:
            parts = line.split('\t')
            header = [p.strip().lower() for p in parts]

            try:
                id_col = header.index(args.id_id.lower())
            except ValueError:
                print(f"Error: Specified ID column (\'{args.id_id}\') could not be found in the header of ID file \'{args.input}\'! Aborting...")
                sys.exit(1)

        else:
            parts = line.split('\t')

            ids.add(parts[id_col])

    infile.close()

    all_cols = {n : None for n in args.num_columns + args.fill_columns}

    id_col = None
    num_found = 0
    meta_data = {}
    for line in metafile:
        line = line.strip()

        if len(line) == 0:
            continue
        elif id_col == None:
            parts = line.split('\t')
            header = [p.strip().lower() for p in parts]

            try:
                id_col = header.index(args.id_meta.lower())
            except ValueError:
                print(f"Error: Specified ID column (\'{args.id_meta}\') could not be found in the header of metadata file \'{args.meta}\'! Aborting...")

            for cname in all_cols.keys():
                try:
                    all_cols[cname] = header.index(cname)
                except ValueError:
                    warnings.warn(f"Column \'{cname}\' could not be found in the header of metadata file \'{args.meta}\' - stats for this column will not be generated.")

            all_cols = {k : v for k, v in all_cols.items() if v is not None}
            meta_data = {k : {"!STAT_filled" : 0} for k in all_cols.keys()}

        else:
            parts = line.split('\t')

            if parts[id_col] in ids:
                num_found += 1

                for n, pos in all_cols.items():
                    val = parts[pos].strip()

                    if len(val) == 0: continue

                    if n in args.num_columns:
                        meta_data[n][val] = meta_data[n].get(val, 0) + 1

                    if n in args.fill_columns:
                        meta_data[n]["!STAT_filled"] += 1


    print("stat\tcolumn\tvalue")
    numstat = f"NUM\t{args.id_meta}\t{num_found}\n"
    fillstat = ""
    for k, d in meta_data.items():
        if k in args.num_columns:
            numstat += f"NUM\t{k}\t{len(d)}\n"

        if k in args.fill_columns:
            fillstat += f"FIL\t{k}\t{d['!STAT_filled'] / num_found * 100:.2f}%\n"

    print(numstat, end='')
    print(fillstat)
