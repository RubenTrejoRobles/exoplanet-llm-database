import psycopg2
import os

def create_database():
    os.system("createdb exoplanet_db 2>/dev/null")
    
    ddl_commands = """
    -- Drop existing tables 
    DROP SCHEMA public CASCADE;
    CREATE SCHEMA public;

    -- Create independent Parent tables first
    CREATE TABLE host_stars (
        star_id SERIAL PRIMARY KEY,
        name TEXT,
        num_stars_in_system INT,
        num_planets_in_system INT,
        spectral_type TEXT,
        temperature NUMERIC,
        mass NUMERIC,
        radius NUMERIC
    );

    CREATE TABLE discovery_facility (
        facility_id SERIAL PRIMARY KEY,
        facility_name TEXT
    );

    CREATE TABLE stellar_photometry (
        star_id INT PRIMARY KEY,
        distance NUMERIC,
        v_magnitude NUMERIC,
        k_magnitude NUMERIC,
        gaia_magnitude NUMERIC,
        CONSTRAINT fk_star FOREIGN KEY (star_id) REFERENCES host_stars(star_id) 
        ON DELETE CASCADE
    );

    CREATE TABLE planets (
        planet_id SERIAL PRIMARY KEY,
        star_id INT,
        facility_id INT,
        name TEXT,
        discovery_method TEXT,
        discovery_year INT,
        orbital_period NUMERIC,
        radius NUMERIC,
        mass NUMERIC,
        CONSTRAINT fk_planet_star FOREIGN KEY (star_id) REFERENCES host_stars(star_id) 
        ON DELETE CASCADE,
        CONSTRAINT fk_planet_facility FOREIGN KEY (facility_id) REFERENCES discovery_facility(facility_id) 
        ON DELETE SET NULL
    );

    CREATE TABLE planetary_environment (
        planet_id INT PRIMARY KEY,
        equilibrium_temp NUMERIC,
        insolation_flux NUMERIC,
        planet_density NUMERIC,
        CONSTRAINT fk_environment_planet FOREIGN KEY (planet_id) REFERENCES planets(planet_id) 
        ON DELETE CASCADE
    );
    """
    
    print("Connecting to PostgreSQL database 'exoplanet_db'")
    conn = psycopg2.connect(dbname='exoplanet_db')
    cur = conn.cursor()
    
    
    cur.execute(ddl_commands)
    conn.commit()
    print("Success! All 5 tables created successfully.")
    



if __name__ == "__main__":
    create_database()