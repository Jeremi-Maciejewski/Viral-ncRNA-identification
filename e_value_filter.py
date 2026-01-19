import sys
#import math
import pathlib
import warnings
import argparse
#import matplotlib
#import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(prog="E-value filter",
                                    description="A tool for filtering TSV file by E-value.")

parser.add_argument("-i",
                    "--i",
                    "--in",
                    type=pathlib.Path,
                    required=True,
                    help="Name of an input TSV file. A header line with e-value column is required.",
                    dest="input")

parser.add_argument("-o",
                    "--o",
                    "--out",
                    type=pathlib.Path,
                    required=True,
                    help="Name of output TSV file.",
                    dest="output")

parser.add_argument("-T",
                    "--T",
                    "--threshold",
                    type=float,
                    required=True,
                    help="Threshold of E-value. Lines with E-value higher than this will be discarded.",
                    dest="thresh")

#parser.add_argument("-H",
#                    "--H",
#                    "--histogram",
#                    nargs="?",
#                    const=pathlib.Path("./e_val_histogram.png"),
#                    type=pathlib.Path,
#                    required=False,
#                    help="Generate a histogram of input file E-values. Optionally, this argument can be followed by a file name of the histogram.",
#                    dest="hist")

# Integrated histogram plotting is a discontinued idea,
# since matplotlib appears incapable of handling logarithmic x axis

# Draw a histogram of read length distribution.
#   read_lengths - numpy.ndarray of read lengths
#def e_val_histogram_matplotlib(evals):
#    maxv = math.ceil(math.log10(max(evals)))
#    minv = math.floor(math.log10(min(evals)))
#    bins = min( 40, (maxv - minv) * 2)
#
#    h=plt.hist(evals, bins=bins)
#    plt.close()
#
#    logticks = range(maxv, minv-1, -1)
#    ticks = [10**i for i in logticks]
#    if len(ticks) > 40:
#        ticks = ticks[:40]
#
#    ticks = ticks[::-1]
#
#    plt.figure(figsize=(24,13.5), dpi=80)
#
#    total = sum(evals)
#    h2 = [i/total for i in h[0]]
#    widths = ticks
#
#    plt.bar(h[1][:-1], h2, width=widths)
#
#    plt.xscale("log")
#
#    plt.xticks(ticks)
#
#    plt.xlabel("E-value")
#    plt.ylabel("Density")
#
#    plt.suptitle("Histogram of E-value distribution")

if __name__ == "__main__":
    args = parser.parse_args()

    infile = open(args.input, "r")
    outfile = open(args.output, "w")

#    if args.hist is not None:
#        evals = []

    discarded = 0
    total = 0
    eval_col = None
    for li, line in enumerate(infile):
        line = line.strip()

        if len(line) == 0:
            continue
        elif eval_col is None: # Header line
            outfile.write(line + '\n')

            fields = line.split("\t")

            for idx, field in enumerate(fields):
                if field.strip().lower() in ["e-val", "e-value", "e val", "e value"]:
                    eval_col = idx
                    break

        else:
            total += 1
            eval_str = line.split("\t")[eval_col].strip()

            try:
                eval = float(eval_str)
            except:
                warnings.warn(f"E-value of entry in line {li} could not be read! Entry will be discarded.")
                discarded += 1
                continue

#            if args.hist is not None:
#                evals.append(eval)

            if eval <= args.thresh:
                outfile.write(line + '\n')

            else:
                discarded += 1

    infile.close()
    outfile.close()

#    if args.hist is not None:
#        e_val_histogram(evals)
#        plt.savefig(args.hist)

    print(f"\nSuccessfully read {total:,} entries.")
    print(f"{total-discarded:,} ({(total-discarded)/total*100:.2f}%) entries were kept.")
    print(f"{discarded:,} ({discarded/total*100:.2f}%) entries were discarded.")
    print(f"\nOutput written to '{str(args.output)}'.")

#    if args.hist is not None:
#        print(f"\nE-value histogram saved as '{args.hist}'.")
