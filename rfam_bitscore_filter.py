import sys
import pathlib
import argparse
import warnings

parser = argparse.ArgumentParser(prog="Bit score filter for Infernal",
                                    description="A tool for filtering a .TSV file of RNA family matches by bit score cutoff specified in corresponding Rfam database entry.")

parser.add_argument("-i",
                    "--i",
                    "--in",
                    type=pathlib.Path,
                    required=True,
                    help="Name of an input TSV file to be filtered. A header line with column names is required.",
                    dest="input")

parser.add_argument("-o",
                    "--o",
                    "--out",
                    type=pathlib.Path,
                    required=True,
                    help="Name of output, filtered .TSV file.",
                    dest="out")

parser.add_argument("-d",
                    "--d",
                    "--database",
                    type=pathlib.Path,
                    required=True,
                    help="Name of file with Rfam database. (generally a .cm)",
                    dest="db")

parser.add_argument("-c",
                    "--c",
                    "--accession-column",
                    type=str,
                    required=True,
                    help="Name of column in the .TSV file where Rfam accessions are found.",
                    dest="acc_col")

parser.add_argument("-C",
                    "--C",
                    "--score-column",
                    type=str,
                    required=True,
                    help="Name of column in the .TSV file where bit scores are found.",
                    dest="score_col")


if __name__ == "__main__":
    args = parser.parse_args()

    infile = open(args.input, 'r')
    outfile = open(args.out, 'w')
    dbfile = open(args.db, 'r')

    thresholds = dict()
    acc = None
    for line in dbfile:
        parts = [p.strip() for p in line.split() if len(p.strip()) > 0]

        if parts[0].upper() == "ACC":
            acc = " ".join(parts[1:])
        elif parts[0].upper() == "GA":
            try:
                thresholds[acc] = float("".join(parts[1:]))
            except ValueError:
                pass

    dbfile.close()


    acc_col = None
    score_col = None
    invalid = []
    num = 0
    passing = 0
    for line in infile:
        line = line.strip()

        if len(line) == 0:
            continue
        elif acc_col is None:
            parts = line.split('\t')
            header = [p.strip().lower() for p in parts]

            try:
                acc_col = header.index(args.acc_col.lower())
            except ValueError:
                print(f"Error: Specified ID column (\'{args.acc_col}\') could not be found in the header of file \'{args.input}\'! Aborting...")
                sys.exit(1)

            try:
                score_col = header.index(args.score_col.lower())
            except ValueError:
                print(f"Error: Specified ID column (\'{args.score_col}\') could not be found in the header of file \'{args.input}\'! Aborting...")
                sys.exit(1)

            outfile.write(line + '\n')

        else:
            num += 1
            parts = line.split('\t')

            acc = parts[acc_col]
            if acc in invalid: continue

            try:
                score = float(parts[score_col])
            except ValueError:
                warnings.warn(f"Encountered a non-numeric value in row {num+1}, column \'{args.score_col}\'. This row will be filtered out.")

            thr = thresholds.get(acc, None)

            if thr is None:
                warnings.warn(f"Accession \'{acc}\' does not exist in database \'{args.db}\'. Rows referring to this accession will be filtered out.")
            elif score >= thr:
                passing += 1
                outfile.write(line + '\n')

    infile.close()
    outfile.close()

    print(f"\nSuccessfully read {num:,} entries.")
    print(f"{passing:,} ({passing/num*100:.2f}%) entries were kept.")
    print(f"{num - passing:,} ({(num - passing)/num*100:.2f}%) entries were discarded.")
    print(f"\nOutput written to \'{str(args.out)}\'.")
