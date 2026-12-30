#!/usr/bin/env python3
"""Random queries over random files, answered by bloodstream and by DuckDB, which must agree.

    python3 bench/check.py [SEED] [COUNT]

The files have every column type. Some are mostly nulls, some have tiny row groups, and some are sorted
and split into small pages with a page index. Every query runs four ways: from the file, from memory,
and streamed with two memory limits so small that it has to spill to disk.
"""
import random, subprocess, sys, math, os, collections
from concurrent.futures import ThreadPoolExecutor
import build
import decimal

D = decimal.Decimal
decimal.getcontext().prec = 60
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.ipc as ipc, numpy as np, duckdb, datetime as dt, tempfile

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 1
COUNT = int(sys.argv[2]) if len(sys.argv) > 2 else 200
r = random.Random(SEED)
noise = np.random.default_rng(SEED)
TEMP = tempfile.TemporaryDirectory()
Q = TEMP.name + "/"


def tab(n, seed):
    g = random.Random(seed)
    N = lambda f, p=0.15: [None if g.random() < p else f(i) for i in range(n)]
    return pa.table(
        {
            "id": pa.array(range(n), pa.int64()),
            "k": pa.array(N(lambda i: g.randrange(30)), pa.int32()),
            "srt": pa.array([i // 7 - 100 for i in range(n)], pa.int64()),
            "i16": pa.array(N(lambda i: g.randrange(-300, 300)), pa.int16()),
            "u8": pa.array(N(lambda i: g.randrange(256)), pa.uint8()),
            "u64": pa.array(N(lambda i: g.choice([0, 5, 2**63, 2**64 - 1, g.randrange(1000)])), pa.uint64()),
            "f64": pa.array(
                N(lambda i: g.choice([float("nan"), 0.0, -0.0, float("inf"), -float("inf"), g.uniform(-50, 50), g.randrange(-9, 9)])), pa.float64()
            ),
            "f32": pa.array(N(lambda i: g.choice([float("nan"), 1.5, g.randrange(-50, 50) / 4])), pa.float32()),
            "s": pa.array(N(lambda i: g.choice(["", "a", "ab", "abc", "Paris", "São", "zz", "a\0"]) + g.choice(["", "1", "22"])), pa.string()),
            "long": pa.array([f"https://example.com/{i//50:06d}/{g.randrange(9)}" for i in range(n)], pa.string()),
            "b": pa.array(N(lambda i: g.random() < 0.5), pa.bool_()),
            "day": pa.array(N(lambda i: 19000 + i // 40), pa.int32()).cast(pa.date32()),
            "tms": pa.array(N(lambda i: 1_700_000_000_000 + i * 3_600_500), pa.int64()).cast(pa.timestamp("ms")),
            "tns": pa.array(N(lambda i: 1_700_000_000_000_000_001 + i * 3_600_000_000_000), pa.int64()).cast(pa.timestamp("ns")),
            "d9": pa.array(N(lambda i: D(g.randrange(-3000, 3000)).scaleb(-2)), pa.decimal128(9, 2)),
            "d18": pa.array(N(lambda i: D(g.choice([10**18 - 1, 1 - 10**18, g.randrange(-(10**6), 10**6)])).scaleb(-4)), pa.decimal128(18, 4)),
            "d30": pa.array(
                N(lambda i: D(g.choice([10**29, -(10**29), g.randrange(-3000, 3000), g.randrange(-50, 50) * 10**6])).scaleb(-6)), pa.decimal128(30, 6)
            ),
            "fsb": pa.array(N(lambda i: bytes([g.randrange(3), 7, g.randrange(200)])), pa.binary(3)),
            "li": pa.array(N(lambda i: [g.randrange(9) for _ in range(g.randrange(4))]), pa.list_(pa.int64())),
            "st": pa.array(N(lambda i: {"p": g.randrange(9), "q": "x" * g.randrange(4)}), pa.struct([("p", pa.int64()), ("q", pa.string())])),
            "none": pa.nulls(n, pa.int64()),
        }
    )


sizes = [0, 1, 700, 700, 5000, 5000, 9000, 9000, 9000]
files = []


def reshape(t, shape):
    if shape == "nulls":
        for i, f in enumerate(t.schema):
            share = r.choice([0, 0.5, 0.9, 0.99, 1])
            if share and f.name != "id":
                kept = pa.array(np.arange(t.num_rows), mask=noise.random(t.num_rows) < share)
                t = t.set_column(i, f.name, t.column(i).combine_chunks().take(kept))
    if shape == "pages":
        t = t.sort_by(r.choice(["k", "i16", "u64", "s", "long", "day", "tms", "d18", "srt"]))
    return t


def options(shape):
    if shape == "pages":
        return dict(
            write_page_index=True, data_page_size=r.choice([200, 2000]), write_batch_size=r.choice([20, 150]), row_group_size=r.choice([1500, 10**6])
        )
    return dict(row_group_size=r.choice([7, 60, 333, 1000, 4000]), write_statistics=r.random() < 0.8)


for i, n in enumerate(sizes):
    shape = ["plain", "nulls", "pages"][i % 3]
    t = reshape(tab(n, SEED * 100 + i), shape)
    p = f"{Q}{i}.parquet"
    pq.write_table(t, p, **options(shape))
    files.append((p, t))
rt = pa.table(
    {
        "k": pa.array([i % 25 for i in range(40)] + [None], pa.int32()),
        "id": pa.array([i * 3 for i in range(41)], pa.int64()),
        "name": pa.array([f"n{i%7}" for i in range(41)]),
    }
)
pq.write_table(rt, Q + "r.parquet")
OPS = {"eq": "=", "ne": "<>", "lt": "<", "le": "<=", "gt": ">", "ge": ">="}


def leaf(names):
    c = r.choice(names)
    x = r.random()
    if c in ("fsb", "li", "st"):
        w = r.choice(["null", "notnull"])
        return [w, c], f'"{c}" is {"" if w=="null" else "not "}null'
    if x < 0.12:
        w = r.choice(["null", "notnull"])
        return [w, c], f'"{c}" is {"" if w=="null" else "not "}null'
    op = r.choice(list(OPS))
    q = f'"{c}"'
    if c in ("k", "i16", "u8", "srt", "id", "u64", "none", "cnt", "tot"):
        if r.random() < 0.25 and c != "u64":
            v = r.choice([2.5, -3.0, 1e30, -1e30, 7.0, 99.99, -0.5, float("nan")])
            s = "nan" if v != v else repr(v)
            return ["cmp", c, op, "f", s], f"{q}::double {OPS[op]} '{s}'::double"
        v = r.choice([-5, 0, 5, 12, 255, 256, 40000, -400, 2**62, r.randrange(-100, 1500)])
        return ["cmp", c, op, "i", str(v)], f"{q}::hugeint {OPS[op]} {v}"
    if c in ("d9", "d18", "d30", "td", "mx3"):
        k = r.choice("ift")
        v = r.choice(
            {
                "i": ["0", "3", "-7", "100000000000000", "99999999999999999"],
                "f": ["0.5", "-12.25", "3.005", "1e20", "-1e30", "0.1"],
                "t": ["0.00", "-1.50", "12.345", "99999999999999.9999", "1e-3", "100000000000000000000000.000000"],
            }[k]
        )
        return ["cmp", c, op, k, v], (
            f"{q}::decimal(38,8) {OPS[op]} {D(v):f}::decimal(38,8)" if abs(D(v)) < 10**29 else f"{q}::double {OPS[op]} {v}::double"
        )
    if c in ("f64", "f32"):
        v = r.choice([0.0, -0.0, 1.5, float("nan"), float("inf"), 12.25, -7.0])
        s = "nan" if v != v else repr(v)
        return ["cmp", c, op, "f", s], f"{q}::double {OPS[op]} '{s}'::double"
    if c in ("s", "long"):
        v = r.choice(["", "a", "ab1", "Paris", "São", "zzz", "https://example.com/000050", "https://example.com/000003/4"])
        return ["cmp", c, op, "t", v], f"{q} {OPS[op]} '{v}'"
    if c == "b":
        v = r.choice(["true", "false"])
        return ["cmp", c, op, "b", v], f"{q} {OPS[op]} {v}"
    if c == "day":
        v = r.choice(["2022-01-08", "2022-05-01", "1999-01-01", "9999-12-31"])
        return ["cmp", c, op, "t", v], f"{q} {OPS[op]} date '{v}'"
    v = r.choice(["2023-11-20", "2023-11-14T22:13:20Z", "2024-02-01T00:00:00.5Z", "1999-01-01"])
    return ["cmp", c, op, "t", v], f"{q}::timestamp_ns {OPS[op]} '{v.replace('T',' ').replace('Z','')}'::timestamp_ns"


def filt(names, d=0):
    if d > 2 or r.random() < 0.55:
        return leaf(names)
    k = r.choice(["all", "any"])
    n = r.choice([0, 1, 2, 2, 3])
    fs = [filt(names, d + 1) for _ in range(n)]
    return [k, str(n)] + sum((f[0] for f in fs), []), (
        "(" + (" and " if k == "all" else " or ").join(f[1] for f in fs) + ")" if n else ("true" if k == "all" else "false")
    )


def norm(v):
    if isinstance(v, D):
        return ("d", v.normalize() + 0)
    if isinstance(v, list):
        return tuple(map(norm, v))
    if isinstance(v, dict):
        return tuple(map(norm, v.values()))
    if isinstance(v, float):
        return "nan" if v != v else (0.0 if v == 0 else float(f"{v:.9g}"))
    if isinstance(v, int) and not isinstance(v, bool):
        return v
    if hasattr(v, "value"):
        return ("t", v.value)
    if isinstance(v, dt.datetime):
        return ("t", int((v - dt.datetime(1970, 1, 1)).total_seconds() * 1000) * 10**6)
    return v


def rows(t):
    return (
        list(
            zip(
                *[
                    map(
                        norm,
                        (
                            t.column(i).cast(pa.timestamp("ns")).cast(pa.int64()).to_pylist()
                            if pa.types.is_timestamp(t.schema.field(i).type)
                            else t.column(i).to_pylist()
                        ),
                    )
                    for i in range(t.num_columns)
                ]
            )
        )
        if t.num_columns
        else [()] * t.num_rows
    )


def make():
    p, t = r.choice(files)
    names = t.column_names
    a = []
    w = ""
    frm = f"m{[f[0] for f in files].index(p)} t"
    ordered = True
    if r.random() < 0.75:
        f, sql = filt(names)
        a += ["where"] + f
        w = " where " + sql
    x = r.random()
    q = None
    if x < 0.35:
        g = r.sample(["k", "s", "b", "day", "u8", "long", "d9", "d18", "d30", "fsb"], r.choice([0, 1, 1, 2]))
        a += ["group", ",".join(g)] if g else []
        a += [
            "aggs",
            "rows::cnt,sum:i16:tot,min:day:mn,max:s:mx,count:f64:c,mean:u8:avg,sum:d9:td,sum:d30:tw,min:d18:mn3,max:d30:mx3,mean:d30:av3,mean:d9:av4",
        ]
        sel = ",".join(
            [f'"{c}"' for c in g]
            + [
                "count(*)::bigint cnt",
                "sum(i16)::bigint tot",
                "min(day) mn",
                "max(s) mx",
                "count(f64) c",
                'avg(u8) "avg"',
                "sum(d9) td",
                "sum(d30) tw",
                "min(d18) mn3",
                "max(d30) mx3",
                "avg(d30) av3",
                "avg(d9) av4",
            ]
        )
        q = f"select {sel} from {frm}{w}" + (" group by " + ",".join(f'"{c}"' for c in g) if g else "")
        ordered = False
        if r.random() < 0.5:
            f, sql = leaf(["cnt", "tot", "td", "mx3"] + [c for c in g])
            a += ["having"] + f
            q = f"select * from ({q}) z where {sql}"
        if g and r.random() < 0.5:
            a += ["sort", ",".join(["cnt:desc:last"] + [c + ":asc:first" for c in g]), "limit", "7"]
            q += " order by cnt desc," + ",".join(f'"{c}" asc nulls first' for c in g) + " limit 7"
            ordered = True
        return p, a, q, ordered
    sel = r.sample(names, r.randrange(1, 5))
    cols = ",".join(f't."{c}"' for c in sel)
    if x < 0.5:
        kind = r.choice(["inner", "left"])
        a += ["join", Q + "r.parquet", "k", "k", kind, "select", ",".join(sel + ["name", "id_right"])]
        q = f"select {cols},r.name,r.id id_right from (select * from {frm}{w}) t {kind} join read_parquet('{Q}r.parquet') r on t.k=r.k"
        ordered = False
        return p, a, q, ordered
    if r.random() < 0.6:
        a += ["select", ",".join(sel)]
    else:
        cols = ",".join(f't."{c}"' for c in names)
    order = " order by t.file_row_number"
    if x < 0.8:
        ks = r.sample([c for c in names[:-1] if c not in ("li", "st")], r.choice([1, 1, 2]))
        d = [(r.choice(["asc", "desc"]), r.choice(["first", "last"])) for _ in ks]
        a += ["sort", ",".join(f"{k}:{u}:{v}" for k, (u, v) in zip(ks, d))]
        order = " order by " + ",".join(f't."{k}" {u} nulls {v}' for k, (u, v) in zip(ks, d)) + ",t.file_row_number"
    if r.random() < 0.6:
        k = r.choice([0, 1, 10, 500, 6000])
        a += ["limit", str(k)]
        order += f" limit {k}"
    return p, a, f"select {cols} from {frm}{w}{order}", True


con = duckdb.connect()
for i, (p, t) in enumerate(files):
    con.register("v", t)
    con.execute(f"create table m{i} as select *,(row_number() over ())-1 file_row_number from v")
    con.unregister("v")
jobs = [make() for _ in range(COUNT)]
import math


def alike(x, y):
    # rounding to nine digits splits ties; two such values are at most one last digit apart
    if type(x) != type(y):
        return False
    if isinstance(x, (list, tuple)):
        return len(x) == len(y) and all(alike(p, q) for p, q in zip(x, y))
    return math.isclose(x, y, rel_tol=1.1e-8) if isinstance(x, float) else x == y


def one(j):
    i, (p, a, q, ordered) = j
    msgs = []
    try:
        want = rows(con.cursor().sql(q).to_arrow_table())
    except Exception as e:
        return [f"DUCK {e} :: {q}"[:400]]
    for cmd in ("query", "queryb", 24_000, 360_000):
        out = f"{Q}{i}_{cmd}.arrow"
        b = a
        if isinstance(cmd, int) and "join" in a and i % 2:
            k = a.index("join")
            b = a[:k] + a[k + 5 :] + ["with", *a[k + 1 : k + 5]]
        x = subprocess.run(
            [DRIVER, *(["stream", str(cmd)] if isinstance(cmd, int) else [cmd]), p, out, *b], capture_output=True, text=True, timeout=120
        )
        if x.returncode:
            msgs.append(f"EXIT {x.returncode} {x.stderr[:300]} :: {cmd} {a} {p}")
            continue
        got = rows(ipc.open_file(out).read_all())
        os.remove(out)
        w = want
        if not ordered:
            got = sorted(got, key=repr)
            w = sorted(want, key=repr)
        if got != w and not alike(got, w):
            msgs.append(f"DIFF {cmd} got {len(got)} want {len(w)} {[z for z in zip(got,w) if z[0]!=z[1]][:1]} :: {a} {p} :: {q}"[:900])
    return msgs


DRIVER = build.driver()
with ThreadPoolExecutor(6) as ex:
    R = list(ex.map(one, enumerate(jobs)))
bad = [m for x in R for m in x]
for m in bad[:6]:
    print(m, "\n")
print(f"{len(jobs)} queries, {len(bad)} failed")
sys.exit(bool(bad))
