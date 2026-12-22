-- =====================================================================
-- 18 requêtes d'analyse sur la base du projet.
-- À lancer une par une dans DB Browser (onglet « Exécuter le SQL »).
-- Q1 à Q10 : les bases. Q11 à Q18 : les questions d'un analyste (fonctions de fenêtre).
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

-- Q11. Classer dans chaque région (PARTITION BY) : rang national et rang régional
SELECT province, region, ROUND(CAST(a1a_nombre AS NUMERIC), 1) AS a1a,
       RANK() OVER (ORDER BY a1a_nombre DESC) AS rang_national,
       RANK() OVER (PARTITION BY region ORDER BY a1a_nombre DESC) AS rang_regional
FROM v_a1_province
WHERE annee = 2025
ORDER BY rang_national;

-- Q12. Les 3 meilleures provinces de chaque région (WITH + ROW_NUMBER)
WITH classement AS (
    SELECT region, province, a1a_nombre,
           ROW_NUMBER() OVER (PARTITION BY region ORDER BY a1a_nombre DESC) AS rang
    FROM v_a1_province WHERE annee = 2025)
SELECT region, rang, province, ROUND(CAST(a1a_nombre AS NUMERIC), 1) AS a1a
FROM classement
WHERE rang <= 3
ORDER BY region, rang;

-- Q13. Couper en 4 groupes égaux (NTILE) : le quart des provinces à aider en priorité
WITH quarts AS (
    SELECT province, region, a1a_nombre, NTILE(4) OVER (ORDER BY a1a_nombre) AS quart
    FROM v_a1_province WHERE annee = 2025)
SELECT province, region, ROUND(CAST(a1a_nombre AS NUMERIC), 1) AS a1a
FROM quarts
WHERE quart = 1
ORDER BY a1a_nombre;

-- Q14. Le poids de chaque région dans le total (SUM OVER)
SELECT region, nb_total,
       ROUND(CAST(100.0 * nb_total / SUM(nb_total) OVER () AS NUMERIC), 1) AS poids_pct
FROM v_a1_region
WHERE annee = 2025
ORDER BY nb_total DESC;

-- Q15. Lisser une courbe : la moyenne mobile sur 3 ans
SELECT annee, a1a_nombre,
       AVG(a1a_nombre) OVER (ORDER BY annee ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
         AS moyenne_3_ans
FROM v_a1_national
ORDER BY annee;

-- Q16. Un tableau croisé : la part des femmes par vocation, en ville et à la campagne
SELECT vocation,
  ROUND(CAST(100.0 * SUM(CASE WHEN milieu = 'Urbain' AND sexe = 'Femme' THEN nb_proprietes END)
        / SUM(CASE WHEN milieu = 'Urbain' THEN nb_proprietes END) AS NUMERIC), 1) AS urbain,
  ROUND(CAST(100.0 * SUM(CASE WHEN milieu = 'Rural' AND sexe = 'Femme' THEN nb_proprietes END)
        / SUM(CASE WHEN milieu = 'Rural' THEN nb_proprietes END) AS NUMERIC), 1) AS rural
FROM v_propriete
WHERE annee = 2025 AND nb_ok = 1
GROUP BY vocation
ORDER BY vocation;

-- Q17. L'indice de parité sur les terres collectives : combien de femmes pour un homme ?
SELECT annee,
       ROUND(CAST(1.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_proprietes END)
             / SUM(CASE WHEN sexe = 'Homme' THEN nb_proprietes END) AS NUMERIC), 3)
         AS femmes_pour_un_homme
FROM v_propriete
WHERE statut = 'Terres des Collectivités Ethniques (TCE)' AND nb_ok = 1
GROUP BY annee
ORDER BY annee;

-- Q18. Contrôle : y a-t-il des lignes sans province ? (il faut obtenir 0)
SELECT COUNT(*) AS lignes_orphelines
FROM fact_propriete f
LEFT JOIN dim_province p ON p.province_id = f.province_id
WHERE p.province_id IS NULL;
