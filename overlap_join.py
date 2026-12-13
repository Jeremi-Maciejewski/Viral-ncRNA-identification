# Author: Jeremi Maciejewski

import sys
import pathlib
import bisect
import argparse


# Constructs an argument parser for this program
def create_parser():
    parser = argparse.ArgumentParser(prog="overlap_join",
                                        description="This tool reads in a table of 1-dimensional sections (described by start and end positions. Note that the distinction between start and end is not treated strictly and in cases where start is larger than end, their order will be inverted) and joins all these, which overlap into one. Order of input sections is not retained in output.")

    parser.add_argument("-i",
                        "--i",
                        "--input",
                        type=pathlib.Path,
                        required=True,
                        help="Name of an input TSV file with the sections. Should contain section start ('-s') column, section end ('-e') column, and, optionally, a group column ('-g'). It is assumed that both start and end positions are a part of the section. Only sections with matching group will be joined (so it might somewhat be treated as a 2nd dimension).",
                        dest="input")

    parser.add_argument("-s",
                        "--s",
                        "--start-col",
                        type=int,
                        default=1,
                        help="Number of a column (1-indexed), that contains section start positions. Defaults to 1.",
                        dest="start")

    parser.add_argument("-e",
                        "--e",
                        "--end-col",
                        type=int,
                        default=2,
                        help="Number of a column (1-indexed), that contains section end positions. Defaults to 2.",
                        dest="end")

    parser.add_argument("-g",
                        "--g",
                        "--group-col",
                        type=int,
                        required=False,
                        help="(optional) Number of a column (1-indexed), that contains sections' group names.",
                        dest="group")

    return parser


def join_sections_from_file(fileobj, startc, endc, groupc=None):
    if groupc is not None:
        grouped = True
    else:
        grouped = False

    sections = {}
    for li, line in enumerate(fileobj):
        line = line.rstrip('\n')

        if not line:    continue # Empty line
        parts = line.split('\t')

        try:
            section = (float(parts[startc]), float(parts[endc])) # Section start, end

            if section[1] < section[0]:
                section = (section[1], section[0])

            if grouped: group = parts[groupc]
            else:   group = None

        except IndexError: # Presumably list slicing (square brakcets operator) failed
            maxoffender = max(startc, endc) + 1
            if grouped: maxoffender = max(maxoffender, groupc+1)

            too_short_error = IndexError(f"One of arguments demands column number {maxoffender}, yet row number {li+1} in file \"{args.input}\" only contains {len(parts)} lines!")
            raise too_short_error

        except ValueError: # Presumably float() failed
            not_numeric_error = ValueError(f"One of values in columns '-s' ({startc+1}) or '-e' ({endc+1}) in row {li+1} is not numeric!")
            raise not_numeric_error

        # In case current group was not yet recorded
        if group not in sections:
            sections[group] = []

        # Insert while keeping the list sorted by first tuple element.
        # (into such position, in which the inserted element should be for the list to remain sorted)
        # Since we use the 'left' variation, in case of ties inserted element will go before other tied elements.
        idx = bisect.bisect_left(sections[group], section)
        joining = []
        new_s, new_e = section

        # Check if the previous section overlaps. Note that since the list is sorted,
        # sections before previous cannot overlap.
        # (they would've been joined to the previous in earlier iterations)
        back = idx-1
        if back >= 0 and sections[group][back][1] >= section[0]:
            joining.append(back)
            new_s, new_e = sections[group][back][0], max(sections[group][back][1], new_e)

        # Check if the following sections overlap. Note that since the list is sorted, if a section
        # does not overlap, none of the following may overlap.
        # (since they are located even further)
        forw = idx
        while len(sections[group]) > forw:
            if not sections[group][forw][0] <= section[1]: # No overlap
                break

            joining.append(forw)
            new_e = max(sections[group][forw][1], section[1])

            forw += 1

        joining = sorted(joining, reverse=True)
        if joining:
            pos = min(joining)

            # Delete all sections which are to be joined
            for joined in joining:
                del sections[group][joined]
        else:
            pos = idx

        # Insert the section resulting from join
        sections[group].insert(pos, (new_s, new_e))

    return sections


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    grouped = args.group is not None

    # Convert column numbers to 0-indexed
    startc = args.start - 1
    endc = args.end - 1
    groupc = None
    if grouped: groupc = args.group - 1

    f = open(args.input, 'r')

    # dict of {str (group) : list of [tuple (section) of (float (section start), float (section end)), ]}
    sections = join_sections_from_file(f, startc, endc, groupc)

    # Determine the order of output columns (keep the order same as in input)
    colpos = [('start', startc), ('end', endc)]
    if grouped: colpos.append(('group', groupc))

    colpos = dict(sorted(colpos, key=lambda x: x[1]))

    # Print out the new table
    formats = "{0}\t{1}"
    if grouped: formats += "\t{2}"

    for group in sections:
        for section in sections[group]:
            formatl = [None, None]
            if grouped: formatl.append(None)

            formatted = [f"{num:.10f}".rstrip('0').rstrip('.') for num in section]
            formatl[colpos['start']] = formatted[0]
            formatl[colpos['end']] = formatted[1]
            if grouped: formatl[colpos['group']] = group

            outrow = formats.format(*formatl)

            try:
                print(outrow)
            except BrokenPipeError:
                sys.exit(0)
