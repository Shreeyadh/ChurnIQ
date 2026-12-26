"""
ChurnIQ — Phase 5: SQL Business Analysis
src/build_database.py

Builds the portable SQLite database data/processed/churniq.db from the cleaned
CSV (data/processed/telco_customer_churn_cleaned.csv), applies the relational
schema in sql/01_schema.sql, and validates all 7,043 customer records.

No external server is required — uses Python's built-in sqlite3 module.

Usage:
    python -m src.build_database
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "churniq.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "01_schema.sql"

EXPECTED_CUSTOMER_COUNT = 7_043

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def load_cleaned_data() -> pd.DataFrame:
    """Load the cleaned telco customer churn dataset."""
    logger.info(f"Loading cleaned data from {CLEANED_DATA_PATH}")
    if not CLEANED_DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {CLEANED_DATA_PATH}")
    df = pd.read_csv(CLEANED_DATA_PATH)
    logger.info(f"Loaded {len(df):,} records × {len(df.columns)} columns.")
    return df


def apply_schema(conn: sqlite3.Connection) -> None:
    """Execute the schema DDL from sql/01_schema.sql."""
    logger.info(f"Applying schema from {SCHEMA_PATH}")
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.commit()
    logger.info("Schema applied successfully.")


def split_and_insert(df: pd.DataFrame, conn: sqlite3.Connection) -> None:
    """
    Split the flat cleaned dataframe into the four normalized tables and insert.

    Tables:
      customers        — customerID, gender, SeniorCitizen, Partner, Dependents, tenure
      subscriptions    — customerID, PhoneService, MultipleLines, InternetService, Contract, PaperlessBilling
      add_on_services  — customerID, OnlineSecurity, OnlineBackup, DeviceProtection,
                         TechSupport, StreamingTV, StreamingMovies
      billing          — customerID, PaymentMethod, MonthlyCharges, TotalCharges, Churn
    """
    logger.info("Splitting flat dataset into normalized tables and inserting...")

    customers = df[
        ["customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure"]
    ].copy()

    subscriptions = df[
        [
            "customerID",
            "PhoneService",
            "MultipleLines",
            "InternetService",
            "Contract",
            "PaperlessBilling",
        ]
    ].copy()

    add_on_services = df[
        [
            "customerID",
            "OnlineSecurity",
            "OnlineBackup",
            "DeviceProtection",
            "TechSupport",
            "StreamingTV",
            "StreamingMovies",
        ]
    ].copy()

    billing = df[
        ["customerID", "PaymentMethod", "MonthlyCharges", "TotalCharges", "Churn"]
    ].copy()

    # Convert pandas NA/NaN to None for sqlite3 NULL handling
    for frame in (customers, subscriptions, add_on_services, billing):
        frame.where(pd.notna(frame), None, inplace=True)

    customers.to_sql("customers", conn, if_exists="append", index=False)
    subscriptions.to_sql("subscriptions", conn, if_exists="append", index=False)
    add_on_services.to_sql("add_on_services", conn, if_exists="append", index=False)
    billing.to_sql("billing", conn, if_exists="append", index=False)

    conn.commit()
    logger.info(
        f"Inserted {len(customers):,} customers / {len(subscriptions):,} subscriptions / "
        f"{len(add_on_services):,} add-on services / {len(billing):,} billing records."
    )


def validate_database(conn: sqlite3.Connection, expected_count: int = EXPECTED_CUSTOMER_COUNT) -> dict:
    """
    Validate the built database against business rules and expected record counts.

    Returns a dict of validation results; raises AssertionError on failure.
    """
    cur = conn.cursor()
    results: dict[str, int] = {}

    # 1. Row counts per table must equal expected customer count
    for table in ("customers", "subscriptions", "add_on_services", "billing"):
        count = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        results[table] = count
        assert count == expected_count, (
            f"{table}: expected {expected_count:,} rows, got {count:,}"
        )
        logger.info(f"  {table}: {count:,} rows ✓")

    # 2. customerID is unique in customers (primary key already enforces, but re-check)
    dup_customers = cur.execute(
        "SELECT customerID, COUNT(*) FROM customers GROUP BY customerID HAVING COUNT(*) > 1"
    ).fetchone()
    assert dup_customers is None, f"Duplicate customerIDs in customers: {dup_customers}"
    logger.info("  customerID uniqueness in customers ✓")

    # 3. Every customerID in child tables exists in customers (FK integrity)
    for table in ("subscriptions", "add_on_services", "billing"):
        orphans = cur.execute(
            f"SELECT COUNT(*) FROM {table} t LEFT JOIN customers c ON t.customerID = c.customerID WHERE c.customerID IS NULL"
        ).fetchone()[0]
        assert orphans == 0, f"{table}: {orphans} orphaned customerIDs"
        logger.info(f"  {table}: no orphaned customerIDs ✓")

    # 4. Churn values valid
    invalid_churn = cur.execute(
        "SELECT COUNT(*) FROM billing WHERE Churn NOT IN ('Yes', 'No')"
    ).fetchone()[0]
    assert invalid_churn == 0, f"billing: {invalid_churn} invalid Churn values"
    logger.info("  billing.Churn values valid ✓")

    # 5. Churn totals match EDA findings
    churned = cur.execute("SELECT COUNT(*) FROM billing WHERE Churn = 'Yes'").fetchone()[0]
    retained = cur.execute("SELECT COUNT(*) FROM billing WHERE Churn = 'No'").fetchone()[0]
    results["churned"] = churned
    results["retained"] = retained
    assert churned == 1_869, f"Expected 1,869 churned, got {churned}"
    assert retained == 5_174, f"Expected 5,174 retained, got {retained}"
    logger.info(f"  Churned: {churned:,} | Retained: {retained:,} ✓ (matches EDA)")

    # 6. tenure range
    bad_tenure = cur.execute(
        "SELECT COUNT(*) FROM customers WHERE tenure < 0 OR tenure > 72"
    ).fetchone()[0]
    assert bad_tenure == 0, f"customers: {bad_tenure} out-of-range tenure values"
    logger.info("  tenure range 0–72 ✓")

    # 7. TotalCharges non-negative
    bad_tc = cur.execute("SELECT COUNT(*) FROM billing WHERE TotalCharges < 0").fetchone()[0]
    assert bad_tc == 0, f"billing: {bad_tc} negative TotalCharges"
    logger.info("  TotalCharges non-negative ✓")

    # 8. tenure = 0 implies TotalCharges = 0 (business rule)
    zero_tenure_nonzero_tc = cur.execute(
        "SELECT COUNT(*) FROM customers c JOIN billing b ON c.customerID = b.customerID WHERE c.tenure = 0 AND b.TotalCharges <> 0"
    ).fetchone()[0]
    assert zero_tenure_nonzero_tc == 0, (
        f"business rule: {zero_tenure_nonzero_tc} customers with tenure=0 and TotalCharges <> 0"
    )
    logger.info("  tenure=0 => TotalCharges=0 business rule ✓")

    logger.info("All database validations passed.")
    return results


def build_database() -> None:
    """End-to-end: remove existing DB, apply schema, import data, validate."""
    if DB_PATH.exists():
        DB_PATH.unlink()
        logger.info(f"Removed existing database {DB_PATH}")

    conn = sqlite3.connect(str(DB_PATH))
    try:
        apply_schema(conn)
        df = load_cleaned_data()
        split_and_insert(df, conn)
        validation_results = validate_database(conn)
        logger.info(
            f"Database built and validated: {validation_results['customers']:,} customer records, "
            f"churn rate {validation_results['churned'] / validation_results['customers'] * 100:.2f}%."
        )
    finally:
        conn.close()

    logger.info(f"SQLite database written to {DB_PATH}")


if __name__ == "__main__":
    build_database()
