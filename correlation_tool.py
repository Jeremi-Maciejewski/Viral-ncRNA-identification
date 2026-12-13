import sys
import os
import pathlib
import argparse
import numpy as np
import scipy
import matplotlib
import matplotlib.pyplot as plt

# blue, green, red,
# purple, yellow, cyan,
# pink, orange, gray
#colors_default = {0 : }
colors_main = ( (0.1, 0.1, 0.8), (0.1, 0.8, 0.1), (0.8, 0.1, 0.1),
                (0.6, 0.1, 0.7), (0.8, 0.9, 0.1), (0.1, 0.8, 0.8),
                (0.9, 0.5, 0.5), (0.8, 0.6, 0.1), (0.4, 0.4, 0.4) )
colors_accent = ( (0.075, 0.075, 0.6), (0.075, 0.6, 0.075), (0.6, 0.075, 0.075),
                    (0.45, 0.075, 0.54), (0.6, 0.68, 0.075), (0.075, 0.6, 0.6),
                    (0.68, 0.375, 0.375), (0.6, 0.45, 0.075), (0.3, 0.3, 0.3) )
colors_values = [] # This is only filled if the user defines a named color palette

def create_parser():
    parser = argparse.ArgumentParser(prog="Correlation tool",
                                        description="Create a correlation plot and calculate correlation coefficient of 2 variables.")

    parser.add_argument("-i",
                        "--i",
                        "--input",
                        type=pathlib.Path,
                        required=True,
                        help="Name of an input TSV file with the data. Should contain 2 numeric columns, with a header line. Optional 3rd column specifying group affiliation (for on-plot grouping).",
                        dest="input")

    parser.add_argument("-o",
                        "--o",
                        "--output",
                        type=pathlib.Path,
                        required=False,
                        help="Name of the output .png file with plot. If not specified, plot is not drawn.",
                        dest="out")

    parser.add_argument("-x",
                        "--x",
                        "--width",
                        type=int,
                        default=1280,
                        help="Width of the plot image in pixels.",
                        dest="x")

    parser.add_argument("-y",
                        "--y",
                        "--height",
                        type=int,
                        default=720,
                        help="Height of the plot image in pixels.",
                        dest="y")

    parser.add_argument("-c",
                        "--c",
                        "--correlation",
                        type=str,
                        choices=["kendall", "spearman", "pearson"],
                        help="Algorithm to use to calculate correlation coefficient. If not specified, correlation will not be calculated.",
                        dest="corr")

    parser.add_argument("-t",
                        "--t",
                        "--title",
                        type=str,
                        help="Title of the plot.",
                        dest="title")

    parser.add_argument("--palette-rgb",
                        type=pathlib.Path,
                        help="A TSV file defining custom color palette for plot points as RGB. Colors are defined as comma-separated R,G,B values in range 0-1. First column contains main colors of the points. The second, optional column defines corresponding accent colors for point borders. Mutually exclusive with '--palette-rgb-named'.",
                        dest="rgb")

    parser.add_argument("--palette-rgb-named",
                        type=pathlib.Path,
                        help="A variant of '--palette-rgb' where there is a new column in the front (as first), defining group values (matching 3rd column in '-i') which a color should represent. Mutually exclusive with '--palette-rgb'.",
                        dest="rgb_n")

    parser.add_argument("--legend-title",
                        type=str,
                        help="Title of the legend.",
                        dest="ltitle")

    parser.add_argument("--x-title",
                        type=str,
                        help="Title of the x axis.",
                        dest="xtitle")

    parser.add_argument("--y-title",
                        type=str,
                        help="Title of the y axis.",
                        dest="ytitle")

    parser.add_argument("--log-x",
                        action="store_true",
                        help="Makes the x axis logarithmic.",
                        dest="logx")

    parser.add_argument("--log-y",
                        action="store_true",
                        help="Makes the y axis logarithmic.",
                        dest="logy")

    parser.add_argument("-s",
                        "--s",
                        "--silent",
                        action="store_true",
                        help="Suppresses confirmation messages. Correlation coefficient will still be written if requested.",
                        dest="silent")

    parser.add_argument("-I",
                        "--I",
                        "--invert-axes",
                        action="store_true",
                        help="By default, the 1st data column becomes an x axis and the 2nd - y. This option inverts that relation.",
                        dest="invert")

    return parser


