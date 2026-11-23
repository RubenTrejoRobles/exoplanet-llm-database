from decimal import Decimal
import psycopg2

def execute_sql(query: str) -> dict:
    """Executes a read-only SQL query on exoplanet_db."""
    print(f"\n[Executing SQL]: {query.strip()}")
    # Simple check to block any data modification
    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "CREATE"]
    if any(word in query.upper().split() for word in forbidden):
        return {"error": "Only SELECT queries are allowed."}

    try:
        conn = psycopg2.connect(dbname="exoplanet_db")
        conn.set_session(readonly=True)
        cur = conn.cursor()
        cur.execute(query)

        cols = [desc[0] for desc in cur.description] if cur.description else []
        rows = cur.fetchall()

        # convert decimals so they can be serialized easily
        cleaned_rows = [
            [float(v) if isinstance(v, Decimal) else v for v in r]
            for r in rows
        ]

        cur.close()
        conn.close()

        return {"columns": cols, "rows": cleaned_rows[:100], "row_count": len(rows)}
    except Exception as e:
        return {"error": str(e)}


def get_database_schema() -> dict:
    """Returns the database schema."""
    return {"status": "not implemented"}


def compare_planets(planet_names: list[str], attributes: list[str]) -> dict:
    """Compares multiple planets based on selected attributes."""
    return {"status": "not implemented"}


def verify_result(result: dict) -> dict:
    """Verifies the sanity of a query result."""
    return {"status": "not implemented"}
