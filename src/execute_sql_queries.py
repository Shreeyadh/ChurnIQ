"""Execute all 25 ChurnIQ SQL queries against churniq.db and capture results.

Writes:
  reports/sql_query_results.csv  — long format: one row per (query, column, row)
  reports/sql_query_results.json — structured results incl. business questions
"""

import csv
import json
import os
import re
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "processed", "churniq.db")
SQL_DIR = os.path.join(BASE_DIR, "sql")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

SQL_FILES = [
    ("sql/01_schema.sql", "schema", None),
    ("sql/02_basic_analysis.sql", "basic", range(1, 9)),
    ("sql/03_intermediate_analysis.sql", "intermediate", range(9, 18)),
    ("sql/04_advanced_analysis.sql", "advanced", range(18, 24)),
    ("sql/05_business_views.sql", "views", range(24, 26)),
]

# Matches a query header comment line: "-- Query N: <business question>"
QUERY_HEADER_RE = re.compile(
    r"--\s*Query\s+(\d+)\s*[:\-–]\s*(.*)", re.IGNORECASE
)


def parse_file(file_path):
    """Parse a SQL file into a list of (query_number, business_question, sql_statement).

    Non-SELECT statements (CREATE/DROP/PRAGMA) are returned with query_number=None.
    Comments immediately preceding a SELECT are attached as its business question.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    entries = []  # (query_number or None, business_question, sql_text)
    pending_comment = ""  # comment lines accumulated before next statement
    current_sql = []
    current_qnum = None
    current_bq = ""

    def flush():
        nonlocal current_sql, current_qnum, current_bq, pending_comment
        sql_text = "".join(current_sql).strip()
        if sql_text:
            entries.append((current_qnum, current_bq, sql_text))
        current_sql = []
        current_qnum = None
        current_bq = ""

    for line in lines:
        stripped = line.strip()
        is_comment = stripped.startswith("--")

        if is_comment:
            m = QUERY_HEADER_RE.match(stripped)
            if m:
                # A new query header: flush any previous statement first
                flush()
                current_qnum = int(m.group(1))
                current_bq = m.group(2).strip()
                # capture following comment lines as part of business question
                continue
            else:
                # Plain comment line: accumulate as pending business question text
                if current_qnum is not None and not current_sql:
                    # comment before any SQL of this query — append to bq
                    current_bq += " " + stripped.lstrip("-").strip()
                continue

        # Non-comment line
        if stripped == "":
            continue
        current_sql.append(line)

        # If the line ends with a semicolon, statement is complete
        if stripped.rstrip().endswith(";"):
            flush()
            pending_comment = ""

    flush()
    return entries


def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    all_results = []

    for rel_path, category, query_nums in SQL_FILES:
        full_path = os.path.join(BASE_DIR, rel_path)
        entries = parse_file(full_path)

        # Build expected sequence of SELECT statements matching query_nums
        def is_select_like(sql):
            u = sql.lstrip().upper()
            return u.startswith("SELECT") or u.startswith("WITH")

        select_entries = [e for e in entries if is_select_like(e[2])]
        ddl_entries = [e for e in entries if not is_select_like(e[2])]

        # NOTE: DDL (schema/views) is NOT executed here. The database is already
        # built and populated by src/build_database.py. Running DROP TABLE here
        # would wipe the data. Views in 05_business_views.sql are created on
        # demand by the first SELECT that references them? No — views must exist.
        # So we DO create views (CREATE VIEW) but skip destructive DDL (DROP/
        # CREATE TABLE). Views are idempotent-safe only if not present; guard it.
        for qnum, bq, sql in ddl_entries:
            upper = sql.lstrip().upper()
            if upper.startswith(("DROP TABLE", "CREATE TABLE", "PRAGMA")):
                continue  # already applied by build_database.py
            if upper.startswith("CREATE VIEW"):
                try:
                    conn.execute(sql)
                    conn.commit()
                except sqlite3.OperationalError as e:
                    if "already exists" in str(e):
                        pass
                    else:
                        raise
            # any other DDL ignored

        # Execute SELECT queries in order
        q_iter = iter(query_nums) if query_nums is not None else None
        for qnum, bq, sql in select_entries:
            expected_qnum = next(q_iter) if q_iter is not None else qnum
            use_qnum = expected_qnum if expected_qnum is not None else qnum
            try:
                cur = conn.execute(sql)
                rows = cur.fetchall()
                columns = [desc[0] for desc in cur.description] if cur.description else []
            except sqlite3.Error as e:
                print(f"ERROR query {use_qnum} from {rel_path}: {e}")
                continue

            result_rows = [dict(r) for r in rows]

            all_results.append({
                "query_number": use_qnum,
                "category": category,
                "source_file": rel_path,
                "business_question": bq.strip(),
                "sql": sql,
                "columns": columns,
                "row_count": len(result_rows),
                "rows": result_rows,
            })
            print(f"Query {use_qnum} ({category}): {len(result_rows)} rows, {len(columns)} cols")

    conn.close()

    # JSON (structured)
    json_path = os.path.join(REPORTS_DIR, "sql_query_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, default=str)

    # CSV (long format)
    csv_path = os.path.join(REPORTS_DIR, "sql_query_results.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["query_number", "category", "column", "row_index", "value"])
        for r in all_results:
            qnum = r["query_number"] if r["query_number"] is not None else ""
            for row_idx, row in enumerate(r["rows"]):
                for col in r["columns"]:
                    writer.writerow([qnum, r["category"], col, row_idx, row[col]])

    print(f"\nWrote {json_path} ({len(all_results)} queries)")
    print(f"Wrote {csv_path}")
    return all_results


if __name__ == "__main__":
    main()
