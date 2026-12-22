-- =====================================================================
-- Tables du projet CIFF : un modèle en étoile.
-- dim_...  = tables de description (qui ? où ? quand ? quel type ?)
-- fact_... = tables de chiffres : des numéros (clés) et des mesures
-- Le même script marche dans SQLite et dans PostgreSQL.
-- =====================================================================

-- ------------------------------------------------ 1. les dimensions
CREATE TABLE dim_annee (
    annee_id INTEGER PRIMARY KEY,
    annee    INTEGER NOT NULL UNIQUE
);
CREATE TABLE dim_region (
    region_id INTEGER PRIMARY KEY,
    code      TEXT NOT NULL UNIQUE,
    region    TEXT NOT NULL UNIQUE,
    abr       TEXT NOT NULL
);
CREATE TABLE dim_province (
    province_id INTEGER PRIMARY KEY,
    province    TEXT NOT NULL UNIQUE,
    region_id   INTEGER NOT NULL REFERENCES dim_region(region_id)
);
CREATE TABLE dim_sexe      (sexe_id      INTEGER PRIMARY KEY, sexe      TEXT NOT NULL UNIQUE);
CREATE TABLE dim_vocation  (vocation_id  INTEGER PRIMARY KEY, vocation  TEXT NOT NULL UNIQUE);
CREATE TABLE dim_statut    (statut_id    INTEGER PRIMARY KEY, statut    TEXT NOT NULL UNIQUE);
CREATE TABLE dim_milieu    (milieu_id    INTEGER PRIMARY KEY, milieu    TEXT NOT NULL UNIQUE);
CREATE TABLE dim_regime    (regime_id    INTEGER PRIMARY KEY, regime    TEXT NOT NULL UNIQUE);
CREATE TABLE dim_tranche   (tranche_id   INTEGER PRIMARY KEY, tranche   TEXT NOT NULL UNIQUE);
CREATE TABLE dim_mode      (mode_id      INTEGER PRIMARY KEY, mode      TEXT NOT NULL UNIQUE);
CREATE TABLE dim_nature    (nature_id    INTEGER PRIMARY KEY, nature    TEXT NOT NULL UNIQUE);
CREATE TABLE dim_recours   (recours_id   INTEGER PRIMARY KEY, recours   TEXT NOT NULL UNIQUE);
CREATE TABLE dim_instance  (instance_id  INTEGER PRIMARY KEY, instance  TEXT NOT NULL UNIQUE);
CREATE TABLE dim_lot (
    lot_id             TEXT PRIMARY KEY,
    fichier            TEXT NOT NULL,
    source             TEXT NOT NULL,
    type_fichier       TEXT NOT NULL,
    date_reception     TEXT,
    echeance           TEXT,
    lignes_recues      INTEGER,
    lignes_en_anomalie INTEGER,
    retard_jours       INTEGER,
    score_qualite      DOUBLE PRECISION
);

