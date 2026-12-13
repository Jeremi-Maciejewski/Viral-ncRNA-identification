import sys
import os
import pathlib
import argparse
import subprocess
import warnings

from io import TextIOBase


# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="Protein counting tool",
                                        description='''Tool for counting protein products known to be encoded by multiple species.
Protein products are counted within .faa (aminoacid sequence FASTA) files containing products of specific isolate and then assigned to species based on supplied table.
If multiple isolates are mapped to one species, the highest protein number within single isolate will be chosen.''')

    parser.add_argument("-f",
                        "--f",
                        "--faa-folder",
                        type=pathlib.Path,
                        required=True,
                        help="Name of directory containing .faa (aminoacid sequence FASTA) files named by isolate ID (as listed in '-i').",
                        dest="faa")

    parser.add_argument("-m",
                        "--m",
                        "--species-mapping",
                        type=pathlib.Path,
                        help="Name of a .TSV file mapping isolate IDs from .faa directory to species names. Columns '-i' and '' are required. Header line is required.",
                        dest="meta")

    parser.add_argument("-i",
                        "--i",
                        "--isolate-id",
                        type=str,
                        required=True,
                        help="Name of a column in '-m' containing isolate IDs. These should correspond to file names in '-f'.",
                        dest="ids")

    parser.add_argument("-s",
                        "--s",
                        "--species",
                        type=str,
                        required=True,
                        help="Name of a column in '-m' containing species names. These will appear in output.",
                        dest="species")

    parser.add_argument("-I",
                        "--I",
                        "--output-isolates",
                        action="store_true",
                        help="Is specified, instead of matching isolates to species names and displaying those, simply outputs isolate IDs.",
                        dest="isolates")

    return parser


def dict_from_tsv(fileobj : TextIOBase, keycolname : str, valcolname : str):
    dct = {}
    keycol = None
    valcol = None
    for line in fileobj:
        line = line.rstrip()

        if not line: continue
        if keycol is None: # First, header line
            parts = line.split('\t')
            parts = [p.lower() for p in parts]

            try:
                keycol = parts.index(keycolname.lower())
            except ValueError:
                raise ValueError(f"Column '{keycolname}' could not be found in header of the TSV file!")

            try:
                valcol = parts.index(valcolname.lower())
            except ValueError:
                raise ValueError(f"Column '{valcolname}' could not be found in header of the TSV file!")

        else:
            parts = line.split('\t')

            dct[parts[keycol]] = parts[valcol]


    return dct


def list_files_in_dir(directory : pathlib.Path):
    files = []
    for f in directory.iterdir():
        if f.is_file():
            files.append(f)

    return files


def seq_count_FASTA(fileobj : TextIOBase):
    protcount = 0
    for line in fobj:
        if line.strip()[0] == '>':
            protcount += 1

    return protcount


def print_pipe(*args):
    try:
        print(*args)
    except BrokenPipeError:
        sys.exit()


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    if not args.meta:
        if not args.isolates:
            raise ValueError("File '-m' is required, unless using '-I'!")
    else:
        if not os.path.isfile(args.meta):
            raise ValueError(f"Mapping file '{args.meta}' does not exist or is not a regular file! Argument '-m' should be a path to .TSV file.")

        m = open(args.meta, 'r')
        mapping = dict_from_tsv(m, args.ids, args.species)
        m.close()


    if not os.path.isdir(args.faa):
        raise ValueError(f"Directory '{args.faa}' does not exist or is not a directory! Argument '-f' should be a path to directory with .faa files.")
    files = list_files_in_dir(args.faa)

    protcounts = {}
    unmpd = 0
    for file in files:
        name = file.stem

        if not args.isolates:
            try:
                species = mapping[name]
            except KeyError:
                species = "UNMAPPED"
                unmpd += 1
        else:
            species = name

        fobj = open(file, 'r')
        protcount = seq_count_FASTA(fobj)
        fobj.close()

        protcounts[species] = max(protcounts.get(species, 0), protcount)


    if unmpd > 0:
        warnings.warn(f"Encountered {unmpd} files with names (isolate IDs) not mapped to any species! The '-m' file (\"{args.meta}\") might be invalid or not account for all isolates, or there might be invalid files present in '-f'. Unmapped isolates will be treated as one species with special name \"UNMAPPED\".")

    if args.isolates:
        spec_header = "isolate_id"
    else:
        spec_header = "species"

    print_pipe(f"{spec_header}\tprotein_count")
    for species in protcounts:
        print_pipe(f"{species}\t{protcounts[species]}")
