#!/usr/bin/env python3
"""Write docs/benchmarks.md from the results that `bench.py --save` keeps, so that its numbers are never typed by hand."""
import json, os

import bench

HERE = bench.build.HERE
SECTIONS = {
    "read": ("Opening Parquet files", "Every row and column, into memory."),
    "query": ("Questions about a Parquet file", "One file of 10 million sales. Opening it is part of the time."),
    "group": ("Grouping", "On tables that are in memory already. Each has totals for every group."),
    "sort": ("Sorting", "On tables that are in memory already."),
    "join": ("Joining two tables", "On tables that are in memory already."),
    "odd": ("Unusual files", "Mostly empty columns, thousands of columns, or files in tiny pieces."),
    "write": ("Saving Parquet files", "5 million rows each."),
    "csv": ("CSV files", ""),
    "json": ("JSON files", ""),
    "big": ("100 million rows with 1 GB of memory", "Both were told to use about 1 GB."),
}
FILES = {"BL": "5M rows of numbers and short text", "BU": "5M rows of random numbers", "BH": "5M rows with long text", "BM2": "3M rows of dates and quoted text"}
PLAIN = {
    "read 5M": "5M rows", "read 15M": "15M rows", "read snappy": "4M rows of web visits, Snappy", "read zstd": "The same, Zstd",
    "read uncompressed": "The same, not compressed",
    "narrow range": "A range of 10,000 ids", "group cities": "Totals for 200 cities", "filter+group": "Filter, then totals for each city",
    "group 100K+top": "The 10 best of 100,000 customers", "top 100": "The 100 highest prices", "text equals": "All sales in one city",
    "join+group": "Join with customers, then totals for each segment", "having": "Customers with more than 130 orders",
    "day range+group": "Totals for each day since a date", "two filters": "Filter by two conditions, keep long text",
    "either filter": "Filter by either of two conditions, then count", "null+group text": "Rows without a note, by city",
    "big join": "Join with 3M rows, then totals", "left join top": "Left join, keep the last 20", "no group": "Totals of the whole file",
    "group text+int": "Totals for each city and quantity", "group 3M notes": "The 10 most common of 3M notes", "top 10 text": "First 10 rows by text",
    "group int": "1,000 numbers", "group text": "200 short texts", "group int+text": "A number and a text together", "group unique": "5M groups, all different, in order",
    "group hashed": "5M groups, all different, at random", "group 2.5M ids": "2.5M ids", "group 500K text": "500,000 texts", "group long text": "1M longer texts",
    "group 1M rows": "1M rows, 5,000 groups", "group 15M rows": "15M rows, 3M groups", "group random text": "500,000 random texts", "group URLs": "200,000 web addresses",
    "group 64-bit ids": "300,000 very large ids", "six totals by skewed keys": "Six totals, a few groups with most rows", "six totals by null keys": "Six totals, some keys missing",
    "six totals by two keys": "Six totals by two keys", "six totals by city": "Six totals by city", "six totals by day+flag": "Six totals by day and flag",
    "min/max of text": "First and last text of each group", "min/max of URL by city": "First and last web address of each city",
    "sort float": "5M fractions", "sort int": "5M whole numbers", "sort text": "5M short texts", "sort 500K text": "5M rows, 500,000 texts", "sort 1M rows": "1M rows",
    "sort long text": "5M longer texts", "sort 15M rows": "15M rows", "sort random text": "4M random texts", "sort price": "4M prices", "sort city": "4M rows by city",
    "join small": "5M rows with 1,000", "join 1M": "5M rows with 1M", "join long text": "By longer text", "join sparse ids": "By ids with gaps",
    "join random text": "By random text", "join URLs": "By web address",
    "3000 columns: pick 3": "3,000 columns: pick 3", "3000 columns: read": "3,000 columns: read all", "3000 columns: filter": "3,000 columns: filter",
    "30K row groups: read": "30,000 tiny pieces: read", "30K row groups: group": "30,000 tiny pieces: group", "30K row groups: filter": "30,000 tiny pieces: filter",
    "page index: 100K rows": "Find 100,000 of 20M rows", "page index: one row": "Find one of 20M rows",
    "100M rows, 1 GB: group city": "Totals for 200 cities", "100M rows, 1 GB: filter rows": "Filter by quantity", "100M rows, 1 GB: group 5M": "Totals for 5M customers",
    "100M rows, 1 GB: group 78M text": "Count 78M different texts", "100M rows, 1 GB: sort all": "Sort everything by price", "100M rows, 1 GB: sort sorted": "Sort what's in order already",
    "100M rows, 1 GB: top 1M": "The 1M highest prices", "100M rows, 1 GB: join 50M": "Join with 50M rows, then totals",
}


def plain(j):
    words = j.name.split()
    if j.group in ("write", "csv", "json"):
        what = FILES[words[1]]
        return what + {"none": ", not compressed", "snappy": ", Snappy", "zstd": ", Zstd"}[words[2]] if j.group == "write" else f"{'Open' if words[0] == 'read' else 'Save'} {what}"
    return PLAIN.get(j.name) or j.name[0].upper() + j.name[1:]


def ms(x):
    return f"{x:,.0f}" if x >= 100 else f"{x:.1f}"


def main():
    saved = json.load(open(bench.SAVED))
    jobs = bench.jobs()
    assert {j.name for j in jobs} == set(saved), "run bench.py --big --save first"
    ahead = sum(r["ms"] <= r["duck_ms"] for r in saved.values())
    lean = sum(r["mb"] <= r["duck_mb"] for r in saved.values())
    out = [f"""# All {len(jobs)} comparisons with DuckDB

`bloodstream` was faster in **{ahead} of {len(jobs)}** jobs, and used less memory in {lean}.

Times are in milliseconds, so lower is better. "Faster" is how many times faster `bloodstream` was. The jobs where DuckDB
won are in **bold**. Memory is the most that each used at any moment, in megabytes.

Measured on one computer, an M1 Pro MacBook with 8 cores and 16 GB, with made-up data and DuckDB 2.0.1 called from
Python. Every job ran several times, and the best time counts. [How to run them yourself](details.md#checks).
"""]
    for group, (title, note) in SECTIONS.items():
        out.append(f"## {title}\n" + (f"\n{note}\n" if note else ""))
        out.append("| Job | bloodstream | DuckDB | Faster | Memory | DuckDB's memory |\n|---|---:|---:|---:|---:|---:|")
        for j in jobs:
            if j.group != group:
                continue
            r = saved[j.name]
            times = f"{r['duck_ms'] / r['ms']:.2f}x" if r["duck_ms"] / r["ms"] < 1.1 else f"{r['duck_ms'] / r['ms']:.1f}x"
            row = [plain(j), ms(r["ms"]), ms(r["duck_ms"]), times, f"{r['mb']:,}", f"{r['duck_mb']:,}"]
            if r["ms"] > r["duck_ms"]:
                row[:4] = [f"**{x}**" for x in row[:4]]
            out.append("| " + " | ".join(row) + " |")
        out.append("")
    with open(os.path.join(HERE, "..", "docs", "benchmarks.md"), "w") as f:
        f.write("\n".join(out).rstrip() + "\n")
    names = [(j.group, plain(j)) for j in jobs]
    assert len(set(names)) == len(names) and {j.group for j in jobs} == set(SECTIONS)
    print(f"docs/benchmarks.md: {len(jobs)} jobs")


if __name__ == "__main__":
    main()
