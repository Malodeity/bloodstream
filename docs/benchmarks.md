# All 106 comparisons with DuckDB

`bloodstream` was faster in **104 of 106** jobs, and used less memory in 72.

Times are in milliseconds, so lower is better. "Faster" is how many times faster `bloodstream` was. The jobs where DuckDB
won are in **bold**. Memory is the most that each used at any moment, in megabytes.

Measured on one computer, an M1 Pro MacBook with 8 cores and 16 GB, with made-up data and DuckDB 2.0.1 called from
Python. Every job ran several times, and the best time counts. [How to run them yourself](details.md#checks).

## Opening Parquet files

Every row and column, into memory.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows | 11.4 | 40.7 | 3.6x | 203 | 277 |
| 15M rows | 84.0 | 222 | 2.6x | 917 | 1,099 |
| 4M rows of web visits, Snappy | 62.5 | 175 | 2.8x | 472 | 498 |
| The same, Zstd | 67.5 | 185 | 2.7x | 471 | 451 |
| The same, not compressed | 33.1 | 152 | 4.6x | 448 | 622 |

## Questions about a Parquet file

One file of 10 million sales. Opening it is part of the time.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| A range of 10,000 ids | 3.2 | 8.7 | 2.7x | 27 | 59 |
| Totals for 200 cities | 25.1 | 26.0 | 1.04x | 57 | 93 |
| Filter, then totals for each city | 32.7 | 38.4 | 1.2x | 81 | 115 |
| The 10 best of 100,000 customers | 54.9 | 76.4 | 1.4x | 261 | 258 |
| The 100 highest prices | 72.5 | 113 | 1.6x | 112 | 193 |
| All sales in one city | 27.6 | 30.9 | 1.1x | 66 | 94 |
| Join with customers, then totals for each segment | 35.5 | 48.6 | 1.4x | 90 | 102 |
| Customers with more than 130 orders | 31.2 | 62.7 | 2.0x | 154 | 196 |
| Totals for each day since a date | 5.8 | 7.9 | 1.4x | 58 | 52 |
| **Filter by two conditions, keep long text** | **56.1** | **54.1** | **0.96x** | 112 | 131 |
| Filter by either of two conditions, then count | 20.8 | 24.3 | 1.2x | 43 | 73 |
| Rows without a note, by city | 52.7 | 70.0 | 1.3x | 83 | 162 |
| Join with 3M rows, then totals | 25.9 | 69.9 | 2.7x | 120 | 219 |
| Left join, keep the last 20 | 38.3 | 66.6 | 1.7x | 88 | 110 |
| Totals of the whole file | 29.5 | 33.3 | 1.1x | 68 | 104 |
| Totals for each city and quantity | 32.5 | 40.1 | 1.2x | 109 | 96 |
| The 10 most common of 3M notes | 110 | 132 | 1.2x | 627 | 490 |
| First 10 rows by text | 39.7 | 65.6 | 1.7x | 81 | 105 |

## Grouping

On tables that are in memory already. Each has totals for every group.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 1,000 numbers | 3.0 | 4.3 | 1.4x | 255 | 269 |
| 200 short texts | 6.1 | 14.8 | 2.4x | 254 | 269 |
| A number and a text together | 9.9 | 17.4 | 1.8x | 257 | 264 |
| 5M groups, all different, in order | 38.0 | 59.3 | 1.6x | 781 | 468 |
| 5M groups, all different, at random | 35.9 | 56.2 | 1.6x | 626 | 370 |
| 2.5M ids | 27.9 | 48.2 | 1.7x | 529 | 441 |
| 500,000 texts | 21.9 | 53.4 | 2.4x | 471 | 455 |
| 1M longer texts | 35.9 | 72.5 | 2.0x | 676 | 728 |
| 1M rows, 5,000 groups | 2.7 | 4.3 | 1.6x | 76 | 118 |
| 15M rows, 3M groups | 79.2 | 149 | 1.9x | 1,785 | 1,632 |
| 500,000 random texts | 31.8 | 55.5 | 1.7x | 958 | 809 |
| 200,000 web addresses | 37.0 | 62.8 | 1.7x | 965 | 805 |
| 300,000 very large ids | 12.0 | 28.4 | 2.4x | 797 | 630 |
| Six totals, a few groups with most rows | 15.5 | 18.6 | 1.2x | 481 | 456 |
| Six totals, some keys missing | 10.0 | 12.7 | 1.3x | 451 | 455 |
| Six totals by two keys | 27.7 | 77.4 | 2.8x | 620 | 696 |
| Six totals by city | 10.8 | 18.8 | 1.7x | 725 | 621 |
| Six totals by day and flag | 7.3 | 10.5 | 1.4x | 725 | 624 |
| First and last text of each group | 8.9 | 11.5 | 1.3x | 427 | 456 |
| First and last web address of each city | 23.0 | 24.7 | 1.07x | 727 | 631 |

## Sorting

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M fractions | 71.6 | 119 | 1.7x | 633 | 624 |
| 5M whole numbers | 62.4 | 97.5 | 1.6x | 665 | 596 |
| 5M short texts | 72.0 | 85.3 | 1.2x | 627 | 589 |
| 5M rows, 500,000 texts | 99.3 | 196 | 2.0x | 678 | 613 |
| 1M rows | 23.0 | 45.4 | 2.0x | 170 | 266 |
| 5M longer texts | 140 | 202 | 1.4x | 954 | 946 |
| 15M rows | 466 | 512 | 1.10x | 2,791 | 3,270 |
| 4M random texts | 195 | 292 | 1.5x | 1,265 | 1,484 |
| 4M prices | 148 | 192 | 1.3x | 1,201 | 1,503 |
| 4M rows by city | 102 | 183 | 1.8x | 1,222 | 1,444 |

## Joining two tables

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows with 1,000 | 8.1 | 25.9 | 3.2x | 485 | 441 |
| 5M rows with 1M | 13.1 | 39.8 | 3.0x | 415 | 349 |
| By longer text | 59.9 | 74.9 | 1.3x | 748 | 614 |
| By ids with gaps | 57.2 | 73.8 | 1.3x | 777 | 672 |
| By random text | 56.9 | 64.5 | 1.1x | 1,089 | 707 |
| By web address | 61.5 | 70.9 | 1.2x | 1,073 | 681 |

## Unusual files

Mostly empty columns, thousands of columns, or files in tiny pieces.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Mostly null: group ints | 33.4 | 56.9 | 1.7x | 72 | 56 |
| Mostly null: group text | 19.4 | 42.1 | 2.2x | 56 | 63 |
| Mostly null: keep the rest | 14.1 | 34.0 | 2.4x | 58 | 59 |
| Mostly null: totals | 11.0 | 23.0 | 2.1x | 48 | 50 |
| Half null: totals | 31.3 | 57.1 | 1.8x | 31 | 63 |
| Half null: group | 56.6 | 78.6 | 1.4x | 60 | 136 |
| 3,000 columns: read all | 74.7 | 470 | 6.3x | 536 | 1,592 |
| 3,000 columns: pick 3 | 5.5 | 36.1 | 6.6x | 17 | 47 |
| 3,000 columns: filter | 70.2 | 304 | 4.3x | 445 | 864 |
| 30,000 tiny pieces: read | 120 | 1,097 | 9.1x | 324 | 302 |
| 30,000 tiny pieces: group | 209 | 758 | 3.6x | 106 | 140 |
| 30,000 tiny pieces: filter | 57.5 | 594 | 10.3x | 79 | 139 |
| Find 100,000 of 20M rows | 5.4 | 10.0 | 1.9x | 15 | 48 |
| Find one of 20M rows | 3.4 | 5.1 | 1.5x | 9 | 45 |

## Saving Parquet files

5 million rows each.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows of numbers and short text, Snappy | 33.8 | 90.4 | 2.7x | 302 | 437 |
| 5M rows of numbers and short text, Zstd | 36.3 | 103 | 2.8x | 315 | 401 |
| 5M rows of numbers and short text, not compressed | 28.4 | 79.6 | 2.8x | 293 | 372 |
| 5M rows of random numbers, Snappy | 21.4 | 34.8 | 1.6x | 138 | 233 |
| 5M rows of random numbers, Zstd | 25.8 | 50.7 | 2.0x | 157 | 222 |
| 5M rows of random numbers, not compressed | 20.1 | 39.8 | 2.0x | 123 | 248 |
| 5M rows with long text, Snappy | 60.9 | 140 | 2.3x | 322 | 438 |
| 5M rows with long text, Zstd | 105 | 228 | 2.2x | 338 | 413 |
| 5M rows with long text, not compressed | 50.6 | 129 | 2.6x | 323 | 390 |

## CSV files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 43.3 | 151 | 3.5x | 184 | 284 |
| Save 5M rows of numbers and short text | 97.9 | 198 | 2.0x | 299 | 413 |
| Open 5M rows of random numbers | 37.2 | 129 | 3.5x | 101 | 227 |
| Save 5M rows of random numbers | 92.3 | 164 | 1.8x | 144 | 255 |
| Open 5M rows with long text | 37.5 | 137 | 3.7x | 201 | 285 |
| Save 5M rows with long text | 100 | 180 | 1.8x | 323 | 463 |
| Open 3M rows of dates and quoted text | 44.7 | 239 | 5.3x | 159 | 257 |
| Save 3M rows of dates and quoted text | 112 | 187 | 1.7x | 235 | 338 |

## JSON files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 97.7 | 186 | 1.9x | 299 | 302 |
| Save 5M rows of numbers and short text | 131 | 199 | 1.5x | 331 | 520 |
| Open 5M rows of random numbers | 57.8 | 109 | 1.9x | 120 | 241 |
| Save 5M rows of random numbers | 107 | 138 | 1.3x | 151 | 337 |
| Open 5M rows with long text | 83.7 | 150 | 1.8x | 340 | 296 |
| Save 5M rows with long text | 122 | 197 | 1.6x | 342 | 448 |
| Open 3M rows of dates and quoted text | 105 | 230 | 2.2x | 260 | 255 |
| Save 3M rows of dates and quoted text | 139 | 216 | 1.6x | 298 | 478 |

## 100 million rows with 1 GB of memory

Both were told to use about 1 GB.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| **Totals for 200 cities** | **225** | **216** | **0.96x** | 94 | 72 |
| Filter by quantity | 260 | 313 | 1.2x | 93 | 89 |
| Totals for 5M customers | 2,353 | 3,509 | 1.5x | 400 | 1,403 |
| Count 78M different texts | 3,394 | 3,913 | 1.2x | 316 | 1,434 |
| Sort everything by price | 2,584 | 5,132 | 2.0x | 1,215 | 1,332 |
| Sort what's in order already | 2,335 | 2,379 | 1.02x | 1,026 | 1,229 |
| The 1M highest prices | 686 | 2,210 | 3.2x | 1,212 | 1,246 |
| Join with 50M rows, then totals | 2,747 | 2,935 | 1.07x | 413 | 1,266 |
