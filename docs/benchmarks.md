# All 106 comparisons with DuckDB

`bloodstream` was faster in **104 of 106** jobs, and used less memory in 74.

Times are in milliseconds, so lower is better. "Faster" is how many times faster `bloodstream` was. The jobs where DuckDB
won are in **bold**. Memory is the most that each used at any moment, in megabytes.

Measured on one computer, an M1 Pro MacBook with 8 cores and 16 GB, with made-up data and DuckDB 2.0.1 called from
Python. Every job ran several times, and the best time counts. [How to run them yourself](details.md#checks).

## Opening Parquet files

Every row and column, into memory.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows | 12.9 | 48.3 | 3.7x | 202 | 274 |
| 15M rows | 97.0 | 237 | 2.4x | 926 | 1,077 |
| 4M rows of web visits, Snappy | 70.7 | 202 | 2.9x | 470 | 484 |
| The same, Zstd | 73.5 | 215 | 2.9x | 469 | 443 |
| The same, not compressed | 40.4 | 171 | 4.2x | 449 | 598 |

## Questions about a Parquet file

One file of 10 million sales. Opening it is part of the time.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| A range of 10,000 ids | 4.8 | 11.2 | 2.3x | 23 | 60 |
| Totals for 200 cities | 27.8 | 28.7 | 1.03x | 55 | 100 |
| Filter, then totals for each city | 40.1 | 41.7 | 1.04x | 77 | 129 |
| The 10 best of 100,000 customers | 60.6 | 80.3 | 1.3x | 276 | 253 |
| The 100 highest prices | 82.3 | 124 | 1.5x | 112 | 207 |
| All sales in one city | 39.4 | 41.5 | 1.05x | 67 | 95 |
| Join with customers, then totals for each segment | 42.7 | 57.8 | 1.4x | 76 | 110 |
| Customers with more than 130 orders | 37.3 | 66.9 | 1.8x | 155 | 201 |
| Totals for each day since a date | 6.8 | 9.6 | 1.4x | 63 | 52 |
| **Filter by two conditions, keep long text** | **82.8** | **66.4** | **0.80x** | 108 | 144 |
| Filter by either of two conditions, then count | 26.7 | 27.6 | 1.03x | 46 | 75 |
| Rows without a note, by city | 71.4 | 82.9 | 1.2x | 78 | 152 |
| Join with 3M rows, then totals | 28.2 | 70.2 | 2.5x | 114 | 222 |
| Left join, keep the last 20 | 43.0 | 74.2 | 1.7x | 78 | 109 |
| Totals of the whole file | 35.0 | 37.6 | 1.07x | 69 | 107 |
| Totals for each city and quantity | 52.4 | 61.3 | 1.2x | 110 | 101 |
| The 10 most common of 3M notes | 135 | 154 | 1.1x | 634 | 512 |
| First 10 rows by text | 53.2 | 73.2 | 1.4x | 84 | 105 |

## Grouping

On tables that are in memory already. Each has totals for every group.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 1,000 numbers | 3.5 | 5.1 | 1.5x | 255 | 267 |
| 200 short texts | 7.4 | 17.5 | 2.4x | 255 | 270 |
| A number and a text together | 11.9 | 20.5 | 1.7x | 261 | 268 |
| 5M groups, all different, in order | 39.6 | 59.2 | 1.5x | 778 | 462 |
| 5M groups, all different, at random | 38.2 | 60.1 | 1.6x | 620 | 369 |
| 2.5M ids | 29.8 | 54.5 | 1.8x | 527 | 439 |
| 500,000 texts | 24.8 | 58.4 | 2.4x | 466 | 461 |
| 1M longer texts | 39.6 | 80.4 | 2.0x | 678 | 737 |
| 1M rows, 5,000 groups | 3.3 | 4.5 | 1.4x | 76 | 114 |
| 15M rows, 3M groups | 85.5 | 170 | 2.0x | 1,771 | 1,661 |
| 500,000 random texts | 35.3 | 61.3 | 1.7x | 957 | 818 |
| 200,000 web addresses | 41.4 | 70.4 | 1.7x | 962 | 815 |
| 300,000 very large ids | 13.5 | 32.8 | 2.4x | 801 | 637 |
| Six totals, a few groups with most rows | 18.0 | 21.1 | 1.2x | 481 | 459 |
| Six totals, some keys missing | 11.5 | 14.8 | 1.3x | 452 | 459 |
| Six totals by two keys | 30.6 | 90.1 | 2.9x | 617 | 706 |
| Six totals by city | 13.2 | 22.7 | 1.7x | 722 | 630 |
| Six totals by day and flag | 8.8 | 12.8 | 1.5x | 723 | 639 |
| First and last text of each group | 10.4 | 13.2 | 1.3x | 427 | 462 |
| First and last web address of each city | 27.7 | 29.1 | 1.05x | 722 | 639 |

## Sorting

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M fractions | 71.3 | 135 | 1.9x | 630 | 631 |
| 5M whole numbers | 64.4 | 113 | 1.8x | 654 | 599 |
| 5M short texts | 75.4 | 96.9 | 1.3x | 628 | 598 |
| 5M rows, 500,000 texts | 101 | 223 | 2.2x | 678 | 622 |
| 1M rows | 25.0 | 39.6 | 1.6x | 167 | 263 |
| 5M longer texts | 149 | 222 | 1.5x | 952 | 950 |
| 15M rows | 486 | 579 | 1.2x | 2,777 | 3,287 |
| 4M random texts | 213 | 323 | 1.5x | 1,268 | 1,482 |
| 4M prices | 155 | 216 | 1.4x | 1,195 | 1,481 |
| 4M rows by city | 119 | 201 | 1.7x | 1,208 | 1,461 |

## Joining two tables

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows with 1,000 | 9.3 | 30.1 | 3.2x | 487 | 444 |
| 5M rows with 1M | 13.6 | 46.2 | 3.4x | 412 | 354 |
| By longer text | 70.2 | 80.5 | 1.1x | 749 | 613 |
| By ids with gaps | 63.1 | 81.5 | 1.3x | 777 | 662 |
| By random text | 66.5 | 73.7 | 1.1x | 1,083 | 713 |
| By web address | 68.3 | 76.0 | 1.1x | 1,079 | 693 |

## Unusual files

Mostly empty columns, thousands of columns, or files in tiny pieces.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Mostly null: group ints | 37.4 | 75.3 | 2.0x | 73 | 55 |
| Mostly null: group text | 27.0 | 57.7 | 2.1x | 55 | 64 |
| Mostly null: keep the rest | 18.9 | 43.2 | 2.3x | 56 | 59 |
| Mostly null: totals | 12.0 | 27.1 | 2.3x | 44 | 50 |
| Half null: totals | 37.8 | 70.3 | 1.9x | 37 | 64 |
| Half null: group | 70.8 | 96.7 | 1.4x | 58 | 122 |
| 3,000 columns: read all | 81.8 | 487 | 6.0x | 514 | 1,554 |
| 3,000 columns: pick 3 | 7.5 | 43.5 | 5.8x | 13 | 46 |
| 3,000 columns: filter | 90.8 | 348 | 3.8x | 423 | 862 |
| 30,000 tiny pieces: read | 136 | 1,276 | 9.4x | 325 | 299 |
| 30,000 tiny pieces: group | 247 | 901 | 3.6x | 105 | 140 |
| 30,000 tiny pieces: filter | 71.7 | 703 | 9.8x | 79 | 140 |
| Find 100,000 of 20M rows | 8.0 | 12.7 | 1.6x | 16 | 48 |
| Find one of 20M rows | 4.8 | 6.2 | 1.3x | 11 | 44 |

## Saving Parquet files

5 million rows each.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows of numbers and short text, Snappy | 39.6 | 99.5 | 2.5x | 303 | 454 |
| 5M rows of numbers and short text, Zstd | 40.4 | 110 | 2.7x | 305 | 470 |
| 5M rows of numbers and short text, not compressed | 31.2 | 88.9 | 2.8x | 292 | 418 |
| 5M rows of random numbers, Snappy | 21.7 | 38.2 | 1.8x | 137 | 189 |
| 5M rows of random numbers, Zstd | 23.4 | 50.4 | 2.2x | 150 | 207 |
| 5M rows of random numbers, not compressed | 20.3 | 40.5 | 2.0x | 125 | 188 |
| 5M rows with long text, Snappy | 65.2 | 138 | 2.1x | 330 | 392 |
| 5M rows with long text, Zstd | 113 | 208 | 1.8x | 337 | 493 |
| 5M rows with long text, not compressed | 53.0 | 131 | 2.5x | 326 | 416 |

## CSV files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 47.4 | 181 | 3.8x | 186 | 286 |
| Save 5M rows of numbers and short text | 111 | 230 | 2.1x | 302 | 435 |
| Open 5M rows of random numbers | 37.4 | 131 | 3.5x | 93 | 224 |
| Save 5M rows of random numbers | 99.4 | 186 | 1.9x | 140 | 255 |
| Open 5M rows with long text | 41.7 | 158 | 3.8x | 196 | 281 |
| Save 5M rows with long text | 109 | 213 | 2.0x | 327 | 432 |
| Open 3M rows of dates and quoted text | 52.6 | 281 | 5.3x | 155 | 248 |
| Save 3M rows of dates and quoted text | 125 | 221 | 1.8x | 235 | 372 |

## JSON files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 117 | 226 | 1.9x | 307 | 301 |
| Save 5M rows of numbers and short text | 140 | 235 | 1.7x | 323 | 506 |
| Open 5M rows of random numbers | 69.8 | 119 | 1.7x | 121 | 238 |
| Save 5M rows of random numbers | 110 | 155 | 1.4x | 151 | 320 |
| Open 5M rows with long text | 99.3 | 183 | 1.8x | 346 | 304 |
| Save 5M rows with long text | 133 | 213 | 1.6x | 347 | 421 |
| Open 3M rows of dates and quoted text | 136 | 292 | 2.1x | 248 | 251 |
| Save 3M rows of dates and quoted text | 151 | 232 | 1.5x | 288 | 504 |

## 100 million rows with 1 GB of memory

Both were told to use about 1 GB.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| **Totals for 200 cities** | **271** | **262** | **0.97x** | 90 | 69 |
| Filter by quantity | 292 | 332 | 1.1x | 88 | 90 |
| Totals for 5M customers | 2,339 | 2,550 | 1.09x | 539 | 1,344 |
| Count 78M different texts | 4,054 | 4,747 | 1.2x | 342 | 1,426 |
| Sort everything by price | 2,678 | 6,292 | 2.3x | 1,227 | 1,344 |
| Sort what's in order already | 2,496 | 2,718 | 1.09x | 1,014 | 1,248 |
| The 1M highest prices | 799 | 2,539 | 3.2x | 1,201 | 1,222 |
| Join with 50M rows, then totals | 3,028 | 3,168 | 1.05x | 378 | 1,271 |
