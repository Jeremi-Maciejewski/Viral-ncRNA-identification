# Tools for analysis of ncRNA identified in viral genomes
This repository contains a collection of programming tools originally created by Jeremi Maciejewski while writing a Bachelor's thesis in Bioinformatics. Since the thesis dealt with analysis of non-coding RNA genes identified in virus genomes, the tools' purposes are primarily related to manipulation of biological data and statistical analysis. Some may be more universally useful.

It should be noted that the tools themselves were not a part or the subject of the thesis - rather, they were developed to assist in the analyses to be described in the thesis.

This is not an actively developed project - the tools are expected to contain limitations and bugs which should not be expected to get fixed (feel free to report issues, but expect that these may be ignored).

It is also acknowledged, that the repository is of rather chaotic and undocumented structure. Individual programs' code often contains simple inline documentation and command line tools usually have built-in help (-h option).

Many of the tools were created for very specific purposes and so are unlikely to be useful to you; however, a few universally useful file manipulation programs are listed below:
- table_join.py - performs an SQL-like join on 2 tables (.TSV files),
- multijoin.py - a utility tool which uses table_join.py to sequentially join multiple tables,
- table_reorder.py - changes the order of columns in a .TSV file,
- table_filter.py - filters a table (.TSV file) based on matches to values in another table,
- table_stats.py - analyses a .TSV file to extract complex information about data within it. Requires contextual_argparse.py (note, this library has flaws and using it for other purposes in its current state is not recommended). The program is complex and understanding how to use may be difficult, but it is capable of quite complex data manipulation, which may be especially useful for exploring large tables. Note: the output format resembles TSV, but its exact structure is currently only documented in comments at the top of the code.

## License
This project is licensed under the [PolyForm Noncommercial License 1.0.0.](https://polyformproject.org/licenses/noncommercial/1.0.0)

Commercial use, including commercial distribution and commercial deployment, is not permitted under this license.
Different licenses may be granted by the copyright owner.

If you redistribute this content, please take note of the required notice (see [the license](LICENSE.md)).
