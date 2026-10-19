-- Run all statements in the same session
-- Use synthetic data for the demo
BEGIN;

-- D1: Insert a test planet
INSERT INTO planets
    (star_id, facility_id, name, discovery_method, discovery_year,
     orbital_period, radius, mass)
VALUES (
    (SELECT star_id FROM host_stars WHERE name = 'K2-18'),
    (SELECT facility_id FROM discovery_facility WHERE facility_name = 'K2'),
    '__DEMO_ONLY_WILL_PLANET__', 'Synthetic demo', 2026, 50.0, 1.20, 2.00
)
RETURNING planet_id, name, radius;

-- D2: Add the planetary environment
INSERT INTO planetary_environment
    (planet_id, equilibrium_temp, insolation_flux, planet_density)
SELECT planet_id, 250.0, 0.8, 5.0
FROM planets WHERE name = '__DEMO_ONLY_WILL_PLANET__'
RETURNING *;

-- D3: Update the planet radius
UPDATE planets SET radius = 1.30
WHERE name = '__DEMO_ONLY_WILL_PLANET__'
RETURNING name, radius;

-- D4: Delete the test planet and its related environment
DELETE FROM planets WHERE name = '__DEMO_ONLY_WILL_PLANET__'
RETURNING planet_id, name;

-- D5: Check for remaining demo data and orphan environment rows
SELECT (SELECT COUNT(*) FROM planets
        WHERE name = '__DEMO_ONLY_WILL_PLANET__') AS demo,
       (SELECT COUNT(*) FROM planetary_environment AS e
        LEFT JOIN planets AS p ON p.planet_id = e.planet_id
        WHERE p.planet_id IS NULL) AS orphan_rows;

-- Roll back the demo
ROLLBACK;
