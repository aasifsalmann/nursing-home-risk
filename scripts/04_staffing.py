"""STEP 4: daily payroll staffing -> one row per home per quarter.

Each raw file is ~240-310 MB, so: download one, summarize it, delete it, repeat.
Finished quarters are skipped, so the script can be stopped and restarted.
Usage: python scripts/04_staffing.py [CY2025Q2 ...]     (no names = all quarters)
"""
import collections, os, re, shutil, subprocess, sys
import duckdb

RAW = "data/tmp/staffing_raw.csv"
SQL = """
COPY (
WITH typed AS (
  SELECT PROVNUM AS home_id, STRPTIME(WorkDate, '%Y%m%d')::DATE AS d,
         TRY_CAST(MDScensus AS DOUBLE) AS residents,
         -- registered nurses, including directors and nurses with admin duties
         TRY_CAST(Hrs_RNDON AS DOUBLE) + TRY_CAST(Hrs_RNadmin AS DOUBLE) + TRY_CAST(Hrs_RN AS DOUBLE) AS rn,
         -- everyone else: licensed practical nurses, aides, aides in training, medication aides
         TRY_CAST(Hrs_LPNadmin AS DOUBLE) + TRY_CAST(Hrs_LPN AS DOUBLE) + TRY_CAST(Hrs_CNA AS DOUBLE)
           + TRY_CAST(Hrs_NAtrn AS DOUBLE) + TRY_CAST(Hrs_MedAide AS DOUBLE) AS other,
         -- "_ctr" = contract (agency) hours
         TRY_CAST(Hrs_RNDON_ctr AS DOUBLE) + TRY_CAST(Hrs_RNadmin_ctr AS DOUBLE) + TRY_CAST(Hrs_RN_ctr AS DOUBLE)
           + TRY_CAST(Hrs_LPNadmin_ctr AS DOUBLE) + TRY_CAST(Hrs_LPN_ctr AS DOUBLE) + TRY_CAST(Hrs_CNA_ctr AS DOUBLE)
           + TRY_CAST(Hrs_NAtrn_ctr AS DOUBLE) + TRY_CAST(Hrs_MedAide_ctr AS DOUBLE) AS agency
  FROM read_csv(?, header = true, all_varchar = true, encoding = '{enc}')
)
SELECT home_id, MIN(d) AS quarter_start, MAX(d) AS quarter_end, ?::DATE AS usable_from,
       COUNT(*) AS days, SUM(residents) AS resident_days,
       SUM(rn + other) AS nurse_hours, SUM(rn) AS rn_hours, SUM(agency) AS agency_hours,
       SUM(CASE WHEN ISODOW(d) >= 6 THEN rn + other END) AS weekend_hours,
       SUM(CASE WHEN ISODOW(d) >= 6 THEN residents END)  AS weekend_resident_days,
       SUM(CASE WHEN rn = 0 THEN 1 ELSE 0 END) AS days_without_rn,
       SUM(CASE WHEN residents IS NULL OR rn IS NULL OR other IS NULL OR agency IS NULL THEN 1 ELSE 0 END) AS bad_rows
FROM typed WHERE residents > 0 OR residents IS NULL
GROUP BY home_id
) TO '{out}' (FORMAT parquet)
"""


def usable_from(url):
    """The URL shows the publication month. To be safe, count a file as public
    only from the 1st of the NEXT month."""
    y, m = map(int, re.search(r"/files/(\d{4})-(\d{2})/", url).groups())
    return f"{y + m // 12}-{m % 12 + 1:02d}-01"


def main():
    os.makedirs("data/tmp", exist_ok=True); os.makedirs("data/staffing", exist_ok=True)
    wanted = sys.argv[1:]
    for url in open("scripts/staffing_urls.txt").read().split():
        q = re.search(r"CY\d{4}Q\d", url).group()
        out = f"data/staffing/{q}.parquet"
        if (wanted and q not in wanted) or os.path.exists(out):
            continue
        if shutil.disk_usage(".").free < 1.5e9:
            sys.exit("Stopping: less than 1.5 GB free")
        # --fail + retry: a broken download raises an error instead of saving half a file
        subprocess.run(["curl", "-sS", "--fail", "--retry", "3", "-o", RAW, url], check=True)
        mb = os.path.getsize(RAW) / 1e6
        con = duckdb.connect()
        # Accented letters in home names are saved differently from file to file
        try:
            collections.deque(open(RAW, encoding="utf-8"), maxlen=0); enc = "utf-8"
        except UnicodeDecodeError:
            enc = "CP1252"
        con.execute(SQL.replace("{out}", out + ".part").replace("{enc}", enc), [RAW, usable_from(url)])
        os.replace(out + ".part", out)
        n, days, bad, a, b = con.execute(
            f"SELECT COUNT(*), SUM(days), SUM(bad_rows), MIN(quarter_start), MAX(quarter_end) FROM '{out}'").fetchone()
        con.close()
        os.remove(RAW)
        print(f"{q}: {mb:.0f} MB -> {n:,} homes, {int(days):,} days, {int(bad)} bad rows, {a} to {b}, usable from {usable_from(url)}", flush=True)


if __name__ == "__main__":
    main()
