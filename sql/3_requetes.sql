-- =====================================================================
-- 10 requêtes pour apprendre le SQL sur la base du projet.
-- À lancer une par une dans DB Browser (onglet « Exécuter le SQL »).
-- =====================================================================

-- Q1. Voir les 5 premières lignes d'une table
SELECT * FROM dim_region LIMIT 5;

-- Q2. Filtrer : les provinces de la région numéro 4
SELECT province FROM dim_province WHERE region_id = 4 ORDER BY province;

-- Q3. Joindre : le nom de la région à côté de chaque province
SELECT p.province, r.region
FROM dim_province p
JOIN dim_region r ON r.region_id = p.region_id
ORDER BY r.region, p.province;

-- Q4. Compter : combien de provinces par région ?
SELECT r.region, COUNT(*) AS nb_provinces
FROM dim_province p
JOIN dim_region r ON r.region_id = p.region_id
GROUP BY r.region
ORDER BY nb_provinces DESC, r.region;

-- Q5. Additionner : propriétés des femmes et des hommes en 2025
SELECT sexe, SUM(nb_proprietes) AS total
FROM v_propriete
WHERE annee = 2025 AND nb_ok = 1
GROUP BY sexe;

-- Q6. Calculer une part : l'indicateur A1.a en 2025
SELECT 100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_proprietes END)
             / SUM(nb_proprietes) AS a1a
FROM v_propriete
WHERE annee = 2025 AND nb_ok = 1;

-- Q7. Filtrer après le calcul (HAVING) : les régions au-dessus de 28 % en 2025
SELECT region, 100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_proprietes END)
                     / SUM(nb_proprietes) AS a1a
FROM v_propriete
WHERE annee = 2025 AND nb_ok = 1
GROUP BY region
HAVING 100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_proprietes END) / SUM(nb_proprietes) > 28
ORDER BY a1a DESC;

-- Q8. Classer (fonction de fenêtre) : le rang de chaque région en 2025
SELECT RANK() OVER (ORDER BY a1a_nombre DESC) AS rang, region, a1a_nombre
FROM v_a1_region
WHERE annee = 2025
ORDER BY rang;

-- Q9. Comparer à l'année précédente (LAG) : la progression nationale
SELECT annee, a1a_nombre,
       a1a_nombre - LAG(a1a_nombre) OVER (ORDER BY annee) AS variation_en_points
FROM v_a1_national
ORDER BY annee;

-- Q10. Requête en deux temps (WITH) : la plus forte hausse entre 2019 et 2025
WITH debut AS (SELECT region, a1a_nombre FROM v_a1_region WHERE annee = 2019),
     fin   AS (SELECT region, a1a_nombre FROM v_a1_region WHERE annee = 2025)
SELECT fin.region, fin.a1a_nombre - debut.a1a_nombre AS hausse_en_points
FROM fin
JOIN debut ON debut.region = fin.region
ORDER BY hausse_en_points DESC
LIMIT 3;
