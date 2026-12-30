# bloodstream

Data files and queries for [Blood](https://github.com/anomalyco/blood): reads and writes Parquet, CSV
and JSON as Arrow, and filters, joins, groups and sorts on all your cores.

Blood's own `parquet` package can sum and filter a file but can't hand you its rows. `bloodstream` reads
Parquet into Blood's standard `arrow.RecordBatch`, so any package that speaks `arrow` can use the result.

**Early, like Blood itself.** Built and tested with Blood v0.0.26 on macOS arm64.

## Add it

`bloodstream` is a Git package: Blood fetches the source and compiles it into your program.

```sh
blood pkg add github:OWNER/bloodstream@v0.1.0 --caps=Fs,Scheduler
blood pkg add arrow
```

`Scheduler` lets `bloodstream` use all your cores, and `Fs` lets it use temporary files and write results. You need `arrow` as well if your code names its
types, such as `arrow.RecordBatch`.

## Use it

```blood
fn top_cities(path: str) -> arrow.RecordBatch
    needs { std.sys.Fs, std.tasks.Tasks }
    fails { std.sys.IoError, bloodstream.Error, bloodstream.parquet.Error, arrow.Error }
{
    let file = std.sys.Fs.mmap_ro_os(std.path.OsPath.from_str(path))?
    defer { let _ = try std.ReadMap.close(move file) }
    bloodstream.query(file.view_of(), bloodstream.Query {
        filter: .Some(bloodstream.when("amount", .Gt, .Int(100))),
        group: ["city"],
        aggs: [
            bloodstream.Agg { op: .Sum, column: "amount", name: "total" },
            bloodstream.Agg { op: .CountRows, name: "orders" },
        ],
        sort: [bloodstream.SortKey { column: "total", descending: true }],
        limit: .Some(10),
    })?
}
```

`query` reads as little of the file as it can: only the columns it needs, and only the row groups, and
pages if the file has a page index, that can hold a match. A `Query` can also have `joins`, `having` and `select`. `query_batch` runs the same
on a batch you already have.

Mapping the file lets every core read its own part. `std.sys.Fs.read` works too, but copies the
whole file into memory first.

Provide Blood's task pool in `main`:

```blood
pub fn main() -> u8 {
    provide { std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks } {
        try { print_cities("sales.parquet")?; 0u8 } catch { _ => 1u8 }
    }
}
```

Set `BLOOD_THREADS` to limit the threads. Results are the same whatever the number.

### Data bigger than memory

`query_each` runs a query on a Parquet file of any size and hands you the result a batch at a time.
`query_to` writes it to a Parquet, CSV or JSON file instead:

```blood
bloodstream.query_to(file.view_of(), q, bloodstream.StreamOptions {}, "by_city.parquet", .Parquet(bloodstream.WriteOptions {}))?

bloodstream.query_each(file.view_of(), q, bloodstream.StreamOptions { memory: 2 << 30 }) { move batch =>
    rows += batch.num_rows()
    true // false stops early
}?
```

Sorts, groups and joins that don't fit in `memory` move to temporary files in `temp_dir` (`/var/tmp`
unless you set it, or `C:\Windows\Temp` on Windows). `memory` is a target in bytes, not a hard cap. Left at 0, it's half the machine's
memory where that can be read (Linux, containers included), and 512 MB for each core elsewhere. To join with another file
that may be too big for memory, list it in `StreamOptions.joins`.

Without a `sort`, rows can come in any order once groups or joins spill.

