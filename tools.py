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
    print("\n[Getting Database Schema]")
    conn = None
    try:
        with psycopg2.connect(dbname="exoplanet_db") as conn:
            conn.set_session(readonly=True)
            with conn.cursor() as cur:
                # Read public tables and columns in order
                cur.execute("""
                    SELECT c.table_name, c.column_name, c.data_type
                    FROM information_schema.columns c
                    JOIN information_schema.tables t
                      ON c.table_schema = t.table_schema
                     AND c.table_name = t.table_name
                    WHERE c.table_schema = 'public'
                      AND t.table_type = 'BASE TABLE'
                    ORDER BY c.table_name, c.ordinal_position;
                """)
                tables = {}
                for table, column, data_type in cur.fetchall():
                    if table not in tables:
                        tables[table] = {
                            "columns": [], "primary_keys": [], "foreign_keys": []
                        }
                    tables[table]["columns"].append({
                        "name": column, "data_type": data_type
                    })

                # Read primary keys
                cur.execute("""
                    SELECT tc.table_name, kcu.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                      ON tc.constraint_catalog = kcu.constraint_catalog
                     AND tc.constraint_schema = kcu.constraint_schema
                     AND tc.constraint_name = kcu.constraint_name
                     AND tc.table_name = kcu.table_name
                    WHERE tc.table_schema = 'public'
                      AND tc.constraint_type = 'PRIMARY KEY'
                    ORDER BY tc.table_name, kcu.ordinal_position;
                """)
                for table, column in cur.fetchall():
                    tables[table]["primary_keys"].append(column)

                # Read foreign key references
                cur.execute("""
                    SELECT kcu.table_name, kcu.column_name,
                           referenced.table_name, referenced.column_name
                    FROM information_schema.referential_constraints rc
                    JOIN information_schema.key_column_usage kcu
                      ON rc.constraint_catalog = kcu.constraint_catalog
                     AND rc.constraint_schema = kcu.constraint_schema
                     AND rc.constraint_name = kcu.constraint_name
                    JOIN information_schema.key_column_usage referenced
                      ON rc.unique_constraint_catalog = referenced.constraint_catalog
                     AND rc.unique_constraint_schema = referenced.constraint_schema
                     AND rc.unique_constraint_name = referenced.constraint_name
                     AND kcu.position_in_unique_constraint = referenced.ordinal_position
                    WHERE kcu.table_schema = 'public'
                    ORDER BY kcu.table_name, kcu.ordinal_position;
                """)
                for table, column, referenced_table, referenced_column in cur.fetchall():
                    tables[table]["foreign_keys"].append({
                        "column": column,
                        "references_table": referenced_table,
                        "references_column": referenced_column
                    })

        return {"tables": tables}
    except Exception as e:
        return {"error": str(e)}
    finally:
        # Close the connection after the transaction
        if conn is not None:
            conn.close()


def compare_planets(planet_names: list[str], attributes: list[str]) -> dict:
    """Compares multiple planets based on selected attributes."""
    print(f"\n[Comparing Planets]: {planet_names} on {attributes}")
    # Map attributes to columns and units; radius and mass refer to planets
    fields = {
        "radius": ("p.radius", "Earth Radius"),
        "mass": ("p.mass", "Earth Mass"),
        "orbital_period": ("p.orbital_period", "Days"),
        "equilibrium_temp": ("e.equilibrium_temp", "K"),
        "insolation_flux": ("e.insolation_flux", "Earth Flux"),
        "planet_density": ("e.planet_density", "g/cm^3"),
        "host_name": ("h.name", None),
        "host_temperature": ("h.temperature", "K"),
        "host_mass": ("h.mass", "Solar Mass"),
        "host_radius": ("h.radius", "Solar Radius"),
        "spectral_type": ("h.spectral_type", None),
        "num_stars_in_system": ("h.num_stars_in_system", None),
        "num_planets_in_system": ("h.num_planets_in_system", None),
        "distance": ("s.distance", "pc"),
        "v_magnitude": ("s.v_magnitude", "mag"),
        "k_magnitude": ("s.k_magnitude", "mag"),
        "gaia_magnitude": ("s.gaia_magnitude", "mag"),
        "discovery_method": ("p.discovery_method", None),
        "discovery_year": ("p.discovery_year", "Year"),
        "facility_name": ("d.facility_name", None)
    }

    if len(set(planet_names)) < 2:
        return {"error": "Please provide at least two different planet names."}
    if not attributes:
        return {"error": "Please provide at least one attribute."}
    for attribute in attributes:
        if attribute not in fields:
            return {"error": f"Unknown attribute: {attribute}"}

    # Use mapped columns and parameterized planet names
    selected = ", ".join(fields[attribute][0] for attribute in attributes)
    query = f"""
        SELECT p.name, {selected}
        FROM planets p
        LEFT JOIN planetary_environment e ON p.planet_id = e.planet_id
        LEFT JOIN host_stars h ON p.star_id = h.star_id
        LEFT JOIN stellar_photometry s ON h.star_id = s.star_id
        LEFT JOIN discovery_facility d ON p.facility_id = d.facility_id
        WHERE p.name = ANY(%s)
        ORDER BY p.name;
    """

    conn = None
    try:
        with psycopg2.connect(dbname="exoplanet_db") as conn:
            conn.set_session(readonly=True)
            with conn.cursor() as cur:
                cur.execute(query, (planet_names,))
                rows = cur.fetchall()

        # Match execute_sql's numeric conversion and result format
        cleaned_rows = [
            [float(v) if isinstance(v, Decimal) else v for v in r]
            for r in rows
        ]
        return {
            "columns": ["name"] + attributes,
            "rows": cleaned_rows,
            "row_count": len(rows),
            "units": {attribute: fields[attribute][1] for attribute in attributes}
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        if conn is not None:
            conn.close()



