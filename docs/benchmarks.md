# All 106 comparisons with DuckDB

`bloodstream` was faster in **104 of 106** jobs, and used less memory in 73.

Times are in milliseconds, so lower is better. "Faster" is how many times faster `bloodstream` was. The jobs where DuckDB
won are in **bold**. Memory is the most that each used at any moment, in megabytes.

Measured on one computer, an M1 Pro MacBook with 8 cores and 16 GB, with made-up data and DuckDB 2.0.1 called from
Python. Every job ran several times, and the best time counts. [How to run them yourself](details.md#checks).

## Opening Parquet files

Every row and column, into memory.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows | 12.9 | 47.3 | 3.7x | 197 | 275 |
| 15M rows | 97.0 | 244 | 2.5x | 923 | 1,090 |
| 4M rows of web visits, Snappy | 70.0 | 202 | 2.9x | 463 | 493 |
| The same, Zstd | 72.9 | 214 | 2.9x | 469 | 440 |
| The same, not compressed | 39.7 | 175 | 4.4x | 451 | 619 |

## Questions about a Parquet file

One file of 10 million sales. Opening it is part of the time.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| A range of 10,000 ids | 4.9 | 10.6 | 2.2x | 24 | 59 |
| Totals for 200 cities | 27.7 | 28.2 | 1.02x | 53 | 104 |
| Filter, then totals for each city | 38.2 | 39.9 | 1.04x | 82 | 128 |
| The 10 best of 100,000 customers | 62.8 | 77.0 | 1.2x | 268 | 261 |
| The 100 highest prices | 80.2 | 114 | 1.4x | 115 | 217 |
| All sales in one city | 27.5 | 33.6 | 1.2x | 57 | 108 |
| Join with customers, then totals for each segment | 39.6 | 54.1 | 1.4x | 84 | 104 |
| Customers with more than 130 orders | 34.4 | 60.2 | 1.8x | 150 | 205 |
| Totals for each day since a date | 6.6 | 8.1 | 1.2x | 62 | 52 |
| **Filter by two conditions, keep long text** | **70.2** | **59.8** | **0.85x** | 109 | 162 |
| Filter by either of two conditions, then count | 23.4 | 24.6 | 1.05x | 39 | 84 |
| Rows without a note, by city | 70.8 | 76.5 | 1.08x | 78 | 169 |
| Join with 3M rows, then totals | 27.6 | 69.1 | 2.5x | 116 | 219 |
| Left join, keep the last 20 | 38.9 | 71.7 | 1.8x | 80 | 121 |
| Totals of the whole file | 33.5 | 35.7 | 1.07x | 65 | 112 |
| Totals for each city and quantity | 36.1 | 45.1 | 1.2x | 107 | 102 |
| The 10 most common of 3M notes | 135 | 151 | 1.1x | 642 | 512 |
| First 10 rows by text | 49.8 | 73.9 | 1.5x | 78 | 111 |

## Grouping

On tables that are in memory already. Each has totals for every group.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 1,000 numbers | 3.5 | 5.0 | 1.4x | 257 | 269 |
| 200 short texts | 7.5 | 17.5 | 2.3x | 255 | 267 |
| A number and a text together | 11.8 | 20.2 | 1.7x | 258 | 268 |
| 5M groups, all different, in order | 39.0 | 58.9 | 1.5x | 775 | 464 |
| 5M groups, all different, at random | 38.5 | 59.7 | 1.6x | 621 | 369 |
| 2.5M ids | 29.3 | 53.1 | 1.8x | 534 | 447 |
| 500,000 texts | 24.8 | 56.8 | 2.3x | 463 | 457 |
| 1M longer texts | 39.5 | 80.5 | 2.0x | 671 | 734 |
| 1M rows, 5,000 groups | 3.3 | 4.6 | 1.4x | 75 | 121 |
| 15M rows, 3M groups | 85.0 | 163 | 1.9x | 1,772 | 1,635 |
| 500,000 random texts | 34.7 | 60.3 | 1.7x | 958 | 806 |
| 200,000 web addresses | 40.9 | 69.9 | 1.7x | 962 | 801 |
| 300,000 very large ids | 13.5 | 33.4 | 2.5x | 793 | 641 |
| Six totals, a few groups with most rows | 17.9 | 21.3 | 1.2x | 481 | 459 |
| Six totals, some keys missing | 11.6 | 15.2 | 1.3x | 453 | 464 |
| Six totals by two keys | 30.7 | 88.7 | 2.9x | 626 | 695 |
| Six totals by city | 13.2 | 22.7 | 1.7x | 723 | 637 |
| Six totals by day and flag | 8.8 | 12.8 | 1.5x | 725 | 635 |
| First and last text of each group | 10.3 | 13.1 | 1.3x | 428 | 461 |
| First and last web address of each city | 28.2 | 29.2 | 1.04x | 722 | 638 |

## Sorting

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M fractions | 70.8 | 136 | 1.9x | 631 | 627 |
| 5M whole numbers | 64.3 | 112 | 1.7x | 657 | 602 |
| 5M short texts | 74.5 | 96.8 | 1.3x | 625 | 604 |
| 5M rows, 500,000 texts | 101 | 220 | 2.2x | 677 | 627 |
| 1M rows | 25.2 | 39.1 | 1.6x | 171 | 270 |
| 5M longer texts | 150 | 222 | 1.5x | 953 | 944 |
| 15M rows | 485 | 563 | 1.2x | 2,787 | 3,279 |
| 4M random texts | 218 | 310 | 1.4x | 1,265 | 1,473 |
| 4M prices | 154 | 207 | 1.3x | 1,198 | 1,485 |
| 4M rows by city | 121 | 199 | 1.7x | 1,218 | 1,457 |

## Joining two tables

On tables that are in memory already.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows with 1,000 | 9.3 | 30.4 | 3.3x | 492 | 448 |
| 5M rows with 1M | 13.8 | 45.1 | 3.3x | 412 | 351 |
| By longer text | 70.0 | 80.9 | 1.2x | 746 | 610 |
| By ids with gaps | 63.4 | 80.4 | 1.3x | 779 | 658 |
| By random text | 65.4 | 70.6 | 1.08x | 1,082 | 695 |
| By web address | 69.7 | 75.6 | 1.08x | 1,065 | 686 |

## Unusual files

Mostly empty columns, thousands of columns, or files in tiny pieces.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Mostly null: group ints | 33.2 | 59.1 | 1.8x | 65 | 58 |
| Mostly null: group text | 22.2 | 49.6 | 2.2x | 50 | 65 |
| Mostly null: keep the rest | 15.7 | 37.1 | 2.4x | 49 | 61 |
| Mostly null: totals | 11.3 | 24.7 | 2.2x | 43 | 55 |
| Half null: totals | 36.1 | 62.0 | 1.7x | 33 | 75 |
| Half null: group | 63.6 | 84.8 | 1.3x | 53 | 130 |
| 3,000 columns: read all | 77.9 | 468 | 6.0x | 517 | 1,571 |
| 3,000 columns: pick 3 | 6.9 | 43.6 | 6.3x | 16 | 53 |
| 3,000 columns: filter | 79.7 | 331 | 4.2x | 424 | 870 |
| 30,000 tiny pieces: read | 138 | 1,250 | 9.1x | 324 | 301 |
| 30,000 tiny pieces: group | 236 | 881 | 3.7x | 104 | 140 |
| 30,000 tiny pieces: filter | 70.2 | 706 | 10.1x | 79 | 140 |
| Find 100,000 of 20M rows | 7.8 | 12.1 | 1.6x | 12 | 51 |
| Find one of 20M rows | 4.6 | 6.4 | 1.4x | 9 | 45 |

## Saving Parquet files

5 million rows each.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| 5M rows of numbers and short text, Snappy | 36.4 | 92.7 | 2.5x | 301 | 354 |
| 5M rows of numbers and short text, Zstd | 42.0 | 108 | 2.6x | 306 | 390 |
| 5M rows of numbers and short text, not compressed | 31.4 | 88.7 | 2.8x | 293 | 365 |
| 5M rows of random numbers, Snappy | 22.7 | 37.8 | 1.7x | 136 | 246 |
| 5M rows of random numbers, Zstd | 25.5 | 50.5 | 2.0x | 149 | 217 |
| 5M rows of random numbers, not compressed | 20.2 | 42.4 | 2.1x | 120 | 188 |
| 5M rows with long text, Snappy | 65.6 | 149 | 2.3x | 330 | 451 |
| 5M rows with long text, Zstd | 108 | 197 | 1.8x | 336 | 387 |
| 5M rows with long text, not compressed | 55.3 | 130 | 2.4x | 322 | 444 |

## CSV files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 46.9 | 178 | 3.8x | 184 | 293 |
| Save 5M rows of numbers and short text | 112 | 227 | 2.0x | 300 | 390 |
| Open 5M rows of random numbers | 37.4 | 123 | 3.3x | 92 | 225 |
| Save 5M rows of random numbers | 98.3 | 190 | 1.9x | 139 | 248 |
| Open 5M rows with long text | 41.6 | 155 | 3.7x | 194 | 282 |
| Save 5M rows with long text | 109 | 221 | 2.0x | 323 | 429 |
| Open 3M rows of dates and quoted text | 51.2 | 288 | 5.6x | 156 | 254 |
| Save 3M rows of dates and quoted text | 122 | 232 | 1.9x | 234 | 319 |

## JSON files

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| Open 5M rows of numbers and short text | 115 | 225 | 2.0x | 300 | 298 |
| Save 5M rows of numbers and short text | 144 | 231 | 1.6x | 327 | 473 |
| Open 5M rows of random numbers | 66.7 | 117 | 1.8x | 118 | 232 |
| Save 5M rows of random numbers | 114 | 153 | 1.3x | 148 | 337 |
| Open 5M rows with long text | 98.9 | 192 | 1.9x | 350 | 294 |
| Save 5M rows with long text | 134 | 205 | 1.5x | 347 | 423 |
| Open 3M rows of dates and quoted text | 123 | 273 | 2.2x | 238 | 243 |
| Save 3M rows of dates and quoted text | 155 | 252 | 1.6x | 291 | 539 |

## 100 million rows with 1 GB of memory

Both were told to use about 1 GB.

| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |
|---|---:|---:|---:|---:|---:|
| **Totals for 200 cities** | **259** | **252** | **0.97x** | 83 | 82 |
| Filter by quantity | 282 | 322 | 1.1x | 86 | 93 |
| Totals for 5M customers | 2,252 | 2,562 | 1.1x | 586 | 1,376 |
| Count 78M different texts | 3,954 | 4,258 | 1.08x | 373 | 1,396 |
| Sort everything by price | 2,617 | 5,729 | 2.2x | 1,233 | 1,370 |
| Sort what's in order already | 2,430 | 2,562 | 1.05x | 1,010 | 1,304 |
| The 1M highest prices | 782 | 2,432 | 3.1x | 1,199 | 1,264 |
| Join with 50M rows, then totals | 2,824 | 3,125 | 1.1x | 386 | 1,300 |
