# bloodstream

Parquet to Arrow for [Blood](https://github.com/anomalyco/blood), plus sort, group-by and join.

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
fn sales_by_city(path: str) -> arrow.RecordBatch
    needs { std.sys.Fs, std.tasks.Tasks }
    fails { std.sys.IoError, bloodstream.Error, bloodstream.parquet.Error, arrow.Error }
{
    let file = std.sys.Fs.mmap_ro_os(std.path.OsPath.from_str(path))?
    defer { let _ = try std.ReadMap.close(move file) }
    let sales = bloodstream.concat(bloodstream.read_parquet(file.view_of(), ["city", "amount"])?)?
    let totals = bloodstream.group_by(sales, ["city"], [
        bloodstream.Agg { op: .Sum, column: "amount", name: "total" },
        bloodstream.Agg { op: .CountRows, name: "orders" },
    ])?
    bloodstream.sort_batch(totals, [bloodstream.SortKey { column: "total", descending: true }])?
}
```

Mapping the file lets every core read its own part. `std.sys.Fs.read` works too, but copies the
whole file into memory first.

Provide Blood's task pool in `main`:

```blood
pub fn main() -> u8 {
    provide { std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks } {
        try { print_sales("sales.parquet")?; 0u8 } catch { _ => 1u8 }
    }
}
```

Set `BLOOD_THREADS` to limit the threads. Results are the same whatever the number.

| Function | Does |
|---|---|
| `read_parquet(file, columns)` | One batch per row group. Decodes only the columns you name; `[]` means all |
| `read_schema(file)` | The file's Arrow schema, without reading data |
| `concat(batches)` | Joins batches end to end |
| `take(array, rows)`, `take_batch(batch, rows)` | Picks rows by number |
| `sort_batch(batch, keys)`, `sort_indices(batch, keys)` | Stable sort by one or more columns |
| `group_by(batch, keys, aggs)` | `Count`, `CountRows`, `Sum`, `Mean`, `Min`, `Max` |
| `join(left, right, left_on, right_on, kind)` | `Inner` or `Left` hash join |

To filter rows, use `arrow.filter_batch`.

## Rules worth knowing

- Aggregates skip nulls. Null keys form their own group in `group_by`, and never match in `join`.
- `Sum` over integers fails with `Overflow` if the total doesn't fit in 64 bits.
- NaN sorts above every number, and `Min` and `Max` ignore it. They return `-0.0` as `0.0`.

## Limits

- **Types:** integers, floats, booleans, strings, binary, dates, times and timestamps. Decimals,
  `INT96`, fixed-length binary and nested columns fail with an error.
- **Encodings:** plain, dictionary, RLE booleans and `DELTA_BINARY_PACKED`. Codecs: Snappy, Gzip, Zstd or none.
- **Checksums:** page CRCs aren't checked, so some corruption inside a page goes unnoticed.
- **Memory:** the whole file and result must fit.

## Licence

The files in `parquet/`, except `column.blood`, are adapted from Blood's `parquet` package. See
[LICENSE-BLOOD](LICENSE-BLOOD) (MIT, Copyright (c) 2026 Anomaly).