-- ------------------------------------------------ 2. les faits
-- A1 (accès par propriété) et A3 (exercice des droits)
CREATE TABLE fact_propriete (
    fact_id         INTEGER PRIMARY KEY,
    annee_id        INTEGER NOT NULL REFERENCES dim_annee(annee_id),
    province_id     INTEGER NOT NULL REFERENCES dim_province(province_id),
    sexe_id         INTEGER NOT NULL REFERENCES dim_sexe(sexe_id),
    vocation_id     INTEGER NOT NULL REFERENCES dim_vocation(vocation_id),
    statut_id       INTEGER NOT NULL REFERENCES dim_statut(statut_id),
    milieu_id       INTEGER NOT NULL REFERENCES dim_milieu(milieu_id),
    regime_id       INTEGER NOT NULL REFERENCES dim_regime(regime_id),
    lot_id          TEXT    NOT NULL REFERENCES dim_lot(lot_id),
    nb_proprietes   INTEGER,
    superficie_ha   DOUBLE PRECISION,
    valeur_mad      DOUBLE PRECISION,
    nb_expl_directe INTEGER,
    nb_hypotheque   INTEGER,
    nb_ok           INTEGER NOT NULL,
    sup_ok          INTEGER NOT NULL,
    val_ok          INTEGER NOT NULL,
    UNIQUE (annee_id, province_id, sexe_id, vocation_id, statut_id, milieu_id, regime_id)
);
-- A1 par tranche d'âge
CREATE TABLE fact_age (
    fact_id       INTEGER PRIMARY KEY,
    annee_id      INTEGER NOT NULL REFERENCES dim_annee(annee_id),
    province_id   INTEGER NOT NULL REFERENCES dim_province(province_id),
    sexe_id       INTEGER NOT NULL REFERENCES dim_sexe(sexe_id),
    tranche_id    INTEGER NOT NULL REFERENCES dim_tranche(tranche_id),
    lot_id        TEXT    NOT NULL REFERENCES dim_lot(lot_id),
    nb_proprietes INTEGER,
    superficie_ha DOUBLE PRECISION,
    valeur_mad    DOUBLE PRECISION,
    nb_ok         INTEGER NOT NULL,
    sup_ok        INTEGER NOT NULL,
    val_ok        INTEGER NOT NULL,
    UNIQUE (annee_id, province_id, sexe_id, tranche_id)
);
-- A2 (accès par exploitation)
CREATE TABLE fact_exploitation (
    fact_id          INTEGER PRIMARY KEY,
    annee_id         INTEGER NOT NULL REFERENCES dim_annee(annee_id),
    province_id      INTEGER NOT NULL REFERENCES dim_province(province_id),
    sexe_id          INTEGER NOT NULL REFERENCES dim_sexe(sexe_id),
    vocation_id      INTEGER NOT NULL REFERENCES dim_vocation(vocation_id),
    mode_id          INTEGER NOT NULL REFERENCES dim_mode(mode_id),
    lot_id           TEXT    NOT NULL REFERENCES dim_lot(lot_id),
    nb_exploitations INTEGER,
    superficie_ha    DOUBLE PRECISION,
    nb_ok            INTEGER NOT NULL,
    sup_ok           INTEGER NOT NULL,
    UNIQUE (annee_id, province_id, sexe_id, vocation_id, mode_id)
);
-- A4 (revendication des droits) : par région, pas par province
CREATE TABLE fact_revendication (
    fact_id       INTEGER PRIMARY KEY,
    annee_id      INTEGER NOT NULL REFERENCES dim_annee(annee_id),
    region_id     INTEGER NOT NULL REFERENCES dim_region(region_id),
    sexe_id       INTEGER NOT NULL REFERENCES dim_sexe(sexe_id),
    nature_id     INTEGER NOT NULL REFERENCES dim_nature(nature_id),
    recours_id    INTEGER NOT NULL REFERENCES dim_recours(recours_id),
    lot_id        TEXT    NOT NULL REFERENCES dim_lot(lot_id),
    nb_cas        INTEGER,
    superficie_ha DOUBLE PRECISION,
    nb_resolus    INTEGER,
    nb_ok         INTEGER NOT NULL,
    sup_ok        INTEGER NOT NULL,
    UNIQUE (annee_id, region_id, sexe_id, nature_id, recours_id)
);
-- G1.1 (présence dans les instances) : par région
CREATE TABLE fact_gouvernance (
    fact_id     INTEGER PRIMARY KEY,
    annee_id    INTEGER NOT NULL REFERENCES dim_annee(annee_id),
    region_id   INTEGER NOT NULL REFERENCES dim_region(region_id),
    instance_id INTEGER NOT NULL REFERENCES dim_instance(instance_id),
    sexe_id     INTEGER NOT NULL REFERENCES dim_sexe(sexe_id),
    lot_id      TEXT    NOT NULL REFERENCES dim_lot(lot_id),
    nb_membres  INTEGER,
    nb_ok       INTEGER NOT NULL,
    UNIQUE (annee_id, region_id, instance_id, sexe_id)
);
