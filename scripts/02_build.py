"""Run the SQL files in order. Usage: python scripts/02_build.py sql/01_clean.sql ..."""
import sys, duckdb
con = duckdb.connect("data/nursing.duckdb")
for f in sys.argv[1:]:
    con.execute(open(f, encoding="utf-8").read()); print("ran", f)
for (t,) in con.execute("select table_name from information_schema.tables order by 1").fetchall():
    print(t, con.execute(f"select count(*) from {t}").fetchone()[0])
