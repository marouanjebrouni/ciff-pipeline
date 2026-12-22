"""Étape 6 — ANALYSES : vérifier le travail, puis faire parler les chiffres."""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sqlalchemy import create_engine

from config import BRONZE, POWERBI, RESULTATS, URL_BASE, VERITE
from etape5_indicateurs import ecrire_classeur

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


def precision_du_controle():
    """Quand une règle sonne, a-t-elle raison ? Une alerte est justifiée si la ligne cache
    vraiment une erreur, ou si son fichier a été abîmé en entier."""
    cachees = pd.read_csv(VERITE / "erreurs_injectees.csv")
    tout_le_fichier = cachees["ligne"].isna() & cachees["type_erreur"].isin(
        ["E03_libelle_non_standard", "E09_codage_sexe"])
    fichiers_abimes = set(cachees.loc[tout_le_fichier, "fichier"])
    fausses = cachees.dropna(subset=["ligne"])
    fausses = set(zip(fausses["fichier"], fausses["ligne"].astype(int)))
    paires = pd.read_csv(VERITE / "paires_livrees.csv.gz")
    partenaire = dict(zip(zip(paires["fichier"], paires["ligne"]), paires["ligne_partenaire"]))

    def justifiee(fichier, ligne, regle):
        if (fichier, ligne) in fausses or fichier in fichiers_abimes:
            return True
        if regle != "R13":
            return False
        autre = partenaire.get((fichier, ligne))      # R13 : le partenaire Femme/Homme
        return pd.isna(autre) or (fichier, int(autre)) in fausses

    journal = pd.read_csv(RESULTATS / "journal_anomalies.csv", low_memory=False)
    alertes = journal.dropna(subset=["ligne"])[["fichier", "ligne", "regle"]].drop_duplicates()
    alertes["justifiee"] = [justifiee(f, int(n), r) for f, n, r in alertes.itertuples(index=False)]
    bilan = alertes.groupby("regle")["justifiee"].agg(alertes="size", justifiees="sum")
    bilan["precision_pct"] = (100 * bilan["justifiees"] / bilan["alertes"]).round(1)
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
    """Droite de tendance de A1.a par région, prolongée jusqu'en 2030, avec sa marge d'erreur."""
    regions = pd.read_sql("SELECT annee, region, a1a_nombre FROM v_a1_region ORDER BY annee",
                          base)
    pays = pd.read_sql("SELECT annee, 'Maroc' AS region, a1a_nombre FROM v_a1_national "
                       "ORDER BY annee", base)
    bilan, detail = [], []
    for region, g in pd.concat([regions, pays]).groupby("region"):
        x, y, n = g["annee"], g["a1a_nombre"], len(g)
        droite = stats.linregress(x, y)
        futur = pd.DataFrame({"region": region, "annee": np.arange(2019, 2031)})
        futur["observe"] = futur["annee"].map(dict(zip(x, y)))
        futur["prevision"] = droite.intercept + droite.slope * futur["annee"]
        # intervalle de prévision à 95 % : plus on s'éloigne des données, plus il est large
        erreur = np.sqrt(((y - droite.intercept - droite.slope * x) ** 2).sum() / (n - 2))
        distance = (futur["annee"] - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum()
        marge = stats.t.ppf(0.975, n - 2) * erreur * np.sqrt(1 + 1 / n + distance)
        futur["bas"], futur["haut"] = futur["prevision"] - marge, futur["prevision"] + marge
        detail.append(futur)
        en_2030 = futur.iloc[-1]
        bilan.append({"region": region, "points_par_an": droite.slope, "p_value": droite.pvalue,
                      "r2": droite.rvalue ** 2, "projection_2030": en_2030["prevision"],
                      "bas_2030": en_2030["bas"], "haut_2030": en_2030["haut"]})
    bilan = pd.DataFrame(bilan).round(3).sort_values("points_par_an", ascending=False)
    return bilan, pd.concat(detail).round(2)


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


PROFIL = ["en_nombre", "en_superficie", "en_valeur", "rural", "agricole", "taille_f_h"]


def profil_des_provinces(base):
    """Six chiffres pour décrire chaque province en 2025."""
    t = pd.read_sql("SELECT * FROM v_propriete WHERE annee = 2025 AND nb_ok = 1 AND sup_ok = 1",
                    base)
    t["agricole"] = t["vocation"].str.startswith("Agricole")

    def part(lignes, colonne):
        femmes = lignes[lignes["sexe"] == "Femme"].groupby("province")[colonne].sum()
        return 100 * femmes / lignes.groupby("province")[colonne].sum()

    terres = t[t["agricole"]].groupby(["province", "sexe"])[["superficie_ha", "nb_proprietes"]].sum()
    taille = (terres["superficie_ha"] / terres["nb_proprietes"]).unstack()
    return pd.DataFrame({
        "en_nombre": part(t, "nb_proprietes"), "en_superficie": part(t, "superficie_ha"),
        "en_valeur": part(t, "valeur_mad"), "rural": part(t[t["milieu"] == "Rural"], "nb_proprietes"),
        "agricole": part(t[t["agricole"]], "nb_proprietes"),
        "taille_f_h": taille["Femme"] / taille["Homme"]}).dropna()


def groupes_de_provinces(base):
    """K-means : rassemble les provinces qui se ressemblent, puis ACP pour les dessiner."""
    t = profil_des_provinces(base)
    x = StandardScaler().fit_transform(t[PROFIL])      # tous les chiffres à la même échelle
    essais = {k: KMeans(k, n_init=20, random_state=0).fit_predict(x) for k in range(2, 7)}
    notes = {k: silhouette_score(x, groupes) for k, groupes in essais.items()}
    # à qualité presque égale (0,005 près), on préfère plus de groupes : c'est plus précis
    choix = max(k for k, note in notes.items() if note >= max(notes.values()) - 0.005)
    acp = PCA(2)
    t[["axe1", "axe2"]] = acp.fit_transform(x)
    t["groupe"] = essais[choix]
    ordre = t.groupby("groupe")["en_nombre"].mean().rank().astype(int)
    t["groupe"] = t["groupe"].map(ordre)               # groupe 1 = plus faible part de femmes
    if t["axe1"].corr(t["en_nombre"]) < 0:
        t["axe1"] *= -1                                # à droite = plus d'accès des femmes
    print(f"  k-means : {choix} groupes (silhouette {notes[choix]:.2f}), "
          f"ACP : {100 * acp.explained_variance_ratio_.sum():.0f} % de l'information")
    regions = pd.read_sql("SELECT DISTINCT province, region FROM v_a1_province", base)
    return regions.merge(t.reset_index(), on="province").sort_values("province").round(2)


def superficie_moyenne(base):
    """Taille moyenne d'une propriété agricole, par région et par sexe, en 2025."""
    t = pd.read_sql("""
        SELECT region, sexe, SUM(superficie_ha) / SUM(nb_proprietes) AS moyenne_ha
        FROM v_propriete
        WHERE annee = 2025 AND sup_ok = 1 AND nb_ok = 1
          AND vocation IN ('Agricole en Bour', 'Agricole en irrigué')
        GROUP BY region, sexe""", base)
    return t.pivot(index="region", columns="sexe", values="moyenne_ha").round(2).reset_index()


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
    tendance, projection = tendance_2030(base)
    analyses = {
        "rappel_controle": rappel_du_controle(),
        "precision_controle": precision_du_controle(),
        "impact_controle": impact_du_controle(base),
        "tendance_2030": tendance,
        "projection_2030": projection,
        "pourquoi_ca_monte": pourquoi_ca_monte(base),
        "groupes_provinces": groupes_de_provinces(base),
        "superficie_moyenne": superficie_moyenne(base),
        "test_superficie": test_superficie(base),
    }
    with pd.ExcelWriter(RESULTATS / "analyses.xlsx") as classeur:
        for nom, tableau in analyses.items():
            tableau.to_excel(classeur, sheet_name=nom, index=False)
    # trois tableaux servent aussi à la page « Analyses » de Power BI
    ecrire_classeur(POWERBI / "analyses_ciff.xlsx", {
        "ana_projection": analyses["projection_2030"],
        "ana_contribution": analyses["pourquoi_ca_monte"],
        "ana_province": analyses["groupes_provinces"]})
    print(analyses["impact_controle"].to_string(index=False))
    causes = analyses["pourquoi_ca_monte"][["progression", "structure"]].sum()
    print(f"  hausse 2019-2025 : progression {causes['progression']:+.2f} pt, "
          f"structure {causes['structure']:+.2f} pt")


if __name__ == "__main__":
    main()
