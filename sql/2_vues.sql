-- =====================================================================
-- Vues du projet CIFF. Une vue est une requête enregistrée sous un nom :
-- elle ne stocke rien, elle recalcule à chaque lecture.
-- Partie 1 : les faits avec leurs textes. Partie 2 : les indicateurs.
-- =====================================================================

-- ------------------------------------------------ 1. les faits lisibles
CREATE VIEW v_propriete AS
SELECT a.annee, r.region, r.abr, p.province, s.sexe, v.vocation, st.statut, m.milieu, g.regime,
       f.nb_proprietes, f.superficie_ha, f.valeur_mad, f.nb_expl_directe, f.nb_hypotheque,
       f.nb_ok, f.sup_ok, f.val_ok
FROM fact_propriete f
JOIN dim_annee    a  ON a.annee_id    = f.annee_id
JOIN dim_province p  ON p.province_id = f.province_id
JOIN dim_region   r  ON r.region_id   = p.region_id
JOIN dim_sexe     s  ON s.sexe_id     = f.sexe_id
JOIN dim_vocation v  ON v.vocation_id = f.vocation_id
JOIN dim_statut   st ON st.statut_id  = f.statut_id
JOIN dim_milieu   m  ON m.milieu_id   = f.milieu_id
JOIN dim_regime   g  ON g.regime_id   = f.regime_id;

CREATE VIEW v_exploitation AS
SELECT a.annee, r.region, r.abr, p.province, s.sexe, v.vocation, o.mode,
       f.nb_exploitations, f.superficie_ha, f.nb_ok, f.sup_ok
FROM fact_exploitation f
JOIN dim_annee    a ON a.annee_id    = f.annee_id
JOIN dim_province p ON p.province_id = f.province_id
JOIN dim_region   r ON r.region_id   = p.region_id
JOIN dim_sexe     s ON s.sexe_id     = f.sexe_id
JOIN dim_vocation v ON v.vocation_id = f.vocation_id
JOIN dim_mode     o ON o.mode_id     = f.mode_id;

CREATE VIEW v_revendication AS
SELECT a.annee, r.region, r.abr, s.sexe, n.nature, c.recours,
       f.nb_cas, f.superficie_ha, f.nb_resolus, f.nb_ok, f.sup_ok
FROM fact_revendication f
JOIN dim_annee   a ON a.annee_id   = f.annee_id
JOIN dim_region  r ON r.region_id  = f.region_id
JOIN dim_sexe    s ON s.sexe_id    = f.sexe_id
JOIN dim_nature  n ON n.nature_id  = f.nature_id
JOIN dim_recours c ON c.recours_id = f.recours_id;

-- ------------------------------------------------ 2. les indicateurs
-- A1 : part des femmes dans les propriétés (nombre, superficie, valeur)
CREATE VIEW v_a1_national AS
SELECT annee,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes) AS a1a_nombre,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha) AS a1b_superficie,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN val_ok * valeur_mad END)
        / SUM(val_ok * valeur_mad) AS a1c_valeur
FROM v_propriete
GROUP BY annee;

CREATE VIEW v_a1_region AS
SELECT annee, region, abr,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes) AS a1a_nombre,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha) AS a1b_superficie,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN val_ok * valeur_mad END)
        / SUM(val_ok * valeur_mad) AS a1c_valeur,
  SUM(nb_ok * nb_proprietes) AS nb_total
FROM v_propriete
GROUP BY annee, region, abr;

CREATE VIEW v_a1_province AS
SELECT annee, region, province,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes) AS a1a_nombre,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha) AS a1b_superficie,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN val_ok * valeur_mad END)
        / SUM(val_ok * valeur_mad) AS a1c_valeur
FROM v_propriete
GROUP BY annee, region, province;

-- A1 décliné selon 4 critères : UNION ALL empile les 4 résultats
CREATE VIEW v_a1_critere AS
SELECT annee, 'Vocation' AS critere, vocation AS modalite,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes) AS a1a_nombre,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha) AS a1b_superficie
FROM v_propriete GROUP BY annee, vocation
UNION ALL
SELECT annee, 'Statut foncier', statut,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes),
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha)
FROM v_propriete GROUP BY annee, statut
UNION ALL
SELECT annee, 'Milieu', milieu,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes),
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha)
FROM v_propriete GROUP BY annee, milieu
UNION ALL
SELECT annee, 'Régime juridique', regime,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_proprietes END)
        / SUM(nb_ok * nb_proprietes),
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha)
FROM v_propriete GROUP BY annee, regime;

-- A1 par tranche d'âge
CREATE VIEW v_a1_age AS
SELECT a.annee, t.tranche_id, t.tranche,
  SUM(CASE WHEN s.sexe = 'Femme' THEN f.nb_ok * f.nb_proprietes END) AS nb_femmes,
  SUM(CASE WHEN s.sexe = 'Homme' THEN f.nb_ok * f.nb_proprietes END) AS nb_hommes,
  100.0 * SUM(CASE WHEN s.sexe = 'Femme' THEN f.nb_ok * f.nb_proprietes END)
        / SUM(f.nb_ok * f.nb_proprietes) AS a1a_nombre
