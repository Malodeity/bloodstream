#!/usr/bin/env python3
"""Time every job in bloodstream and in DuckDB, and report each one's peak memory.

    python3 bench/bench.py              every job but the 100-million-row ones (a few minutes)
    python3 bench/bench.py --big        those too (needs about 8 GB of disk)
    python3 bench/bench.py --only sort  jobs with "sort" in their name or group
    python3 bench/bench.py --save       remember the results, for later runs to compare with

Exits with 1 if a job is slower than DuckDB and wasn't already in the saved results, or is over 25%
slower than those. A job has to fail a second, longer try as well. Needs `blood` on the PATH and Python with duckdb, numpy and pyarrow.
Data goes to ~/.cache/bloodstream-bench, or $BLOODSTREAM_BENCH_DIR. Run it on an idle machine.
"""
import argparse, json, os, re, subprocess, sys

import build

DATA = os.path.join(build.WORK, "data")
SAVED = os.path.join(build.HERE, "results.json")
THREADS = str(os.cpu_count())
STREAM_MEMORY = 1 << 30


# ---- data ----

def make_data(names):
    import duckdb, numpy as np, pyarrow as pa, pyarrow.parquet as pq
    os.makedirs(DATA, exist_ok=True)
    c = duckdb.connect()
    path = lambda n: f"{DATA}/{n}.parquet"

    def write(name, table, **options):
        pq.write_table(table, path(name) + ".part", **options)
        os.rename(path(name) + ".part", path(name))

    def copy(name, sql):
        c.execute(f"copy ({sql}) to '{path(name)}.part' (format parquet)")
        os.rename(path(name) + ".part", path(name))

    def text(prefix, numbers):
        return pa.array(np.char.add(prefix, numbers.astype(str)))

    def basic():
        n, g = 5_000_000, np.random.default_rng(1)
        k = g.integers(0, 1000, n)
        write("BL", pa.table({"id": np.arange(n), "k": k, "v": g.random(n), "s": text("key", k % 200)}))
        write("BR", pa.table({"k": np.arange(1000), "w": g.random(1000)}))
        write("BU", pa.table({"h": (np.arange(n, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)).astype(np.int64), "v": g.random(n)}))
        write("BH", pa.table({"d": g.integers(0, 2_500_000, n), "e": text("customer-", g.integers(0, 500_000, n)), "v": g.random(n)}))
        write("BM", pa.table({"d": g.permutation(2_500_000)[:1_000_000], "w": g.random(1_000_000)}))

    def skewed():
        g = np.random.default_rng(11)
        for name, n in ("H1", 1_000_000), ("H5", 5_000_000), ("H15", 15_000_000):
            write(name, pa.table({
                "z": np.minimum(g.zipf(1.3, n), 10**7), "kn": pa.array(g.integers(0, 5000, n), mask=g.random(n) < .1),
                "t": text("order/2026/eu/", g.integers(0, n // 5, n)), "sp": g.integers(0, n // 5, n) * 1_000_003,
                "v": pa.array(g.random(n), mask=g.random(n) < .05), "q": g.integers(1, 100, n).astype(np.int32)}))
        p = g.permutation(1_000_000)[:500_000]
        write("HR", pa.table({"t": text("order/2026/eu/", p), "sp": p * 1_000_003, "w": g.random(500_000)}))

    def lifelike():
        n, g = 4_000_000, np.random.default_rng(23)
        users = np.array([f"{a:016x}{b:016x}" for a, b in g.integers(0, 2**63, (500_000, 2)).tolist()])
        hosts = np.array(["https://shop.example.com/", "http://a.io/", "https://news.example.org/2026/", "ftp://x/"])
        urls = np.char.add(hosts[g.integers(0, 4, 200_000)], np.char.add("item?id=", g.integers(0, 10**9, 200_000).astype(str)))
        cities = np.array(["Paris", "Lagos", "São Paulo", "New York City", "Ho Chi Minh City", "Oslo", "Llanfairpwllgwyngyll", "Rome"])
        t = pa.table({
            "user": pa.array(users[g.integers(0, 500_000, n)]), "url": pa.array(urls[g.integers(0, 200_000, n)]),
            "city": pa.array(cities[np.minimum(g.geometric(.3, n) - 1, 7)], mask=g.random(n) < .2),
            "day": pa.array(np.sort(g.integers(20000, 20365, n)).astype("datetime64[D]")),
            "flag": pa.array(g.random(n) < .5, mask=g.random(n) < .01), "qty": g.integers(-5, 50, n).astype(np.int16),
            "price": np.round(g.lognormal(3, 1, n), 2), "acct": g.integers(-2**62, 2**62, 300_000)[g.integers(0, 300_000, n)]})
        for name, codec in ("K", "snappy"), ("Kz", "zstd"), ("Kn", "none"):
            write(name, t, compression=codec)
        m = g.permutation(500_000)[:200_000]
        write("KU", pa.table({"user": pa.array(np.concatenate([users[m], users[m[:50_000]]])), "tier": g.integers(0, 5, 250_000)}))
        some = np.unique(urls)[::2]
        write("KL", pa.table({"url": pa.array(some), "rank": g.random(len(some))}))

    def sales():
        copy("SALES", """select i as id, date '2020-01-01'+(i//7000)::int as day, 'city-'||(hash(i)%200) as city,
            (hash(i*3)%100000)::bigint as cust, ((hash(i*5)%1000000)/100.0)::decimal(12,2) as amount, (hash(i*7)%50)::int as qty,
            (hash(i*11)%100000000)/1000.0::double as price,
            case when hash(i*13)%9=0 then null else 'note '||(hash(i*17)%3000000) end as note from range(10000000) t(i)""")
        copy("CUST", "select i::bigint as cust, 'seg-'||(hash(i)%12) as segment from range(100000) t(i)")
        copy("BIG", "select i*2 as id, i%3=0 as flag from range(3000000) t(i)")

    def quoted():
        copy("BM2", """select i as id, date '2015-01-01'+(i*7919%3650)::int as day, timestamp '2020-01-01'+interval (i*7919%31536000) second as at,
            i%3=0 as flag, case when i%11=0 then null else 'item, "'||(i%5000)||'"' end as note, (i*31%1000000)/100.0::double as price from range(3000000) t(i)""")

    def odd():
        n, g = 20_000_000, np.random.default_rng(1)
        some = lambda p: g.random(n) < p
        write("NULLS", pa.table({
            "k": pa.array(g.integers(0, 1000, n), mask=some(.95)), "v": pa.array(g.random(n), mask=some(.99)),
            "i": pa.array(g.integers(0, 10**9, n), mask=some(.9)), "h": pa.array(g.integers(0, 10**6, n), mask=some(.5)),
            "s": pa.array(np.array(["alpha", "beta", "gamma", "delta"])[g.integers(0, 4, n)], mask=some(.97)),
            "z": pa.nulls(n, pa.int64())}), row_group_size=122_880)
        n = 20_000
        kinds = [lambda: g.integers(0, 1000, n), lambda: g.random(n), lambda: text("v", g.integers(0, 50, n))]
        write("WIDE", pa.table({f"c{i}": kinds[i % 3]() for i in range(3000)}), row_group_size=5000)
        n = 3_000_000
        write("TINY", pa.table({"k": g.integers(0, 1000, n), "v": g.random(n), "s": text("n", g.integers(0, 500, n)), "id": np.arange(n)}), row_group_size=100)
        t = c.sql("""select i as id, (hash(i*11)%100000000)/1000.0::double price, 'note '||(hash(i*17)%300000000) note, 'c'||(hash(i)%200) city
            from range(20000000) t(i)""").to_arrow_table()
        write("PAGES", t, row_group_size=5_000_000, write_page_index=True)

    def huge():
        copy("HUGE", """select i as id, date '2020-01-01'+(i//70000)::int as day, 'city-'||(hash(i)%200) as city, (hash(i*3)%5000000)::bigint as cust,
            ((hash(i*5)%1000000)/100.0)::decimal(12,2) as amount, (hash(i*7)%50)::int as qty, (hash(i*11)%100000000)/1000.0::double as price,
            case when hash(i*13)%9=0 then null else 'note '||(hash(i*17)%300000000) end as note from range(100000000) t(i)""")
        copy("RIGHT", "select (i*2)::bigint as id, 'tag-'||(hash(i)%50) as tag from range(50000000) t(i)")

    makers = {basic: "BL BR BU BH BM", skewed: "H1 H5 H15 HR", lifelike: "K Kz Kn KU KL", sales: "SALES CUST BIG", quoted: "BM2",
              odd: "NULLS WIDE TINY PAGES", huge: "HUGE RIGHT"}
    for make, files in makers.items():
        files = files.split()
        if set(files) & names and not all(os.path.exists(path(f)) for f in files):
            print(f"making {', '.join(files)}", flush=True)
            make()
    for name in ("BL", "BU", "BH", "BM2"):
        if name in names:
            for kind, options in ("csv", "format csv, header"), ("json", "format json"):
                f = f"{DATA}/{name}.{kind}"
                if not os.path.exists(f):
                    c.execute(f"copy (from '{path(name)}') to '{f}.part' ({options})")
                    os.rename(f + ".part", f)


# ---- jobs ----

class Job:
    """`args` go to the driver. DuckDB runs `sql`, with `tables` loaded beforehand and {X} standing for a file."""

    def __init__(self, group, name, args, sql, tables="", files="", fetch=True, runs=4):
        self.group, self.name, self.args, self.sql, self.fetch, self.runs = group, name, args, sql, fetch, runs
        self.tables = tables.split()
        self.files = set(self.tables + files.split())


def jobs():
    out = []
    P = lambda t: f"{DATA}/{t}.parquet"
    Q = lambda t: f"'{P(t)}'"

    def memory(group, name, op, t, args, sql, right=""):
        out.append(Job(group, name, ["bench", "N", op, P(t), "_", *([P(right)] if right else []), *args], sql, f"{t} {right}"))

    def read(name, t):
        out.append(Job("read", f"read {name}", ["bench", "N", "readonly", P(t)], f"select * from {Q(t)}", files=t))

    def query(group, name, t, args, sql, tables=""):
        # In args, "x:rest" is a typed value.
        args = [y for x in args.split() for y in (x.split(":", 1) if x[:2] in ("i:", "s:", "f:") else [x])]
        args = [P(a[1:]) if a[0] == "@" else a for a in args]
        out.append(Job(group, name, ["queryt", "N", P(t), "_", *args], sql.replace("FILE", Q(t)), tables, t))

    six = "count(*),count({0}),sum({0}),avg({0}),min({0}),max({0})"
    for name, t in ("5M", "BL"), ("15M", "H15"), ("snappy", "K"), ("zstd", "Kz"), ("uncompressed", "Kn"):
        read(name, t)
    for name, t, k in (("int", "BL", "k"), ("text", "BL", "s"), ("int+text", "BL", "k,s"), ("unique", "BL", "id"), ("hashed", "BU", "h"),
                       ("2.5M ids", "BH", "d"), ("500K text", "BH", "e"), ("long text", "H5", "t"), ("1M rows", "H1", "kn"),
                       ("15M rows", "H15", "sp"), ("random text", "K", "user"), ("URLs", "K", "url")):
        v = "price" if t == "K" else "v"
        memory("group", f"group {name}", "group1", t, [k, v], f"select {k},sum({v}),count(*) from {t} group by {k}")
    memory("group", "group 64-bit ids", "group1", "K", ["acct", "qty"], "select acct,sum(qty),count(*) from K group by acct")
    for name, t, a, b, v in (("skewed keys", "H5", "z", "-", "v"), ("null keys", "H5", "kn", "-", "q"), ("two keys", "H5", "kn", "q", "v"),
                             ("city", "K", "city", "-", "price"), ("day+flag", "K", "day", "flag", "price")):
        keys = a if b == "-" else f"{a},{b}"
        memory("group", f"six totals by {name}", "group", t, [a, b, v], f"select {keys},{six.format(v)} from {t} group by {keys}")
    for name, t, k, v in ("text", "H5", "q", "t"), ("URL by city", "K", "city", "url"):
        memory("group", f"min/max of {name}", "minmax", t, [k, v], f"select {k},min({v}),max({v}) from {t} group by {k}")
    for name, t, k, d in (("float", "BL", "v", "asc"), ("int", "BH", "d", "asc"), ("text", "BL", "s", "asc"), ("500K text", "BH", "e", "asc"),
                          ("1M rows", "H1", "v", "desc"), ("long text", "H5", "t", "asc"), ("15M rows", "H15", "v", "asc"),
                          ("random text", "K", "user", "asc"), ("price", "K", "price", "desc"), ("city", "K", "city", "asc")):
        memory("sort", f"sort {name}", "sort", t, [k, d, "last"], f"select * from {t} order by {k} {d} nulls last")
    for name, t, r, k, cols in (("small", "BL", "BR", "k", "r.w"), ("1M", "BH", "BM", "d", "r.w"), ("long text", "H5", "HR", "t", "r.sp,r.w"),
                                ("sparse ids", "H5", "HR", "sp", "r.t,r.w"), ("random text", "K", "KU", "user", "r.tier"), ("URLs", "K", "KL", "url", "r.rank")):
        memory("join", f"join {name}", "inner", t, [k], f"select l.*,{cols} from {t} l join {r} r on l.{k}=r.{k}", r)

    for name, args, sql, tables in (
        ("narrow range", "where all 2 cmp id ge i:5000000 cmp id le i:5010000", "select * from FILE where id between 5000000 and 5010000", ""),
        ("group cities", "group city aggs sum:qty:q,mean:price:p,rows::n", "select city,sum(qty) q,avg(price) p,count(*) n from FILE group by city", ""),
        ("filter+group", "where cmp qty gt i:40 group city aggs sum:amount:a,max:price:m", "select city,sum(amount) a,max(price) m from FILE where qty>40 group by city", ""),
        ("group 100K+top", "group cust aggs sum:amount:a sort a:desc:last,cust:asc:last limit 10", "select cust,sum(amount) a from FILE group by cust order by a desc,cust limit 10", ""),
        ("top 100", "sort price:desc:last,id:asc:last limit 100", "select * from FILE order by price desc,id limit 100", ""),
        ("text equals", "where cmp city eq s:city-7 select id,city,amount", "select id,city,amount from FILE where city='city-7'", ""),
        ("join+group", "join @CUST cust cust inner group segment aggs sum:amount:a sort a:desc:last", "select segment,sum(amount) a from FILE join CUST using(cust) group by segment order by a desc", "CUST"),
        ("having", "group cust aggs rows::n having cmp n gt i:130", "select cust,count(*) n from FILE group by cust having n>130", ""),
        ("day range+group", "where cmp day ge s:2023-06-01 group day aggs sum:amount:a sort day:asc:last", "select day,sum(amount) a from FILE where day>='2023-06-01' group by day order by day", ""),
        ("two filters", "where all 2 cmp qty lt i:5 cmp price gt f:50000 select id,note", "select id,note from FILE where qty<5 and price>50000", ""),
        ("either filter", "where any 2 cmp city eq s:city-9 cmp cust eq i:77 group qty aggs rows::n", "select qty,count(*) n from FILE where city='city-9' or cust=77 group by qty", ""),
        ("null+group text", "where null note group city aggs min:price:a,max:id:b", "select city,min(price) a,max(id) b from FILE where note is null group by city", ""),
        ("big join", "join @BIG id id inner group flag aggs sum:qty:q", "select flag,sum(qty) q from FILE join BIG using(id) group by flag", "BIG"),
        ("left join top", "join @CUST cust cust left select id,segment sort id:desc:last limit 20", "select id,segment from FILE left join CUST using(cust) order by id desc limit 20", "CUST"),
        ("no group", "aggs sum:amount:a,mean:price:p,min:day:d,rows::n", "select sum(amount) a,avg(price) p,min(day) d,count(*) n from FILE", ""),
        ("group text+int", "group city,qty aggs sum:amount:a sort city:asc:last,qty:asc:last", "select city,qty,sum(amount) a from FILE group by city,qty order by city,qty", ""),
        ("group 3M notes", "group note aggs rows::n sort n:desc:last,note:asc:last limit 10", "select note,count(*) n from FILE group by note order by n desc,note limit 10", ""),
        ("top 10 text", "sort note:asc:last,id:asc:last limit 10", "select * from FILE order by note,id limit 10", "")):
        query("query", name, "SALES", args, sql, tables)

    for name, t, args, sql in (
        ("mostly null: group ints", "NULLS", "group k aggs sum:v:x,rows::n,count:i:c", "select k,sum(v) x,count(*) n,count(i) c from FILE group by k"),
        ("mostly null: group text", "NULLS", "group s aggs sum:i:x,min:v:a,max:v:b", "select s,sum(i)::bigint x,min(v) a,max(v) b from FILE group by s"),
        ("mostly null: keep the rest", "NULLS", "where notnull v select k,v,i", "select k,v,i from FILE where v is not null"),
        ("mostly null: totals", "NULLS", "aggs sum:z:x,count:z:c,min:i:m", "select sum(z)::bigint x,count(z) c,min(i) m from FILE"),
        ("half null: totals", "NULLS", "aggs sum:h:x,max:h:c", "select sum(h)::bigint x,max(h) c from FILE"),
        ("half null: group", "NULLS", "group k aggs sum:h:x,max:h:c", "select k,sum(h)::bigint x,max(h) c from FILE group by k"),
        ("3000 columns: read", "WIDE", "", "select * from FILE"),
        ("3000 columns: pick 3", "WIDE", "select c0,c1500,c2999", "select c0,c1500,c2999 from FILE"),
        ("3000 columns: filter", "WIDE", "where cmp c0 lt i:100", "select * from FILE where c0<100"),
        ("30K row groups: read", "TINY", "select k,v,s", "select k,v,s from FILE"),
        ("30K row groups: group", "TINY", "group s aggs sum:v:x,rows::n", "select s,sum(v) x,count(*) n from FILE group by s"),
        ("30K row groups: filter", "TINY", "where cmp id ge i:2999000 select id,s", "select id,s from FILE where id>=2999000"),
        ("page index: 100K rows", "PAGES", "where all 2 cmp id ge i:7000000 cmp id lt i:7100000 select id,note,city", "select id,note,city from FILE where id>=7000000 and id<7100000"),
        ("page index: one row", "PAGES", "where cmp id eq i:12345678 select id,price,note", "select id,price,note from FILE where id=12345678")):
        query("odd", name, t, args, sql)

    for t in "BL", "BU", "BH":
        for codec in "snappy", "zstd", "none":
            out.append(Job("write", f"write {t} {codec}", ["writet", P(t), f"{DATA}/ours.parquet", codec, "122880"],
                           f"copy {t} to '{DATA}/theirs.parquet' (format parquet, compression {'uncompressed' if codec == 'none' else codec})", t, fetch=False))
    for t in "BL", "BU", "BH", "BM2":
        for kind, options in ("csv", "format csv, header"), ("json", "format json"):
            f = f"{DATA}/{t}.{kind}"
            reader = "read_csv" if kind == "csv" else "read_ndjson"
            out.append(Job(kind, f"read {t} {kind}", [f"{kind}rt", f, "_", ",", "1"], f"select * from {reader}('{f}')", files=t))
            out.append(Job(kind, f"write {t} {kind}", [f"{kind}wt", P(t), f"{DATA}/ours.{kind}", ",", "1"], f"copy {t} to '{DATA}/theirs.{kind}' ({options})", t, fetch=False))

    for name, args, sql in (
        ("group city", "group city aggs sum:qty:q,mean:price:p,rows::n", "select city,sum(qty),avg(price),count(*) from FILE group by city"),
        ("filter rows", "where cmp qty eq i 7 select id,city,amount", "select id,city,amount from FILE where qty=7"),
        ("group 5M", "group cust aggs sum:amount:a,rows::n", "select cust,sum(amount),count(*) from FILE group by cust"),
        ("group 78M text", "group note aggs rows::n", "select note,count(*) from FILE group by note"),
        ("sort all", "sort price:asc:last select id,price,qty", "select id,price,qty from FILE order by price"),
        ("sort sorted", "sort id:asc:last select id,price,qty", "select id,price,qty from FILE order by id"),
        ("top 1M", "sort price:desc:last limit 1000000 select id,price", "select id,price from FILE order by price desc limit 1000000"),
        ("join 50M", "with @RIGHT id id inner group tag aggs sum:amount:a,rows::n", f"select tag,sum(amount),count(*) from FILE join {Q('RIGHT')} using(id) group by tag")):
        args = [P(a[1:]) if a[0] == "@" else a for a in args.split()]
        out.append(Job("big", f"100M rows, 1 GB: {name}", ["streamt", str(STREAM_MEMORY), P("HUGE"), "_", *args], sql.replace("FILE", Q("HUGE")), files="HUGE RIGHT", fetch="stream", runs=3))
    return out


# ---- timing ----

# Runs in a process of its own, so its peak memory is the job's.
DUCK = """
import duckdb, json, sys, time
j = json.loads(sys.argv[1]); c = duckdb.connect(); c.execute(f"set threads={j['threads']}"); c.execute('set enable_progress_bar=false')
for t in j['tables']: c.execute(f"create table {t} as from '{j['data']}/{t}.parquet'")
if j['fetch'] == 'stream':
    c.execute(f"set memory_limit='{j['memory']}B'"); c.execute(f"set temp_directory='{j['data']}/ducktmp'"); c.execute('set preserve_insertion_order=false')
for _ in range(j['runs']):
    s = time.perf_counter()
    if j['fetch'] == 'stream':
        for b in c.sql(j['sql']).to_arrow_reader(100000): pass
    elif j['fetch']: c.sql(j['sql']).to_arrow_table()
    else: c.execute(j['sql'])
    print((time.perf_counter() - s) * 1e6)
"""


def run(cmd, **env):
    """Best time in ms and peak memory in MB."""
    mac = sys.platform == "darwin"
    with subprocess.Popen(["/usr/bin/time", "-l", *cmd] if mac else cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, env={**os.environ, "BLOOD_THREADS": THREADS, **env}) as p:
        text, err = p.stdout.read(), p.stderr.read()
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
    if p.returncode:
        raise RuntimeError(f"exit {p.returncode}: {err[:300]}")
    # The Mac's "footprint" leaves out pages of mapped files, which cost nothing: the system drops them
    # when it needs the room. Linux only gives a peak that includes them, so there our numbers look worse.
    size = int(re.search(r"(\d+)\s+peak memory footprint", err)[1]) / (1 << 20) if mac else usage.ru_maxrss / 1024
    return min(float(x.split(":")[0]) for x in text.split()) / 1e3, size


def measure(driver, job, rounds):
    ours, theirs = [], []
    duck = json.dumps(dict(threads=THREADS, tables=job.tables, data=DATA, fetch=job.fetch, memory=STREAM_MEMORY, runs=job.runs, sql=job.sql))
    for _ in range(rounds):
        ours.append(run([driver, *(str(job.runs) if a == "N" else a for a in job.args)]))
        theirs.append(run([sys.executable, "-c", DUCK, duck]))
    a, b = ([min(x[i] for x in r) for i in (0, 1)] for r in (ours, theirs))
    out = dict(ms=round(a[0], 1), mb=round(a[1]), duck_ms=round(b[0], 1), duck_mb=round(b[1]))
    if sys.platform == "darwin":
        # The Mac's malloc holds on to big blocks that were freed, and counts them. This turns that off, which
        # is slower but shows what a job really needs.
        for name, cmd in ("", [driver, *(str(job.runs) if a == "N" else a for a in job.args)]), ("duck_", [sys.executable, "-c", DUCK, duck]):
            out[name + "need"] = round(run(cmd, MallocLargeCache="0")[1])
    return out


def complaint(r, before):
    if r["ms"] > r["duck_ms"] and not (before and before["ms"] > before["duck_ms"]):
        return "BEHIND DUCKDB"
    # Compared through DuckDB's time, so a busier or a different machine doesn't count.
    if before and r["ms"] / r["duck_ms"] > 1.25 * before["ms"] / before["duck_ms"] and r["ms"] > before["ms"] + 2:
        return f"SLOWER THAN BEFORE ({before['duck_ms'] / before['ms']:.2f}x)"
    return ""


def known(r):
    return "behind DuckDB, as before" if r["ms"] > r["duck_ms"] else ""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", default="", help="comma-separated parts of job or group names")
    p.add_argument("--big", action="store_true", help="also run the 100-million-row jobs")
    p.add_argument("--save", action="store_true", help="save the results to compare with later")
    p.add_argument("--rounds", type=int, default=2)
    o = p.parse_args()
    todo = [j for j in jobs() if (o.big or j.group != "big") and any(w in f"{j.group} {j.name}" for w in o.only.split(","))]
    if not todo:
        sys.exit("no such job")
    make_data(set().union(*(j.files for j in todo)))
    driver = build.driver()
    saved = json.load(open(SAVED)) if os.path.exists(SAVED) else {}
    results, bad = {}, []
    print(f"{'':42}{'time, ms':>18}{'':11}{'peak memory, MB':>17}{'without freed blocks':>22}\n{'':42}{'ours':>9}{'DuckDB':>9}{'':11}{'ours':>8}{'DuckDB':>9}{'ours':>13}{'DuckDB':>9}")
    for j in todo:
        try:
            r = measure(driver, j, o.rounds)
            if complaint(r, saved.get(j.name)):
                again = measure(driver, j, 2 * o.rounds)
                r = {k: min(r[k], again[k]) for k in r}
            note = complaint(r, saved.get(j.name))
        except RuntimeError as e:
            r, note = None, f"FAILED {e}"
        if note:
            bad.append(f"{j.name}: {note}")
        if r:
            results[j.name] = r
            print(f"{j.group:6} {j.name:35}{r['ms']:9.1f}{r['duck_ms']:9.1f}{r['duck_ms'] / r['ms']:8.2f}x  {r['mb']:8}{r['duck_mb']:9}{r.get('need', r['mb']):13}{r.get('duck_need', r['duck_mb']):9}  {note or known(r)}", flush=True)
        else:
            print(f"{j.group:6} {j.name:35} {note}", flush=True)
    ahead = sum(r["ms"] <= r["duck_ms"] for r in results.values())
    lean = sum(r["mb"] <= r["duck_mb"] for r in results.values())
    need = sum(r.get("need", r["mb"]) <= r.get("duck_need", r["duck_mb"]) for r in results.values())
    print(f"\nfaster than DuckDB in {ahead} of {len(todo)} jobs, less memory in {lean}, or {need} without freed blocks")
    if o.save:
        with open(SAVED, "w") as f:
            json.dump({**saved, **results}, f, indent=1, sort_keys=True)
            f.write("\n")
    if bad:
        print("\n" + "\n".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
