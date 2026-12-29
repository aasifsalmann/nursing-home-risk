import sys, duckdb
con = duckdb.connect("data/nursing.duckdb", read_only=True)
for q in sys.stdin.read().split(";"):
    if q.strip(): print(con.sql(q).df().to_string(index=False), "\n")