# Reads a TSV file and returns a dictionary of numpy arrays representing columns (keys are column names)
def read_tsv(fileobj, coltype=float):
    pos = fileobj.tell()
    filesize = fileobj.seek(0, os.SEEK_END)
    fileobj.seek(0)

    typelist = list()
    cols = list()
    names = list()
    contlines = 0
    for lnum, line in enumerate(fileobj):
        line = line.strip()

        if len(line) == 0: continue
        if len(cols) == 0: # First line of content is header
            colnames = line.split('\t')
            typedict = {}

            for idx, cname in enumerate(colnames):
                if type(coltype) is type:
                    t = coltype
                else:
                    try:
                        t = coltype[idx]
                        assert type(t) is type
                    except (TypeError, AssertionError):
                        raise ValueError("Argument 'coltype' must be a type or an iterable of types")

                typedict[cname] = t

            # Pretty bad estimation admittedly
            estlinesize = sum(len(i) for i in typedict.keys()) + len(typedict) - 1
            estlines = round(filesize / estlinesize * 1.1)

            for name, ctype in typedict.items():
                if ctype is str:
                    ctype = np.dtypes.StringDType
                cols.append(np.full(estlines, ctype(), dtype=ctype))
                names.append(name)

            typelist = list(typedict.values())

        else: # Normal content line
            if contlines+1 > cols[0].size: # We ran out of space in arrays
                for arr in cols:
                    arr.resize(round(contlines*1.5), refcheck=False) # Expand by 50%

            parts = line.split('\t')
            for idx, val in enumerate(parts):
                try:
                    cols[idx][contlines] = typelist[idx](val)
                except ValueError:
                    raise TypeError(f"Input file contains value which cannot be coerced to type '{typelist[idx].__name__}' in line {lnum+1}, column {idx} ('{names[idx]}')")

            contlines += 1

    for arr in cols:
        arr.resize(contlines, refcheck=False)

    return {names[i] : cols[i] for i in range(len(names))}


def prepare_palette(fileobj, named):
    def extract_rgb(arrstr, sep=','):
        return tuple(float(v.strip()) for v in arrstr.split(sep))

    main = []
    accent = []
    values = []

    accent_present = None
    if named:
        mcol, acccol, minsize = 1, 2, 2
    else:
        mcol, acccol, minsize = 0, 1, 1

    for li, line in enumerate(fileobj):
        line = line.rstrip('\n')

        if not line: continue
        else:
            parts = line.split('\t')

            if accent_present is None:
                if len(parts) > minsize:
                    accent_present = True
                else:
                    accent_present = False
            elif len(parts) < minsize:
                too_short_error = ValueError(f"Line {li} in color palette is too short! Expected at least {minsize} columns!")
                raise too_short_error

            if named:
                if parts[0]:
                    values.append(parts[0])
                else:
                    values.append(None)

            tmp = extract_rgb(parts[mcol])
            main.append(tmp)
            if accent_present:  accent.append(extract_rgb(parts[acccol]))
            else: accent.append(tmp)

    return main, accent, values


