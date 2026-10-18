import csv
import psycopg2

def clean_val(val, val_type):
    if not val or val.strip() == "":
        return None
    try:
        return val_type(val)
    except ValueError:
        return None

def populate_database(csv_path):
    conn = psycopg2.connect(
        dbname="postgres",
        user="postgres",
        password="sand", 
        host="localhost",
        port="5432"
    )
    cur = conn.cursor()

    # Clear out any partial data
    cur.execute("TRUNCATE TABLE Planets, Planetary_Environment, Stellar_Photometry, Host_Stars, Discovery_Facility CASCADE;")
    conn.commit()

    facilities, stars = {}, {}

    with open(csv_path, mode="r", encoding="utf-8") as f:
        lines = (line for line in f if not line.startswith("#"))
        reader = csv.DictReader(lines)

        for row in reader:
            # skip blank rows
            if not row.get("pl_name"):
                continue

            # 1. Discovery Facility
            facility_name = row.get("disc_facility")
            if facility_name and facility_name not in facilities:
                cur.execute(
                    "INSERT INTO Discovery_Facility (facility_name) VALUES (%s) RETURNING facility_id;",
                    (facility_name,)
                )
                facilities[facility_name] = cur.fetchone()[0]
            fac_id = facilities.get(facility_name)

            # 2. Host Star
            star_name = row.get("hostname")
            if star_name and star_name not in stars:
                cur.execute(
                    """
                    INSERT INTO Host_Stars (
                        name, spectral_type, temperature, radius, mass, 
                        num_stars_in_system, num_planets_in_system
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING star_id;
                    """,
                    (
                        star_name, row.get("st_spectype") or None,
                        clean_val(row.get("st_teff"), float), clean_val(row.get("st_rad"), float),
                        clean_val(row.get("st_mass"), float), clean_val(row.get("sy_snum"), int),
                        clean_val(row.get("sy_pnum"), int),
                    )
                )
                star_id = cur.fetchone()[0]
                stars[star_name] = star_id

                # 3. Stellar Photometry
                cur.execute(
                    """
                    INSERT INTO Stellar_Photometry (
                        star_id, distance, v_magnitude, gaia_magnitude, k_magnitude
                    ) VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING;
                    """,
                    (
                        star_id, clean_val(row.get("sy_dist"), float),
                        clean_val(row.get("sy_vmag"), float), clean_val(row.get("sy_gaiamag"), float),
                        clean_val(row.get("sy_kmag"), float),
                    )
                )
            s_id = stars.get(star_name)

            # 4. Planets
            cur.execute(
                """
                INSERT INTO Planets (
                    name, discovery_method, discovery_year, radius, 
                    orbital_period, mass, star_id, facility_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING planet_id;
                """,
                (
                    row.get("pl_name"), row.get("discoverymethod") or None,
                    clean_val(row.get("disc_year"), int), clean_val(row.get("pl_rade"), float),
                    clean_val(row.get("pl_orbper"), float), clean_val(row.get("pl_bmasse"), float),
                    s_id, fac_id,
                )
            )
            planet_id = cur.fetchone()[0]

            # 5. Planetary Environment
            cur.execute(
                """
                INSERT INTO Planetary_Environment (
                    planet_id, equilibrium_temp, planet_density, insolation_flux
                ) VALUES (%s, %s, %s, %s);
                """,
                (
                    planet_id, clean_val(row.get("pl_eqt"), float),
                    clean_val(row.get("pl_dens"), float), clean_val(row.get("pl_insol"), float),
                )
            )

    conn.commit()
    cur.close()
    conn.close()
    print("Database populated successfully.")

if __name__ == "__main__":
    populate_database("exoplanets.csv")