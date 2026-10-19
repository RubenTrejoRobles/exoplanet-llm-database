-- Q1: Transit discoveries in 2022
SELECT name, discovery_year, discovery_method
FROM planets
WHERE discovery_year = 2022 AND discovery_method = 'Transit'
ORDER BY name;

-- Q2: Planets smaller than 1.5 Earth radii
SELECT name, radius AS earth
FROM planets
WHERE radius < 1.5
ORDER BY radius, name;

-- Q3: Facility with the most discoveries in this dataset
SELECT f.facility_name, COUNT(*) AS count
FROM discovery_facility AS f
JOIN planets AS p ON p.facility_id = f.facility_id
GROUP BY f.facility_id, f.facility_name
ORDER BY count DESC
FETCH FIRST 1 ROW WITH TIES;

-- Q4: Multi-planet systems around M dwarfs
SELECT COUNT(*) AS m_dwarf_system
FROM host_stars
WHERE spectral_type LIKE 'M% V' AND num_planets_in_system > 1;

-- Q5: Smaller and denser planets around G-type stars
SELECT p.name, s.name AS host, s.spectral_type,
       p.radius AS earth, e.planet_density AS density
FROM planets AS p
JOIN host_stars AS s ON s.star_id = p.star_id
JOIN planetary_environment AS e ON e.planet_id = p.planet_id
WHERE s.spectral_type LIKE 'G%'
  AND p.radius < 1.0 AND e.planet_density > 5.51
ORDER BY p.name;

-- Q6: Planets below 300 K around stars cooler than 5772 K
SELECT p.name, e.equilibrium_temp AS temp,
       s.temperature AS host_temp
FROM planets AS p
JOIN host_stars AS s ON s.star_id = p.star_id
JOIN planetary_environment AS e ON e.planet_id = p.planet_id
WHERE e.equilibrium_temp < 300 AND s.temperature < 5772
ORDER BY e.equilibrium_temp, p.name;

-- Q7: Compare Kepler-186 f and Kepler-452 b
SELECT p.name, p.radius AS earth,
       p.orbital_period AS period,
       e.equilibrium_temp AS temp,
       e.insolation_flux AS insolation
FROM planets AS p
LEFT JOIN planetary_environment AS e ON e.planet_id = p.planet_id
WHERE p.name IN ('Kepler-186 f', 'Kepler-452 b')
ORDER BY p.name;