| Function | Does |
|---|---|
| `query(file, query)`, `query_batch(batch, query)` | Filter, join, group, sort and limit in one go |
| `query_each(file, query, options, each)` | The same for files and results bigger than memory, a batch at a time |
| `query_to(file, query, options, path, format)` | The same, written to a file. Returns the number of rows |
| `read_parquet(file, columns)` | One batch per row group. Decodes only the columns you name; `[]` means all |
| `read_schema(file)` | The file's Arrow schema, without reading data |
| `write_parquet(batch, options)` | The bytes of a Parquet file. Snappy unless you pick `Zstd` or `Uncompressed` |
| `read_csv(file, options)`, `write_csv(batch, delimiter, header)` | CSV. Works out column types unless you give them |
| `read_json(file, columns)`, `write_json(batch)` | Newline-delimited JSON, or an array of objects when reading |
| `filter_batch(batch, filter)` | Rows that match. Build filters with `when`, `.All`, `.Any`, `.IsNull` and `.NotNull` |
| `concat(batches)` | Joins batches end to end |
| `take(array, rows)`, `take_batch(batch, rows)` | Picks rows by number |
| `sort_batch(batch, keys)`, `sort_indices(batch, keys)` | Stable sort by one or more columns |
| `group_by(batch, keys, aggs)` | `Count`, `CountRows`, `Sum`, `Mean`, `Min`, `Max` |
| `join(left, right, left_on, right_on, kind)` | `Inner` or `Left` hash join |

The writers return bytes. Save them with `std.sys.Fs.write_atomic`, for example:

```blood
std.sys.Fs.write_atomic("top.parquet", bloodstream.write_parquet(top)?)?
```

## Rules worth knowing

- Aggregates skip nulls. Null keys form their own group in `group_by`, and never match in `join`.
- `Sum` over integers fails with `Overflow` if the total doesn't fit in 64 bits.
- NaN sorts above every number, and `Min` and `Max` ignore it. They return `-0.0` as `0.0`.

## Limits

- **Parquet types:** integers, floats, decimals up to 38 digits, booleans, strings, binary, dates, times,
  timestamps, lists, structs and maps. A map reads as a list of key and value structs.
  `Float16`, enum, JSON and interval columns fail with an error, as do binary decimals wider than 16 bytes.
- **Parquet encodings:** all but the old `BIT_PACKED`. Codecs: Snappy, Gzip, Zstd or none. No LZ4, Brotli or LZO.
- **Writing Parquet:** dictionary and fixed-size list columns fail, and so do timestamps and times in
  seconds. A timestamp keeps whether it has a time zone, but not which.
- **CSV:** a quote in an odd place is an error, and lines can't end with a lone `\r`. Times of day, and
  times finer than a microsecond, stay text. Integers too big for 64 bits become floats unless you give a type.
- **CSV and JSON:** binary columns can't be written.
- **Checksums:** page CRCs aren't checked, so some corruption inside a page goes unnoticed.
- **Memory:** only `query_each` and `query_to` handle data that doesn't fit, and only from Parquet. They
  read whole row groups, so a file with huge ones needs more memory.
- **Platforms:** tested on macOS (Apple silicon) only. The code compiles for Linux and for Windows on x86-64
  and ARM64, but hasn't been run or timed there. Blood itself calls Windows experimental.
- **GPU:** not used. Blood's `gpu` package is an interface with a simulator behind it. Metal can be called
  through Blood's C interface, which nobody has tried here yet. It has no 64-bit floats, so sums of them would differ.
  More cores and memory are picked up without any setting.

## Checks

```sh
blood test .
python3 bench/check.py    # random queries, compared with DuckDB's answers
python3 bench/bench.py    # every job's time and peak memory next to DuckDB's
```

On an M1 Pro with 16 GB, `bloodstream` was faster than DuckDB 2.0.1 in 103 of 106 jobs. It took 2 to 15%
longer in the other three, which spend much of their time unpacking Snappy. It used less memory in 44, and up to
five times more in the worst. The data is made up, and DuckDB runs SQL from Python, so try your own.

On real data, New York's 19.7 million Uber and Lyft trips of January 2024 (`fhvhv_tripdata_2024-01.parquet`),
it gave the same answers in all 13 queries tried. It was 3 to 61% faster in 11, level in one, and took 6% longer
in one.

`bench.py` exits with 1 if a job falls behind DuckDB, or is much slower than in `bench/results.json`.
The scripts need `blood` on the `PATH`, and Python with `duckdb`, `numpy` and `pyarrow`.

## Licence

MIT, see [LICENSE](LICENSE).

The files in `parquet/`, except `column.blood`, are adapted from Blood's `parquet` package. See
[LICENSE-BLOOD](LICENSE-BLOOD) (MIT, Copyright (c) 2026 Anomaly).
