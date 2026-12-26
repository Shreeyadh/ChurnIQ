"""
Automated database validation tests for ChurnIQ Phase 5 (SQL Business Analysis).

These tests verify that the SQLite database (data/processed/churniq.db) built by
src/build_database.py is well-formed, complete, and consistent with the cleaned
dataset and Phase 4 EDA reference values.

They run independently of any modeling stage and use only the Python standard
library (sqlite3) so no external database server or package is required.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "processed" / "churniq.db"
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"

# Expected reference values (validated against Phase 4 EDA findings)
EXPECTED_TOTAL_CUSTOMERS = 7043
EXPECTED_CHURNED = 1869
EXPECTED_RETAINED = 5174
EXPECTED_TABLES = ("customers", "subscriptions", "add_on_services", "billing")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def conn() -> sqlite3.Connection:
    """Open a read-only connection to the churniq.db database once per module."""
    if not DB_PATH.exists():
        pytest.skip(f"Database not found at {DB_PATH}. Run src/build_database.py first.")
    connection = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        yield connection
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Tests: Database existence and tables
# ---------------------------------------------------------------------------
def test_database_exists(conn: sqlite3.Connection) -> None:
    """The churniq.db database file must exist and be openable."""
    assert DB_PATH.exists(), f"Database file missing at {DB_PATH}"


def test_all_tables_exist(conn: sqlite3.Connection) -> None:
    """All four expected tables must exist in the database."""
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    actual_tables = {row[0] for row in cursor.fetchall()}
    for table in EXPECTED_TABLES:
        assert table in actual_tables, f"Table '{table}' is missing from the database"


# ---------------------------------------------------------------------------
# Tests: Row counts
# ---------------------------------------------------------------------------
def test_customers_row_count(conn: sqlite3.Connection) -> None:
    """The customers table must contain exactly 7,043 rows."""
    count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    assert count == EXPECTED_TOTAL_CUSTOMERS, \
        f"Expected {EXPECTED_TOTAL_CUSTOMERS} customers, got {count}"


def test_subscriptions_row_count(conn: sqlite3.Connection) -> None:
    """The subscriptions table must contain exactly 7,043 rows (one per customer)."""
    count = conn.execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0]
    assert count == EXPECTED_TOTAL_CUSTOMERS, \
        f"Expected {EXPECTED_TOTAL_CUSTOMERS} subscriptions, got {count}"


def test_add_on_services_row_count(conn: sqlite3.Connection) -> None:
    """The add_on_services table must contain exactly 7,043 rows (one per customer)."""
    count = conn.execute("SELECT COUNT(*) FROM add_on_services").fetchone()[0]
    assert count == EXPECTED_TOTAL_CUSTOMERS, \
        f"Expected {EXPECTED_TOTAL_CUSTOMERS} add_on_services, got {count}"


def test_billing_row_count(conn: sqlite3.Connection) -> None:
    """The billing table must contain exactly 7,043 rows (one per customer)."""
    count = conn.execute("SELECT COUNT(*) FROM billing").fetchone()[0]
    assert count == EXPECTED_TOTAL_CUSTOMERS, \
        f"Expected {EXPECTED_TOTAL_CUSTOMERS} billing rows, got {count}"


# ---------------------------------------------------------------------------
# Tests: Primary key uniqueness and foreign key integrity
# ---------------------------------------------------------------------------
def test_customer_id_unique_in_customers(conn: sqlite3.Connection) -> None:
    """customerID must be unique in the customers table (primary key)."""
    duplicates = conn.execute(
        "SELECT customerID, COUNT(*) AS n FROM customers GROUP BY customerID HAVING n > 1"
    ).fetchall()
    assert duplicates == [], \
        f"Duplicate customerIDs in customers table: {duplicates}"


def test_no_orphaned_subscriptions(conn: sqlite3.Connection) -> None:
    """Every customerID in subscriptions must exist in customers (no orphans)."""
    orphans = conn.execute(
        """
        SELECT s.customerID FROM subscriptions s
        LEFT JOIN customers c ON s.customerID = c.customerID
        WHERE c.customerID IS NULL
        """
    ).fetchall()
    assert orphans == [], \
        f"{len(orphans)} orphaned customerIDs in subscriptions table"


def test_no_orphaned_add_on_services(conn: sqlite3.Connection) -> None:
    """Every customerID in add_on_services must exist in customers (no orphans)."""
    orphans = conn.execute(
        """
        SELECT a.customerID FROM add_on_services a
        LEFT JOIN customers c ON a.customerID = c.customerID
        WHERE c.customerID IS NULL
        """
    ).fetchall()
    assert orphans == [], \
        f"{len(orphans)} orphaned customerIDs in add_on_services table"


def test_no_orphaned_billing(conn: sqlite3.Connection) -> None:
    """Every customerID in billing must exist in customers (no orphans)."""
    orphans = conn.execute(
        """
        SELECT b.customerID FROM billing b
        LEFT JOIN customers c ON b.customerID = c.customerID
        WHERE c.customerID IS NULL
        """
    ).fetchall()
    assert orphans == [], \
        f"{len(orphans)} orphaned customerIDs in billing table"


def test_customer_ids_match_across_tables(conn: sqlite3.Connection) -> None:
    """The set of customerIDs must be identical across all four tables."""
    counts = {}
    for table in EXPECTED_TABLES:
        counts[table] = {
            row[0] for row in conn.execute(f"SELECT customerID FROM {table}")
        }
    base = counts["customers"]
    for table in EXPECTED_TABLES[1:]:
        assert counts[table] == base, \
            f"customerID set mismatch between customers and {table}"


# ---------------------------------------------------------------------------
# Tests: Categorical values and churn distribution
# ---------------------------------------------------------------------------
def test_churn_values_valid(conn: sqlite3.Connection) -> None:
    """billing.Churn must contain only 'Yes' or 'No'."""
    invalid = conn.execute(
        "SELECT COUNT(*) FROM billing WHERE Churn NOT IN ('Yes', 'No')"
    ).fetchone()[0]
    assert invalid == 0, f"{invalid} rows have invalid Churn values"


def test_churn_distribution_matches_eda(conn: sqlite3.Connection) -> None:
    """Churn distribution must match Phase 4 EDA: 1,869 churned / 5,174 retained."""
    churned = conn.execute(
        "SELECT COUNT(*) FROM billing WHERE Churn = 'Yes'"
    ).fetchone()[0]
    retained = conn.execute(
        "SELECT COUNT(*) FROM billing WHERE Churn = 'No'"
    ).fetchone()[0]
    assert churned == EXPECTED_CHURNED, \
        f"Expected {EXPECTED_CHURNED} churned, got {churned}"
    assert retained == EXPECTED_RETAINED, \
        f"Expected {EXPECTED_RETAINED} retained, got {retained}"


# ---------------------------------------------------------------------------
# Tests: Value ranges
# ---------------------------------------------------------------------------
def test_tenure_range(conn: sqlite3.Connection) -> None:
    """tenure must be between 0 and 72 (inclusive)."""
    min_tenure, max_tenure = conn.execute(
        "SELECT MIN(tenure), MAX(tenure) FROM customers"
    ).fetchone()
    assert min_tenure >= 0, f"Negative tenure values found: min={min_tenure}"
    assert max_tenure <= 72, f"Unexpected tenure max: {max_tenure}"


def test_monthly_charges_non_negative(conn: sqlite3.Connection) -> None:
    """MonthlyCharges must be non-negative in billing."""
    negatives = conn.execute(
        "SELECT COUNT(*) FROM billing WHERE MonthlyCharges < 0"
    ).fetchone()[0]
    assert negatives == 0, f"{negatives} rows have negative MonthlyCharges"


def test_total_charges_non_negative(conn: sqlite3.Connection) -> None:
    """TotalCharges must be non-negative in billing."""
    negatives = conn.execute(
        "SELECT COUNT(*) FROM billing WHERE TotalCharges < 0"
    ).fetchone()[0]
    assert negatives == 0, f"{negatives} rows have negative TotalCharges"


# ---------------------------------------------------------------------------
# Tests: Business rules
# ---------------------------------------------------------------------------
def test_zero_tenure_total_charges_is_zero(conn: sqlite3.Connection) -> None:
    """All customers with tenure=0 must have TotalCharges=0 (business rule)."""
    violations = conn.execute(
        """
        SELECT COUNT(*)
        FROM customers c
        JOIN billing b ON c.customerID = b.customerID
        WHERE c.tenure = 0 AND b.TotalCharges <> 0
        """
    ).fetchone()[0]
    assert violations == 0, \
        f"{violations} customers with tenure=0 have non-zero TotalCharges"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