FROM fact_age f
JOIN dim_annee   a ON a.annee_id   = f.annee_id
JOIN dim_tranche t ON t.tranche_id = f.tranche_id
JOIN dim_sexe    s ON s.sexe_id    = f.sexe_id
GROUP BY a.annee, t.tranche_id, t.tranche;

-- A2 : part des femmes dans les exploitations agricoles
CREATE VIEW v_a2_region AS
SELECT annee, region, abr,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_exploitations END)
        / SUM(nb_ok * nb_exploitations) AS a2a_nombre,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha) AS a2b_superficie
FROM v_exploitation
GROUP BY annee, region, abr;

-- A3 : parmi les propriétés DES FEMMES, part exploitée directement et part hypothéquée
-- (la ligne Homme sert seulement de comparaison)
CREATE VIEW v_a3_region AS
SELECT annee, region, abr, sexe,
  100.0 * SUM(nb_ok * nb_expl_directe) / SUM(nb_ok * nb_proprietes) AS a3a_directe,
  100.0 * SUM(nb_ok * nb_hypotheque)   / SUM(nb_ok * nb_proprietes) AS a3a_quater_hypotheque
FROM v_propriete
GROUP BY annee, region, abr, sexe;

-- A4 : part des femmes dans les revendications, et taux de résolution
CREATE VIEW v_a4_region AS
SELECT annee, region, abr,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_cas END)
        / SUM(nb_ok * nb_cas) AS a4a_cas,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
        / SUM(sup_ok * superficie_ha) AS a4b_superficie,
  100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_resolus END)
        / SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_cas END) AS a4c_resolution,
  100.0 * SUM(CASE WHEN sexe = 'Homme' THEN nb_ok * nb_resolus END)
        / SUM(CASE WHEN sexe = 'Homme' THEN nb_ok * nb_cas END) AS resolution_hommes
FROM v_revendication
GROUP BY annee, region, abr;

-- G1.1 : part des femmes parmi les membres des instances
CREATE VIEW v_g1_instance AS
SELECT a.annee, i.instance,
  SUM(f.nb_ok * f.nb_membres) AS nb_membres,
  100.0 * SUM(CASE WHEN s.sexe = 'Femme' THEN f.nb_ok * f.nb_membres END)
        / SUM(f.nb_ok * f.nb_membres) AS g11_presence
FROM fact_gouvernance f
JOIN dim_annee    a ON a.annee_id    = f.annee_id
JOIN dim_instance i ON i.instance_id = f.instance_id
JOIN dim_sexe     s ON s.sexe_id     = f.sexe_id
GROUP BY a.annee, i.instance;

-- ------------------------------------------------ 3. la synthèse : les 11 sous-indicateurs
CREATE VIEW v_synthese AS
SELECT p.annee, p.a1a_nombre, p.a1b_superficie, p.a1c_valeur,
       e.a2a_nombre, e.a2b_superficie, d.a3a_directe, d.a3a_quater_hypotheque,
       r.a4a_cas, r.a4b_superficie, r.a4c_resolution, g.g11_presence
FROM v_a1_national p
JOIN (SELECT annee,
        100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_exploitations END)
              / SUM(nb_ok * nb_exploitations) AS a2a_nombre,
        100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
              / SUM(sup_ok * superficie_ha) AS a2b_superficie
      FROM v_exploitation GROUP BY annee) e ON e.annee = p.annee
JOIN (SELECT annee,
        100.0 * SUM(nb_ok * nb_expl_directe) / SUM(nb_ok * nb_proprietes) AS a3a_directe,
        100.0 * SUM(nb_ok * nb_hypotheque) / SUM(nb_ok * nb_proprietes)
          AS a3a_quater_hypotheque
      FROM v_propriete WHERE sexe = 'Femme' GROUP BY annee) d ON d.annee = p.annee
JOIN (SELECT annee,
        100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_cas END)
              / SUM(nb_ok * nb_cas) AS a4a_cas,
        100.0 * SUM(CASE WHEN sexe = 'Femme' THEN sup_ok * superficie_ha END)
              / SUM(sup_ok * superficie_ha) AS a4b_superficie,
        100.0 * SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_resolus END)
              / SUM(CASE WHEN sexe = 'Femme' THEN nb_ok * nb_cas END) AS a4c_resolution
      FROM v_revendication GROUP BY annee) r ON r.annee = p.annee
JOIN (SELECT annee, SUM(nb_membres * g11_presence) / SUM(nb_membres) AS g11_presence
      FROM v_g1_instance GROUP BY annee) g ON g.annee = p.annee;
