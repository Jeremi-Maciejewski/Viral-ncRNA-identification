import sys
import pathlib
import io
import argparse
import re

import overlap_join as oj


# misc_RNA not included since apparently there are people who annotate entire RNA-virus genome
# as a single such entry
ncrna_keys = ["tRNA", "ncRNA", "tmRNA", "rRNA"]


def create_parser():
    parser = argparse.ArgumentParser("GenBank ncRNA coverage counter",
                                        description="A script computing ncRNA coverage of a genome based on a GenBank file. Outputs coverage percent.")

    parser.add_argument("-f",
                        "--f",
                        "--file",
                        type=pathlib.Path,
                        required=True,
                        help="Path to the input GenBank file.",
                        dest="file")

    parser.add_argument("-l",
                        "--l",
                        "--raw-length",
                        action="store_true",
                        help="Instead of calculating coverage, print out summarical total length of ncRNA fragments in genome. Note that this is not a simple sum of feature lengths - it already accounts for overlapping sequences.",
                        dest="rawlength")

    parser.add_argument("-n",
                        "--n",
                        "--num-only",
                        action="store_true",
                        help="Instead of calculating coverage, simply print out number of found ncRNA genes and exit.",
                        dest="justnum")

    parser.add_argument("--no-percent-sign",
                        action="store_true",
                        help="Disables appending of percent sign after the result (the result will still be in percents, just without the sign)",
                        dest="noperc")

    return parser


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    f = open(args.file, 'r')

    lth = 0
    ncrna_features = 0
    features = False
    sections = []
    for line in f:
        line = line.rstrip('\n')

        if not line: continue

        parts = line.split()
        #parts = re.split(r"\s+", line)

        if not features:
            if line.startswith("LOCUS"):
                lth = int(parts[2].rstrip("bp"))

            elif line.startswith("FEATURES"):
                features = True

        elif line.startswith(parts[0]): # Line does not begin with indent
            features = False
            break

        elif parts[0] in ncrna_keys:
            if args.justnum:
                ncrna_features += 1
            else:
                seqrange = parts[1]
                rangeparts = re.findall(r"[0-9<>]+\.\.[0-9<>]+", seqrange)

                for section in rangeparts:
                    start, end = (p.strip("<>") for p in section.split(".."))
                    sections.append( (int(start), int(end)) )

#        elif re.search(r"^\s\s+[^\s]*RNA[^\s]*\s\s+", line, flags=re.IGNORECASE) is not None:
#        elif re.search(r"RNA", line, flags=re.IGNORECASE) is not None:
#            print(line, end='')

    if args.justnum:
        try:
            print(ncrna_features)
        except BrokenPipeError:
            pass
        sys.exit(0)

    dummy_file = io.StringIO()
    for section in sections:
        dummy_file.write(f"{section[0]}\t{section[1]}\n")

    dummy_file.seek(0)

    joined = oj.join_sections_from_file(dummy_file, 0, 1)

    ncrnalen = 0
    if joined:
        for section in joined[None]:
            ncrnalen += int(abs(section[1] - section[0]))

    if args.rawlength:
        try:
            print(ncrnalen)
        except BrokenPipeError:
            pass
        sys.exit(0)

    else:
        if lth == 0 and ncrnalen > 0:
            raise ValueError(f"Got genome length 0! The input GenBank file {args.file} does not have a valid LOCUS field or its sequence length parameter is invalid.")

        if args.noperc: suffix = ''
        else:   suffix = '%'

        perc = f"{ncrnalen/lth*100:.4f}".rstrip('0').rstrip('.')

        try:
            print(perc + suffix)
        except BrokenPipeError:
            pass
