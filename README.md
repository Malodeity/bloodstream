# bloodstream

Data files and queries for [Blood](https://github.com/anomalyco/blood): reads and writes Parquet, CSV
and JSON as Arrow, and filters, joins, groups and sorts on all your cores.

Blood's own `parquet` package can sum and filter a file but can't hand you its rows. `bloodstream` reads
Parquet into Blood's standard `arrow.RecordBatch`, so any package that speaks `arrow` can use the result.

**Early, like Blood itself.** Built and tested with Blood v0.0.26 on macOS arm64.

## Add it

`bloodstream` is a Git package: Blood fetches the source and compiles it into your program.

```sh
blood pkg add github:OWNER/bloodstream@v0.1.0 --caps=Scheduler
blood pkg add arrow
```

`--caps=Scheduler` lets `bloodstream` use all your cores. You need `arrow` as well if your code names its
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

`query` reads as little of the file as it can: only the columns it needs, and only the row groups that
can hold a match. A `Query` can also have `joins`, `having` and `select`. `query_batch` runs the same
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

| Function | Does |
|---|---|
| `query(file, query)`, `query_batch(batch, query)` | Filter, join, group, sort and limit in one go |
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
- **Memory:** the whole file and result must fit.

## Licence

MIT, see [LICENSE](LICENSE).

The files in `parquet/`, except `column.blood`, are adapted from Blood's `parquet` package. See
[LICENSE-BLOOD](LICENSE-BLOOD) (MIT, Copyright (c) 2026 Anomaly).
