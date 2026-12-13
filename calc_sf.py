import sys
import pathlib
import argparse
import warnings
import numpy as np
import scipy


# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Survival function calculator",
                                        description="Tool for calculating survival function from binomial probability mass function defined by parameters found in a TSV file. Precisely, for '-n' random events with probability of success '-p', this program calculates the probability of achieving more than '-k' successes. Each row in the input table represents a separate experiment and will correspond to exactly one row (one probability value) in the output. For details on calculation see the scipy.stats.binom.sf() function from package scipy.")

    parser.add_argument("-i",
                        "--i",
                        "--input",
                        type=pathlib.Path,
                        required=True,
                        help="Name of an input TSV file with the necessary input parameters. A header line with column names is required.",
                        dest="input")

#    parser.add_argument("-c",
#                        "--c",
#                        "--id-col",
#                        type=str,
#                        required=True,
#                        help="Name of column in the input file, where IDs unique to each row are found.",
#                        dest="id")

    parser.add_argument("-k",
                        "--k",
                        "--successes-col",
                        type=str,
                        required=True,
                        help="Name of column in the input file, which defines the k parameter, that is, minimal number of successes.",
                        dest="k")

    parser.add_argument("-n",
                        "--n",
                        "--attempts-col",
                        type=str,
                        required=True,
                        help="Name of column in the input file, which defines the n parameter, that is, number of random attempts to be considered.",
                        dest="n")

    parser.add_argument("-p",
                        "--p",
                        "--probability-col",
                        type=str,
                        required=True,
                        help="Name of column in the input file, which defines the p parameter, that is, probability of a random event (single attempt) resulting in a success. Must be a column of probabilities in the range [0,1], unless '-P' was specified (in which case, it is in percents, that is in range [0,100]).",
                        dest="p")

    parser.add_argument("-P",
                        "--P",
                        "--in-percents",
                        action="store_true",
                        help="If set, warns the program that the values in '-p' are percents rather than raw probability.",
                        dest="percents")

    parser.add_argument("-E",
                        "--E",
                        "--greater-or-equal",
                        action="store_true",
                        help="If set, rather than calculating probability of number of successes larger than '-k', probability of number of successes larger OR EQUAL to '-k' will be calculated.",
                        dest="equal")

    parser.add_argument("-L",
                        "--L",
                        "--lower-or-equal",
                        action="store_true",
                        help="If set, Cumulative Distribution Function, i.e. probability of number of successes SMALLER or equal to '-k' will also be calculated. This value is added as a 2nd column in the output table.",
                        dest="cdf")

    return parser


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    infile = open(args.input, 'r')
    k_col = None
    n_col = None
    p_col = None
    toobigwarn = 0
    for lidx, line in enumerate(infile):
        line = line.strip('\n')

        toprint = None
        if len(line) == 0:
            toprint = ""
        elif p_col is None: # Column indexes are not yet known, next line should be the header
            parts = line.split('\t')
            header = [p.strip() for p in parts] # As a failsafe, trailing whitespaces are stripped from column names

            try:
                k_col = header.index(args.k.strip())
                n_col = header.index(args.n.strip())
                p_col = header.index(args.p.strip())
            except ValueError:
                raise ValueError(f"One of the required columns ('-k', '-n' or '-p') is missing from header line of the input file \"{args.input}\"!")

            # Print out the header
            toprint = "survival_probability"

            if args.cdf:
                toprint += "\tcumulative_distribution_function"

        else:
            parts = line.split('\t')

            try:
                k, n, p = int(parts[k_col]), int(parts[n_col]), parts[p_col]
                if args.percents:
                    p = float(p.rstrip('%')) / 100
                else:
                    p = float(p)

            except ValueError:
                if parts[p_col][-1] == '%':
                    raise ValueError(f"The value '-p' in line {lidx+1} appears to be a percent rather than raw number. Did you forget to specify '-P'?")
                else:
                    raise ValueError(f"One of values in line {lidx+1} is of invalid type! Expected types are: k - integral number (int), n - integral number (int), p - number (float).")

            except IndexError:
                raise IndexError(f"Line {lidx+1} is too short! (contains fewer values than the header)")

            # If calculating probability of larger OR EQUAL, just, well, decrease k by 1...
            k_final = k
            if args.equal:
                k_final = k - 1

            prob = scipy.stats.binom.sf(k_final, n, p)

            if np.isnan(prob):
                if p > 1:
                    if not toobigwarn:
                        warnings.warn(f"Value '-p' in line {lidx+1} is greater than 1. NaN ('nan') has been produced. Did you forget to specify '-P'?")

                    toobigwarn += 1

            toprint = str(prob)

            if args.cdf: # Also add cdf
                prob2 = scipy.stats.binom.cdf(k, n, p)
                toprint += '\t' + str(prob2)

        if toprint is not None:
            try:
                print(toprint)
            except BrokenPipeError:
                sys.exit(0)

    infile.close()

    if toobigwarn:
        warnings.warn(f"A total of at least {toobigwarn} NaNs ('nan') were produced as a consequence of '-p' values exceeding 1. Did you forget to specify '-P'?")
