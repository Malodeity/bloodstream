# bloodstream in detail

New here? Start with the [README](../README.md).

- [All functions](#all-functions)
- [Data bigger than memory](#data-bigger-than-memory)
- [Rules worth knowing](#rules-worth-knowing)
- [Limits](#limits)
- [Two versions](#two-versions)
- [Checks](#checks)

## All functions

| Function | Does |
|---|---|
| `query(file, query)`, `query_batch(batch, query)` | Filter, join, group, sort and limit in one go |
| `query_each(file, query, options, each)` | The same for files and results bigger than memory, a batch at a time |
| `query_to(file, query, options, path, format)` | The same, written to a file. Returns the number of rows |
| `read_parquet(file, columns)` | One batch per row group. Decodes only the columns you name; `[]` means all |
| `read_table(file, columns)` | The same in one batch, with about half the memory of a `concat` |
| `read_schema(file)` | The file's Arrow schema, without reading data |
| `write_parquet(batch, options)` | The bytes of a Parquet file. Snappy unless you pick `Zstd` or `Uncompressed` |
| `read_csv(file, options)`, `write_csv(batch, delimiter, header)` | CSV. Works out column types unless you give them |
| `read_json(file, columns)`, `write_json(batch)` | Newline-delimited JSON, or an array of objects when reading |
| `write_to(batch, path, format)` | Writes a Parquet, CSV or JSON file without holding all its bytes in memory |
| `query_text_each(file, text, query, options, each)` | `query_each` for a CSV or JSON file of any size |
| `query_text_to(file, text, query, options, path, format)` | `query_to` for a CSV or JSON file of any size |
| `text_to_parquet(file, text, path, options)` | Turns a CSV or JSON file of any size into Parquet. Worth it if you'll ask it many questions |
| `filter_batch(batch, filter)` | Rows that match. Build filters with `when`, `.All`, `.Any`, `.IsNull` and `.NotNull` |
| `concat(batches)` | Joins batches end to end |
| `take(array, rows)`, `take_batch(batch, rows)` | Picks rows by number |
| `sort_batch(batch, keys)`, `sort_indices(batch, keys)` | Stable sort by one or more columns |
| `group_by(batch, keys, aggs)` | `Count`, `CountRows`, `Sum`, `Mean`, `Min`, `Max` |
| `join(left, right, left_on, right_on, kind)` | `Inner` or `Left` hash join |

`write_to` saves a batch straight to a file. The other writers return bytes.

Set `BLOOD_THREADS` to limit the threads. Results are the same whatever the number.

## Data bigger than memory

`query_each` runs a query on a Parquet file of any size and hands you the result a batch at a time.
`query_to` writes it to a Parquet, CSV or JSON file instead:

```blood
bloodstream.query_to(file.view_of(), q, bloodstream.StreamOptions {}, "by_city.parquet", .Parquet(bloodstream.WriteOptions {}))?

bloodstream.query_each(file.view_of(), q, bloodstream.StreamOptions { memory: 2 << 30 }) { move batch =>
    rows += batch.num_rows()
    true // false stops early
}?
```

For a CSV or JSON file, use `query_text_each` or `query_text_to` and say what kind it is:

```blood
bloodstream.query_text_to(file.view_of(), .Csv(bloodstream.CsvOptions {}), q, bloodstream.StreamOptions {}, "by_city.csv", .Csv(','))?
```

If the file doesn't fit in memory, the columns that the query needs go through a temporary file.

Sorts, groups and joins that don't fit in `memory` move to temporary files in `temp_dir` (`/var/tmp`
unless you set it, or `C:\Windows\Temp` on Windows). `memory` is a target in bytes, not a hard cap. Left at 0, it's half the machine's
memory where that can be read (Linux, containers included), and 512 MB for each core elsewhere. To join with another file
that may be too big for memory, list it in `StreamOptions.joins`.

Without a `sort`, rows can come in any order once groups or joins spill.

## Rules worth knowing

- Aggregates skip nulls. Null keys form their own group in `group_by`, and never match in `join`.
- `Sum` over integers fails with `Overflow` if the total doesn't fit in 64 bits.
- NaN sorts above every number, and `Min` and `Max` ignore it. They return `-0.0` as `0.0`.

## Limits

Fixed so far:

- [x] **Files with long texts** open. Pages over 64 MB used to be refused, and DuckDB writes those.
- [x] **Over 2 GB of text** in one column works, and so do blocks of over 67 million rows.
- [x] **Broken files that claim absurd sizes** give an error. They used to crash the program.
- [x] **Joins** work if keys are whole numbers of different sizes, or times whose zones have different names.
- [x] **Times of day** can be filtered with text such as `08:30`.
- [x] **Big CSV and JSON files** can be queried in one step, with `query_text_each` and `query_text_to`.
- [x] **Unusual column types** (half-precision numbers, intervals, enums, JSON) now open.
- [x] **LZ4 and Brotli files** now open.
- [x] **Damaged files** are noticed, if the file has checksums. You get an error, not wrong numbers.
- [x] **Saving** dictionary columns, fixed-size lists, times in seconds and dates in milliseconds now works.
- [x] **Time zones** keep their name, such as `Europe/Paris`.
- [x] **Binary data** can be saved to CSV and JSON, as base64 text.
- [x] **Messy CSV files** now open: quotes in the middle of a value, and line ends from old Macs. Times of day are
  recognised.
- [x] **Parquet files made of one huge block** can be queried without loading all of it.
- [x] **Linux and Windows:** every change is now tested there too.

Still open:

| What | What happens now | Why |
|---|---|---|
| Decimals with more than 38 digits | An error | Blood's Arrow package has no type that big |
| Files packed with LZO | An error | It's very rare, and Blood has no code for it |
| Saving durations | An error | Parquet has no such type |
| Nested columns (lists, structs) in a huge block | Read whole, so they need more memory | Rows are harder to find in them |
| CSV times finer than a microsecond | Stay text | Rounding them would lose digits |
| Graphics cards (GPU) | Not used | In our trials on a Mac, a GPU grouped numbers 2 to 3 times faster than a simple loop on the processor. But everyone who uses `bloodstream` would have to allow C code, and Macs' GPUs have no 64-bit floating-point numbers |

A few things are choices, not gaps: whole numbers too big for 64 bits become floating-point numbers in
CSV unless you give a type, and a map column reads as a list of key and value pairs.

## Two versions

Both have the same functions and give the same answers. They only differ in how they unpack Snappy, which most
Parquet files use.

| | `main` | `with-c` |
|---|---|---|
| Written in | Blood only | Blood, and one C file |
| Good for | Nearly everyone | Lots of varied text in Snappy files |
| Also needs | Nothing | `--allow-ffi`, a C compiler, and `bloodstream.parquet.Fast` in `needs` and `provide` |

Why: Blood's own Snappy unpacker is quick, but on varied text Google's method is quicker. It finds the next
instruction before it finishes the current copy, with fewer branches for the processor to guess wrong. `with-c` has
that loop, rewritten from Google's C++ in C. On one core of an M1 Pro it unpacked a column of long text at
3.8 GB/s against 2.6. On regular data Blood's is the faster one: 2.4 GB/s against 1.6 for a column of ids. For
whole queries, that made `with-c` 1 to 12% faster in four that use text, and 9% slower at reading plain columns.

```sh
blood pkg add github:Malodeity/bloodstream --branch with-c --caps=Fs,Scheduler --allow-ffi
```

```blood
provide { std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks, bloodstream.parquet.Fast } { .. }
```

## Checks

```sh
blood test .
python3 bench/check.py    # random queries, compared with DuckDB's answers
python3 bench/bench.py    # every job's time and peak memory next to DuckDB's
python3 bench/table.py    # write the saved results to docs/benchmarks.md
```

On an M1 Pro with 16 GB, `bloodstream` was faster than DuckDB 2.0.1 in 104 of 106 jobs, and took 3 to 17%
longer in the other two. It used less memory in 73, and up to 1.7 times more in the worst. The Mac counts
big blocks that a program has freed but not handed back. Without those it used less in 98, and up to 1.6 times
more. The data is made up, and DuckDB runs SQL from Python, so try your own. [All 106 results are here](benchmarks.md).

On real data, New York's 19.7 million Uber and Lyft trips of January 2024 (`fhvhv_tripdata_2024-01.parquet`),
it gave the same answers in all 13 queries tried. It was 4 to 93% faster in 11, level in one, and took 5% longer
in one. A question about the same trips as a 2.9 GB CSV file took 0.6 seconds, against 1.4 for DuckDB.

`bench.py` exits with 1 if a job falls behind DuckDB, or is much slower than in `bench/results.json`.
The scripts need `blood` on the `PATH`, and Python with `duckdb`, `numpy` and `pyarrow`.
