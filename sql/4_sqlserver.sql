-- =====================================================================
-- BONUS : la même étoile, écrite pour SQL Server, la base du CIFF.
-- À lire pour l'entretien. Ce fichier n'est pas lancé par le pipeline.
-- Ce qui change par rapport à 1_tables.sql :
--   IDENTITY     la base numérote les lignes toute seule
--   NVARCHAR     texte avec accents et arabe
--   DECIMAL      montants exacts, sans erreur d'arrondi
--   COLUMNSTORE  range la table par colonne : calculs très rapides
--   MERGE        met à jour si la ligne existe, sinon l'ajoute
-- =====================================================================

CREATE TABLE dim_province (
    province_id INT IDENTITY PRIMARY KEY,
    province    NVARCHAR(80) NOT NULL UNIQUE,
    region_id   INT NOT NULL REFERENCES dim_region(region_id)
);

CREATE TABLE fact_propriete (
    fact_id       BIGINT IDENTITY PRIMARY KEY NONCLUSTERED,
    annee_id      INT NOT NULL REFERENCES dim_annee(annee_id),
    province_id   INT NOT NULL REFERENCES dim_province(province_id),
    sexe_id       INT NOT NULL REFERENCES dim_sexe(sexe_id),
    vocation_id   INT NOT NULL REFERENCES dim_vocation(vocation_id),
    statut_id     INT NOT NULL REFERENCES dim_statut(statut_id),
    milieu_id     INT NOT NULL REFERENCES dim_milieu(milieu_id),
    regime_id     INT NOT NULL REFERENCES dim_regime(regime_id),
    lot_id        VARCHAR(10) NOT NULL REFERENCES dim_lot(lot_id),
    nb_proprietes INT           CHECK (nb_proprietes >= 0),
    superficie_ha DECIMAL(14,2) CHECK (superficie_ha >= 0),
    valeur_mad    DECIMAL(18,0) CHECK (valeur_mad >= 0),
    CONSTRAINT une_seule_fois UNIQUE (annee_id, province_id, sexe_id, vocation_id,
                                      statut_id, milieu_id, regime_id)
);
CREATE CLUSTERED COLUMNSTORE INDEX par_colonne ON fact_propriete;

-- la table de dépôt : le fichier préparé y arrive d'abord, avec ses textes
CREATE TABLE depot_propriete (
    lot_id VARCHAR(10), annee INT, province NVARCHAR(80), sexe NVARCHAR(10),
    vocation NVARCHAR(60), statut NVARCHAR(80), milieu NVARCHAR(10), regime NVARCHAR(40),
    nb_proprietes INT, superficie_ha DECIMAL(14,2), valeur_mad DECIMAL(18,0)
);
GO

-- Injecter un lot. Si la partie prenante renvoie un fichier corrigé, on relance
-- la même commande : les chiffres sont remplacés, sans créer de doublon.
CREATE OR ALTER PROCEDURE injecter_propriete @lot VARCHAR(10)
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRANSACTION;
    MERGE fact_propriete AS cible
    USING (
        SELECT a.annee_id, p.province_id, s.sexe_id, v.vocation_id, st.statut_id, m.milieu_id,
               g.regime_id, d.lot_id, d.nb_proprietes, d.superficie_ha, d.valeur_mad
        FROM depot_propriete d
        JOIN dim_annee    a  ON a.annee    = d.annee
        JOIN dim_province p  ON p.province = d.province
        JOIN dim_sexe     s  ON s.sexe     = d.sexe
        JOIN dim_vocation v  ON v.vocation = d.vocation
        JOIN dim_statut   st ON st.statut  = d.statut
        JOIN dim_milieu   m  ON m.milieu   = d.milieu
        JOIN dim_regime   g  ON g.regime   = d.regime
        WHERE d.lot_id = @lot
    ) AS recu
    ON  cible.annee_id = recu.annee_id       AND cible.province_id = recu.province_id
    AND cible.sexe_id = recu.sexe_id         AND cible.vocation_id = recu.vocation_id
    AND cible.statut_id = recu.statut_id     AND cible.milieu_id = recu.milieu_id
    AND cible.regime_id = recu.regime_id
    WHEN MATCHED THEN UPDATE SET
        lot_id = recu.lot_id, nb_proprietes = recu.nb_proprietes,
        superficie_ha = recu.superficie_ha, valeur_mad = recu.valeur_mad
    WHEN NOT MATCHED BY TARGET THEN INSERT
        (annee_id, province_id, sexe_id, vocation_id, statut_id, milieu_id, regime_id, lot_id,
         nb_proprietes, superficie_ha, valeur_mad)
        VALUES (recu.annee_id, recu.province_id, recu.sexe_id, recu.vocation_id, recu.statut_id,
                recu.milieu_id, recu.regime_id, recu.lot_id, recu.nb_proprietes,
                recu.superficie_ha, recu.valeur_mad);
    COMMIT TRANSACTION;
END;
GO

-- La sécurité : l'analyste lit, seul le compte d'injection écrit
CREATE ROLE analyste;
GRANT SELECT ON SCHEMA::dbo TO analyste;
CREATE ROLE injection;
GRANT EXECUTE ON injecter_propriete TO injection;