def addalpha(col, alpha):
    return (*col, alpha)


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    if not args.out and not args.corr:
        if not args.silent: print("Nothing to do!\nSee --help for usage.")
        sys.exit(1)
    elif args.rgb and args.rgb_n:
        raise ValueError("Options '--palette-rgb' and '--palette-rgb-named' are mutually exclusive - you can only use one!")

    f = open(args.input)
    coldct = read_tsv(f, (float,float,str))
    f.close()

    if args.rgb or args.rgb_n:
        if args.rgb:
            named = False
            p = open(args.rgb)
        else:
            named = True
            p = open(args.rgb_n)

        colors_main, colors_accent, colors_values = prepare_palette(p, named)
        p.close()


    names = list(coldct.keys())
    cols = list(coldct.values())

    if args.out:
        # Prepare color arrays, based on grouping
        colorarr = np.full( (len(cols[2]), 4), 0.0, dtype=float)
        accentarr = np.full( (len(cols[2]), 4), 0.0, dtype=float)
        groups = colors_values
        seen = [False]*len(groups)

        if len(cols) > 2:
            for idx, group in enumerate(cols[2]):
                if group not in groups:
                    try:
                        free = groups.index(None)
                        groups[free] = group
                    except ValueError:
                        groups.append(group)

                gidx = groups.index(group)
                if gidx >= len(colors_main):
                    gidx = len(colors_main)-1
                    # TODO: Warn the user that this happened... (but only once)

                seen[gidx] = True
                colorarr[idx] = addalpha(colors_main[gidx], 0.1)
                accentarr[idx] = addalpha(colors_accent[gidx], 0.1)
        else:
            for i in range(4):
                colorarr[:, i] = addalpha(colors_main[0], 0.1)[i]
                accentarr[:, i] = addalpha(colors_accent[0], 0.1)[i]

        # Optionally invert x and y axes
        if args.invert:
            names[0], names[1] = names[1], names[0]
            cols[0], cols[1] = cols[1], cols[0]

        # Define the plotting space
        plt.figure(figsize=(args.x/60, args.y/60), dpi=60)

        # Some values require adjustment based on image size
        ref = min(args.x, args.y)

        matplotlib.rcParams.update({'font.size': ref*0.03})

        plt.minorticks_on()
        axes = plt.gca()
        axes.set_axisbelow(True)
        axes.tick_params(which='major', width=ref*0.005, length=ref*0.017, labelsize=ref*0.035)
        axes.tick_params(which='minor', width=ref*0.003, length=ref*0.01, labelsize=ref*0.035)
        axes.margins(y=0.02)

        # Add grid
        plt.grid(which='major', color='#bbbbbb')
        #plt.grid(which='minor', linestyle='--', dashes=(0.01*ref,0.01*ref))

        # Draw plot
        plt.scatter(cols[0], cols[1], s=ref*0.2, c=colorarr, edgecolors=accentarr)

        # Prepare axis titles
        if args.xtitle is not None:
            xtitle = args.xtitle.replace(r"\n", "\n")
        else:
            xtitle = names[0]

        if args.ytitle is not None:
            ytitle = args.ytitle.replace(r"\n", "\n")
        else:
            ytitle = names[1]

        # Modify axes
        if args.logx:
            plt.xscale("log")
        if args.logy:
            plt.yscale("log")
        plt.xlabel(xtitle, fontsize=ref*0.045)
        plt.ylabel(ytitle, fontsize=ref*0.045)

        # Add title
        if args.title is not None:
            title = args.title.replace(r"\n", "\n")
        else:
            title = f"Scatterplot of\n{names[1]} vs {names[0]}"

        if title: # Unless title is empty
            plt.suptitle(title, fontsize=ref*0.04)

        # Add legend (if necessary)
        if len(cols) > 2:
            handles = []
            for idx, g in enumerate(groups):
                if not seen[idx]:
                    continue

                if idx >= len(colors_main):
                    idx = len(colors_main)-1
                p = matplotlib.patches.Patch(facecolor=colors_main[idx],
                                                edgecolor=colors_accent[idx],
                                                label=g)
                handles.append(p)

            # Add legend title
            if args.ltitle is not None:
                ltitle = args.ltitle.replace(r"\n", "\n")
            else:
                ltitle = names[2]

            plt.legend(handles=handles, title=ltitle, loc=2,
                        bbox_to_anchor=(1,1))

        plt.tight_layout()

        plt.savefig(args.out)

        if not args.silent:
            print(f"Plot drawn successfully and saved to \"{args.out}\"!")

    if args.corr:
        if args.corr == "kendall":
            corr = scipy.stats.kendalltau(cols[0], cols[1])
        elif args.corr == "spearman":
            corr = scipy.stats.spearmanrho(cols[0], cols[1])
        elif args.corr == "pearson":
            corr = scipy.stats.pearsonr(cols[0], cols[1])

        if not args.silent: print(f"\n{args.corr.capitalize()}'s correlation coefficient: ('{names[0]}' to '{names[1]}')")
        print(corr.statistic)
        if not args.silent: print(f"\np-value: (null hypothesis is no correlation)")
        print(corr.pvalue)
