# All 106 comparisons with DuckDB

`bloodstream` was faster in **104 of 106** jobs, and used less memory in 64.

Times are in milliseconds, so lower is better. "Faster" is how many times faster `bloodstream` was. The jobs where DuckDB
won are in **bold**. Memory is the most that each used at any moment, in megabytes.

Measured on one computer, an M1 Pro MacBook with 8 cores and 16 GB, with made-up data and DuckDB 2.0.1 called from
Python. Every job ran several times, and the best time counts. [How to run them yourself](details.md#checks).

## Opening Parquet files

Every row and column, into memory.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows | 11.3 | 40.0 | 3.5x | 208 | 277 |
| 15M rows | 86.4 | 228 | 2.6x | 1,014 | 1,088 |
| 4M rows of web visits, Snappy | 64.3 | 171 | 2.7x | 627 | 502 |
| The same, Zstd | 66.6 | 184 | 2.8x | 610 | 426 |
| The same, not compressed | 39.6 | 148 | 3.7x | 626 | 608 |

## Questions about a Parquet file

One file of 10 million sales. Opening it is part of the time.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| A range of 10,000 ids | 3.8 | 9.1 | 2.4x | 22 | 58 |
| Totals for 200 cities | 23.7 | 24.5 | 1.03x | 54 | 91 |
| Filter, then totals for each city | 32.7 | 35.7 | 1.09x | 82 | 117 |
| The 10 best of 100,000 customers | 60.4 | 71.0 | 1.2x | 647 | 261 |
| The 100 highest prices | 69.8 | 99.3 | 1.4x | 96 | 199 |
| All sales in one city | 24.0 | 30.3 | 1.3x | 60 | 97 |
| Join with customers, then totals for each segment | 35.9 | 46.9 | 1.3x | 86 | 113 |
| Customers with more than 130 orders | 28.6 | 55.8 | 2.0x | 282 | 206 |
| Totals for each day since a date | 5.6 | 7.0 | 1.2x | 60 | 49 |
| **Filter by two conditions, keep long text** | **61.8** | **53.9** | **0.87x** | 94 | 142 |
| Filter by either of two conditions, then count | 19.9 | 23.0 | 1.2x | 43 | 80 |
| Rows without a note, by city | 62.3 | 69.7 | 1.1x | 74 | 154 |
| Join with 3M rows, then totals | 29.3 | 63.5 | 2.2x | 416 | 220 |
| Left join, keep the last 20 | 35.8 | 64.2 | 1.8x | 82 | 104 |
| Totals of the whole file | 29.4 | 31.1 | 1.06x | 64 | 107 |
| Totals for each city and quantity | 39.8 | 41.5 | 1.04x | 186 | 90 |
| The 10 most common of 3M notes | 122 | 141 | 1.2x | 634 | 517 |
| First 10 rows by text | 44.6 | 65.4 | 1.5x | 66 | 105 |

## Grouping

On tables that are in memory already. Each has totals for every group.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 1,000 numbers | 3.5 | 4.5 | 1.3x | 263 | 264 |
| 200 short texts | 6.5 | 16.3 | 2.5x | 263 | 268 |
| A number and a text together | 10.4 | 18.7 | 1.8x | 265 | 266 |
| 5M groups, all different, in order | 39.1 | 53.1 | 1.4x | 812 | 457 |
| 5M groups, all different, at random | 37.6 | 53.2 | 1.4x | 660 | 359 |
| 2.5M ids | 28.3 | 49.0 | 1.7x | 601 | 436 |
| 500,000 texts | 22.7 | 53.0 | 2.3x | 554 | 455 |
| 1M longer texts | 36.8 | 73.7 | 2.0x | 726 | 731 |
| 1M rows, 5,000 groups | 2.7 | 3.9 | 1.4x | 92 | 117 |
| 15M rows, 3M groups | 82.2 | 144 | 1.8x | 1,919 | 1,635 |
| 500,000 random texts | 32.1 | 56.4 | 1.8x | 1,090 | 812 |
| 200,000 web addresses | 36.8 | 61.2 | 1.7x | 1,084 | 804 |
| 300,000 very large ids | 12.7 | 28.0 | 2.2x | 970 | 634 |
| Six totals, a few groups with most rows | 15.8 | 17.5 | 1.1x | 567 | 460 |
| Six totals, some keys missing | 10.0 | 13.0 | 1.3x | 537 | 460 |
| Six totals by two keys | 28.0 | 78.7 | 2.8x | 707 | 705 |
| Six totals by city | 10.7 | 19.0 | 1.8x | 856 | 626 |
| Six totals by day and flag | 7.7 | 10.5 | 1.4x | 882 | 622 |
| First and last text of each group | 9.0 | 11.3 | 1.3x | 522 | 456 |
| First and last web address of each city | 23.2 | 25.1 | 1.08x | 890 | 624 |

## Sorting

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M fractions | 82.8 | 142 | 1.7x | 636 | 627 |
| 5M whole numbers | 67.6 | 101 | 1.5x | 740 | 597 |
| 5M short texts | 75.2 | 98.6 | 1.3x | 629 | 592 |
| 5M rows, 500,000 texts | 103 | 217 | 2.1x | 779 | 631 |
| 1M rows | 26.5 | 39.7 | 1.5x | 184 | 264 |
| 5M longer texts | 151 | 210 | 1.4x | 1,028 | 947 |
| 15M rows | 518 | 565 | 1.09x | 2,859 | 3,271 |
| 4M random texts | 204 | 298 | 1.5x | 1,290 | 1,472 |
| 4M prices | 153 | 196 | 1.3x | 1,317 | 1,485 |
| 4M rows by city | 117 | 187 | 1.6x | 1,305 | 1,463 |

## Joining two tables

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows with 1,000 | 8.2 | 26.4 | 3.2x | 496 | 441 |
| 5M rows with 1M | 12.9 | 41.3 | 3.2x | 475 | 358 |
| By longer text | 63.7 | 76.7 | 1.2x | 794 | 616 |
| By ids with gaps | 60.5 | 75.6 | 1.2x | 816 | 656 |
| By random text | 59.4 | 66.0 | 1.1x | 1,188 | 708 |
| By web address | 61.2 | 68.5 | 1.1x | 1,171 | 691 |

## Unusual files

Mostly empty columns, thousands of columns, or files in tiny pieces.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Mostly null: group ints | 34.5 | 50.6 | 1.5x | 84 | 55 |
| Mostly null: group text | 26.4 | 42.5 | 1.6x | 55 | 65 |
| Mostly null: keep the rest | 14.0 | 31.6 | 2.3x | 56 | 60 |
| Mostly null: totals | 9.9 | 21.1 | 2.1x | 43 | 55 |
| Half null: totals | 31.3 | 53.3 | 1.7x | 35 | 69 |
| Half null: group | 60.2 | 72.3 | 1.2x | 61 | 134 |
| 3,000 columns: read all | 65.5 | 410 | 6.3x | 608 | 1,578 |
| 3,000 columns: pick 3 | 5.7 | 35.6 | 6.2x | 16 | 57 |
| 3,000 columns: filter | 69.7 | 290 | 4.2x | 518 | 867 |
| 30,000 tiny pieces: read | 132 | 1,286 | 9.7x | 299 | 287 |
| 30,000 tiny pieces: group | 244 | 900 | 3.7x | 104 | 140 |
| 30,000 tiny pieces: filter | 71.5 | 706 | 9.9x | 79 | 140 |
| Find 100,000 of 20M rows | 8.2 | 12.3 | 1.5x | 21 | 50 |
| Find one of 20M rows | 4.6 | 6.5 | 1.4x | 9 | 45 |

## Saving Parquet files

5 million rows each.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows of numbers and short text, Snappy | 39.7 | 110 | 2.8x | 307 | 555 |
| 5M rows of numbers and short text, Zstd | 40.7 | 115 | 2.8x | 313 | 506 |
| 5M rows of numbers and short text, not compressed | 35.3 | 93.3 | 2.6x | 295 | 360 |
| 5M rows of random numbers, Snappy | 23.0 | 42.8 | 1.9x | 140 | 187 |
| 5M rows of random numbers, Zstd | 24.4 | 53.5 | 2.2x | 148 | 241 |
| 5M rows of random numbers, not compressed | 20.8 | 40.1 | 1.9x | 121 | 233 |
| 5M rows with long text, Snappy | 70.7 | 153 | 2.2x | 404 | 453 |
| 5M rows with long text, Zstd | 117 | 212 | 1.8x | 427 | 402 |
| 5M rows with long text, not compressed | 55.0 | 143 | 2.6x | 405 | 474 |

## CSV files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 48.8 | 188 | 3.8x | 189 | 269 |
| Save 5M rows of numbers and short text | 131 | 260 | 2.0x | 309 | 386 |
| Open 5M rows of random numbers | 38.4 | 137 | 3.6x | 93 | 220 |
| Save 5M rows of random numbers | 110 | 215 | 1.9x | 143 | 255 |
| Open 5M rows with long text | 44.7 | 162 | 3.6x | 204 | 279 |
| Save 5M rows with long text | 118 | 235 | 2.0x | 413 | 441 |
| Open 3M rows of dates and quoted text | 59.2 | 299 | 5.0x | 156 | 248 |
| Save 3M rows of dates and quoted text | 139 | 255 | 1.8x | 236 | 333 |

## JSON files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 125 | 240 | 1.9x | 310 | 300 |
| Save 5M rows of numbers and short text | 154 | 251 | 1.6x | 328 | 480 |
| Open 5M rows of random numbers | 74.1 | 130 | 1.8x | 116 | 235 |
| Save 5M rows of random numbers | 124 | 169 | 1.4x | 151 | 316 |
| Open 5M rows with long text | 110 | 195 | 1.8x | 338 | 301 |
| Save 5M rows with long text | 158 | 232 | 1.5x | 442 | 445 |
| Open 3M rows of dates and quoted text | 129 | 277 | 2.1x | 245 | 255 |
| Save 3M rows of dates and quoted text | 157 | 289 | 1.8x | 291 | 472 |

## 100 million rows with 1 GB of memory

Both were told to use about 1 GB.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| **Totals for 200 cities** | **269** | **264** | **0.98x** | 89 | 77 |
| Filter by quantity | 297 | 343 | 1.2x | 90 | 89 |
| Totals for 5M customers | 2,543 | 2,712 | 1.07x | 525 | 1,355 |
| Count 78M different texts | 4,311 | 5,138 | 1.2x | 399 | 1,401 |
| Sort everything by price | 2,894 | 5,995 | 2.1x | 1,227 | 1,352 |
| Sort what's in order already | 2,504 | 2,693 | 1.08x | 1,006 | 1,215 |
| The 1M highest prices | 792 | 2,533 | 3.2x | 1,204 | 1,244 |
| Join with 50M rows, then totals | 3,273 | 3,660 | 1.1x | 395 | 1,297 |
