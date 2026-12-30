<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/bloodstream-dark.svg">
  <img src="docs/assets/bloodstream.svg" alt="bloodstream" width="440">
</picture>

**A data library for the [Blood](https://github.com/anomalyco/blood) programming language.**

[![tests](https://github.com/Malodeity/bloodstream/actions/workflows/tests.yml/badge.svg)](https://github.com/Malodeity/bloodstream/actions/workflows/tests.yml)

</div>

[Blood](https://blood-lang.org) is a new, very fast language for building anything: apps, websites, command-line
tools and more. `bloodstream` is a library for it that makes it good at **working with data**.

Give it a Parquet, CSV or JSON file, say what you want to know, and get the answer back. It's like having a small
database engine inside your own program, with nothing to set up.

## Why it exists

Most data work starts with opening a file and asking it questions. Which city sold the most? What were the ten
biggest orders? How do these two tables fit together?

In Python you'd reach for pandas or DuckDB. Blood had no library like that for data files. Its own `parquet` package can add up and
filter a file, but it can't hand you the rows or join two tables. `bloodstream` fills that gap, so you can use Blood
for data engineering, data analysis and data science.

## What it does

- **Reads and writes** Parquet, CSV and JSON.
- **Answers questions:** filter, group, add up, sort and join.
- **Handles files bigger than your memory**, by working through them a part at a time.
- **Uses all your processor's cores** without any setting.
- **Works with other packages**, since it gives you Blood's standard Arrow tables.

## Try it

First, [install Blood](https://github.com/anomalyco/blood#get-started). Then make a project and add `bloodstream`:

```sh
blood new sales && cd sales
blood pkg add github:Malodeity/bloodstream@v0.4.2 --caps=Fs,Scheduler
```

`--caps` gives it two permissions: `Fs` to use files, and `Scheduler` to use all your cores.

Save this as `sales.csv`:

```csv
city,amount
Paris,120
Lagos,340
Paris,80
Tokyo,210
Lagos,60
```

And replace what's in `main.blood` with this:

```blood
namespace sales

pub fn main() -> u8 {
    provide { std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks } {
        try {
            let file = std.sys.Fs.read("sales.csv")?
            let table = bloodstream.concat(bloodstream.read_csv(file)?)?

            // Total sales for each city, biggest first.
            let answer = bloodstream.query_batch(table, bloodstream.Query {
                group: ["city"],
                aggs: [bloodstream.Agg { op: .Sum, column: "amount", name: "total" }],
                sort: [bloodstream.SortKey { column: "total", descending: true }],
            })?

            std.sys.Stdio.write_out(bloodstream.write_json(answer)?)?
            0u8
        } catch {
            _ => { std.sys.Stdio.eprintln("That didn't work. Is sales.csv in this folder?"); 1u8 }
        }
    }
}
```

Then `blood run` prints:

```json
{"city":"Lagos","total":400}
{"city":"Tokyo","total":210}
{"city":"Paris","total":200}
```

## Bigger files

For Parquet files, use `query`. It only reads the parts of the file that your question needs:

```blood
let file = std.sys.Fs.mmap_ro_os(std.path.OsPath.from_str("orders.parquet"))?
defer { let _ = try std.ReadMap.close(move file) }

let top = bloodstream.query(file.view_of(), bloodstream.Query {
    filter: .Some(bloodstream.when("amount", .Gt, .Int(100))),
    sort: [bloodstream.SortKey { column: "amount", descending: true }],
    limit: .Some(10),
})?
```

| If you want to | Use |
|---|---|
| Ask a question of a Parquet file | `query` |
| Ask a question of a table you already have | `query_batch` |
| Work with a file bigger than your memory | `query_each` or `query_to` |
| Do that with a big CSV or JSON file | `query_text_each` or `query_text_to` |
| Open a file and get its rows | `read_table`, `read_csv` or `read_json` |
| Save a table to a file | `write_to` |

[All functions and options are here](docs/details.md).

## How fast is it?

We compare it with [DuckDB](https://duckdb.org), a popular and very fast tool for this kind of work. On an
M1 Pro MacBook with 16 GB of memory, `bloodstream` was faster in 104 of 106 jobs. A few of them, in milliseconds:

| Job | bloodstream | DuckDB |
|---|---:|---:|
| Read 15 million rows from Parquet | 97 | 237 |
| Read a big CSV file | 47 | 181 |
| Join 5 million rows with 1 million | 14 | 46 |
| Sort 15 million rows | 486 | 579 |
| Filter by two conditions (our slowest against DuckDB) | 83 | 66 |

**[See all 106 comparisons](docs/benchmarks.md)**, with memory use.

It gives the same answers too: we check it against DuckDB with thousands of random questions, and with 19.7 million
real New York taxi trips.

These are our own tests, mostly on made-up data and on one computer, and DuckDB was called from Python. So try your
own files. [More on the tests, and how to run them](docs/details.md#checks).

## Good to know

- **It's early**, like Blood itself. Expect changes, and don't rely on it for anything important yet.
- **It works on Mac, Linux and Windows.** Every change is tested on all three, with Blood v0.0.27. The speeds above
  are from a Mac.
- **A few things don't work yet.** [Here's the checklist](docs/details.md#limits).
- **There's a second version**, `with-c`, that opens some files a bit faster but is harder to set up. Most
  people don't need it. [Here's the difference](docs/details.md#two-versions).

## Found a problem?

[Open an issue](https://github.com/Malodeity/bloodstream/issues). A small file that shows the problem helps a lot.

## Licence

MIT, see [LICENSE](LICENSE).

The files in `parquet/`, except `column.blood`, are adapted from Blood's `parquet` package. See
[LICENSE-BLOOD](LICENSE-BLOOD) (MIT, Copyright (c) 2026 Anomaly). `parquet/unsnap.blood`, and `unsnap/unsnap.c`
on `with-c`, are adapted from Google's Snappy, under the BSD licence in [LICENSE-SNAPPY](LICENSE-SNAPPY).
