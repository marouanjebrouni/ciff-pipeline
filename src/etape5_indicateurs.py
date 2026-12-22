"""Étape 5 — INDICATEURS : lire les vues SQL, exporter vers Excel et préparer Power BI."""
import pandas as pd
from sqlalchemy import create_engine

from config import POWERBI, RESULTATS, URL_BASE

FEUILLES = {
    "Synthese": "SELECT * FROM v_synthese ORDER BY annee",
    "A1_national": "SELECT * FROM v_a1_national ORDER BY annee",
    "A1_region": "SELECT * FROM v_a1_region ORDER BY annee, region",
    "A1_province": "SELECT * FROM v_a1_province ORDER BY annee, region, province",
    "A1_critere": "SELECT * FROM v_a1_critere ORDER BY critere, modalite, annee",
    "A1_age": "SELECT * FROM v_a1_age ORDER BY annee, tranche_id",
    "A2_region": "SELECT * FROM v_a2_region ORDER BY annee, region",
    "A3_region": "SELECT * FROM v_a3_region ORDER BY annee, region, sexe",
    "A4_region": "SELECT * FROM v_a4_region ORDER BY annee, region",
    "G1_instance": "SELECT * FROM v_g1_instance ORDER BY annee, instance",
}

TABLES_POWERBI = ["dim_annee", "dim_region", "dim_province", "dim_sexe", "dim_vocation",
                  "dim_statut", "dim_milieu", "dim_regime", "dim_tranche", "dim_mode",
                  "dim_nature", "dim_recours", "dim_instance", "dim_lot", "fact_propriete",
                  "fact_age", "fact_exploitation", "fact_revendication", "fact_gouvernance"]


def ecrire_classeur(chemin, tableaux):
    """Un classeur Excel : une feuille par tableau, avec un vrai Tableau Excel nommé dedans."""
    with pd.ExcelWriter(chemin, engine="xlsxwriter") as classeur:
        for nom, tableau in tableaux.items():
            feuille = f"feuille {nom}"
            tableau.to_excel(classeur, sheet_name=feuille, index=False)
            lignes, colonnes = tableau.shape
            classeur.sheets[feuille].add_table(0, 0, lignes, colonnes - 1, {
                "name": nom, "columns": [{"header": c} for c in tableau.columns]})
            classeur.sheets[feuille].autofit()


def main():
    moteur = create_engine(URL_BASE)
    indicateurs = {nom: pd.read_sql(requete, moteur).round(3)
                   for nom, requete in FEUILLES.items()}
    ecrire_classeur(RESULTATS / "indicateurs.xlsx", indicateurs)
    print(indicateurs["Synthese"].set_index("annee").T.to_string())

    # fact_id est retiré : sinon Power BI relierait par erreur les tables de faits entre elles
    modele = {}
    for nom in TABLES_POWERBI:
        table = pd.read_sql(f"SELECT * FROM {nom}", moteur)
        modele[nom] = table.drop(columns="fact_id", errors="ignore")
    ecrire_classeur(POWERBI / "modele_ciff.xlsx", modele)
    print(f"  resultats/indicateurs.xlsx ({len(indicateurs)} feuilles) "
          f"et powerbi/modele_ciff.xlsx ({len(modele)} tables)")


if __name__ == "__main__":
    main()
