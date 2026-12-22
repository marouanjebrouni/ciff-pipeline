"""Étape 6 — ANALYSES : vérifier le travail, puis faire parler les chiffres."""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sqlalchemy import create_engine

from config import BRONZE, RESULTATS, URL_BASE, VERITE

# type d'erreur injectée par le simulateur -> règle qui doit la trouver
REGLE_ATTENDUE = {
    "E01_doublon_exact": "R11", "E02_doublon_conflictuel": "R12",
    "E03_libelle_non_standard": "R04", "E04_province_hors_region": "R05",
    "E05_unite_m2": "R09", "E06_valeur_negative": "R07", "E07_mesure_manquante": "R06",
    "E08_dimension_manquante": "R02", "E09_codage_sexe": "R04", "E10_valeur_aberrante": "R10",
    "E11_paire_incomplete": "R13", "E13_format_annee": "R03", "E14_incoherence_logique": "R08",
    "E15_valeur_en_milliers": "R09",
}


def rappel_du_controle():
    """Sur 100 erreurs cachées dans les fichiers, combien nos règles en trouvent-elles ?"""
    cachees = pd.read_csv(VERITE / "erreurs_injectees.csv").dropna(subset=["ligne"])
    cachees["regle"] = cachees["type_erreur"].map(REGLE_ATTENDUE)
    journal = pd.read_csv(RESULTATS / "journal_anomalies.csv", low_memory=False)
    trouvees = journal[["fichier", "ligne", "regle"]].drop_duplicates()
    ensemble = cachees.merge(trouvees, how="left", indicator=True)
    ensemble["trouvee"] = ensemble["_merge"] == "both"
    bilan = ensemble.groupby("type_erreur")["trouvee"].agg(cachees="size", trouvees="sum")
    bilan["rappel_pct"] = (100 * bilan["trouvees"] / bilan["cachees"]).round(1)
    return bilan.reset_index()


def part_femmes(t, colonne):
    return 100 * t.loc[t["Sexe"] == "Femme", colonne].sum() / t[colonne].sum()


def impact_du_controle(base):
    """Compare la vérité, le calcul naïf sur les fichiers bruts, et notre pipeline."""
    vrai = pd.read_csv(VERITE / "verite_A1_propriete.csv.gz")
    brut = pd.read_parquet(BRONZE / "A1_propriete.parquet")
    brut["Année"] = pd.to_numeric(brut["Année"], errors="coerce")
    brut["Superficie"] = pd.to_numeric(brut["Superficie"].str.replace(",", "."))
    brut = brut[brut["Sexe"].isin(["Femme", "Homme"])]
    nous = pd.read_sql("SELECT annee, a1b_superficie FROM v_a1_national ORDER BY annee",
                       base, index_col="annee")["a1b_superficie"]
    return pd.DataFrame([{
        "annee": annee,
        "verite": part_femmes(vrai[vrai["Année"] == annee], "Superficie"),
        "sans_controle": part_femmes(brut[brut["Année"] == annee], "Superficie"),
        "avec_controle": nous[annee]} for annee in nous.index]).round(2)


def tendance_2030(base):
    """Droite de tendance de A1.a par région, prolongée jusqu'en 2030."""
    regions = pd.read_sql("SELECT annee, region, a1a_nombre FROM v_a1_region ORDER BY annee",
                          base)
    pays = pd.read_sql("SELECT annee, 'Maroc' AS region, a1a_nombre FROM v_a1_national "
                       "ORDER BY annee", base)
    lignes = []
    for region, g in pd.concat([regions, pays]).groupby("region"):
        droite = stats.linregress(g["annee"], g["a1a_nombre"])
        lignes.append({"region": region, "points_par_an": droite.slope, "p_value": droite.pvalue,
                       "r2": droite.rvalue ** 2,
                       "projection_2030": droite.intercept + droite.slope * 2030})
    return pd.DataFrame(lignes).round(3).sort_values("points_par_an", ascending=False)


def pourquoi_ca_monte(base):
    """Sépare la hausse nationale en deux causes : vraie progression, ou poids des régions."""
    t = pd.read_sql("SELECT annee, region, a1a_nombre, nb_total FROM v_a1_region "
                    "WHERE annee IN (2019, 2025) ORDER BY region", base)
    part = t.pivot(index="region", columns="annee", values="a1a_nombre")
    poids = t.pivot(index="region", columns="annee", values="nb_total")
    poids = poids / poids.sum()
    progression = (poids[2019] + poids[2025]) / 2 * (part[2025] - part[2019])
    structure = (part[2019] + part[2025]) / 2 * (poids[2025] - poids[2019])
    causes = pd.DataFrame({"progression": progression, "structure": structure})
    return causes.round(3).reset_index()


def groupes_de_provinces(base):
    """K-means : rassemble les provinces qui se ressemblent (3 indicateurs, année 2025)."""
    t = pd.read_sql("SELECT * FROM v_a1_province WHERE annee = 2025 ORDER BY province", base)
    x = StandardScaler().fit_transform(t[["a1a_nombre", "a1b_superficie", "a1c_valeur"]])
    essais = {k: KMeans(k, n_init=20, random_state=0).fit_predict(x) for k in range(2, 7)}
    notes = {k: silhouette_score(x, groupes) for k, groupes in essais.items()}
    meilleur = max(notes, key=notes.get)
    print(f"  k-means : {meilleur} groupes (silhouette {notes[meilleur]:.2f})")
    t["groupe"] = essais[meilleur]
    ordre = t.groupby("groupe")["a1a_nombre"].mean().rank().astype(int)
    t["groupe"] = t["groupe"].map(ordre)          # groupe 1 = plus faible part de femmes
    return t.round(2)


def test_superficie(base):
    """Les femmes ont-elles des parcelles agricoles plus petites ? Test de Wilcoxon apparié."""
    t = pd.read_sql("""
        SELECT province, sexe, SUM(superficie_ha) / SUM(nb_proprietes) AS moyenne
        FROM v_propriete
        WHERE annee = 2025 AND sup_ok = 1 AND nb_ok = 1
          AND vocation IN ('Agricole en Bour', 'Agricole en irrigué')
        GROUP BY province, sexe""", base)
    t = t.pivot(index="province", columns="sexe", values="moyenne").dropna()
    test = stats.wilcoxon(t["Femme"], t["Homme"], alternative="less")
    return pd.DataFrame([{"provinces": len(t), "moyenne_femme_ha": t["Femme"].mean(),
                          "moyenne_homme_ha": t["Homme"].mean(),
                          "rapport_median": (t["Femme"] / t["Homme"]).median(),
                          "p_value": test.pvalue}])


def main():
    base = create_engine(URL_BASE)
    analyses = {
        "rappel_controle": rappel_du_controle(),
        "impact_controle": impact_du_controle(base),
        "tendance_2030": tendance_2030(base),
        "pourquoi_ca_monte": pourquoi_ca_monte(base),
        "groupes_provinces": groupes_de_provinces(base),
        "test_superficie": test_superficie(base),
    }
    with pd.ExcelWriter(RESULTATS / "analyses.xlsx") as classeur:
        for nom, tableau in analyses.items():
            tableau.to_excel(classeur, sheet_name=nom, index=False)
    print(analyses["impact_controle"].to_string(index=False))
    causes = analyses["pourquoi_ca_monte"][["progression", "structure"]].sum()
    print(f"  hausse 2019-2025 : progression {causes['progression']:+.2f} pt, "
          f"structure {causes['structure']:+.2f} pt")


if __name__ == "__main__":
    main()
