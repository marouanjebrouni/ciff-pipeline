"""Étape 2 — CONTRÔLE QUALITÉ : 13 règles (R02 à R14) appliquées à chaque fichier bronze.

Chaque règle écrit ce qu'elle trouve dans un journal, avec une gravité :
  BLOQUANT  la ligne ne peut pas être utilisée : elle ira en quarantaine
  CORRIGE   la correction est sûre : on corrige et on garde la trace
  ALERTE    la ligne est gardée, mais signalée (et parfois exclue d'un calcul)
  INFO      simple signal à regarder
"""
import difflib

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from config import (AUTRES_NOMS, BRONZE, CODES_SEXE, CONTRATS, REGION_DE, RESULTATS,
                    VALEURS_AUTORISEES, cle, sans_accents)


def noter(journal, t, lignes, regle, gravite, colonne, message, valeur=None):
    """Ajoute au journal toutes les lignes où `lignes` vaut True."""
    if lignes.any():
        choix = t[lignes]
        journal.append(pd.DataFrame({
            "lot": choix["lot"], "fichier": choix["fichier"], "ligne": choix["ligne"],
            "regle": regle, "gravite": gravite, "colonne": colonne,
            "valeur": (choix[colonne] if valeur is None else valeur[lignes]).astype(str),
            "message": message}))
    if gravite == "BLOQUANT":
        t.loc[lignes, "bloque"] = True


# ------------------------------------------------------------------ famille 1 : la forme
def r02_cles_manquantes(t, cles, journal):
    for colonne in cles:
        vide = t[colonne].isna() | (t[colonne].str.strip() == "")
        noter(journal, t, vide, "R02", "BLOQUANT", colonne, "Clé manquante")


def r03_annee(t, journal):
    brut = t["Année"].copy()
    annee = brut.str.extract(r"(\d{4})")[0]            # garde 4 chiffres : "2021.0" -> 2021
    noter(journal, t, annee.notna() & (annee != brut), "R03", "CORRIGE", "Année",
          "Format d'année corrigé")
    t["Année"] = pd.to_numeric(annee).astype("Int64")
    hors_periode = brut.notna() & ~t["Année"].between(2019, 2025).fillna(False).astype(bool)
    noter(journal, t, hors_periode, "R03", "BLOQUANT", "Année", "Année illisible ou hors période")


def trouver_nom_officiel(valeur, colonne):
    """Cherche le nom officiel : 1) même clé, 2) autre nom connu, 3) nom très proche."""
    officiels = {cle(v): v for v in VALEURS_AUTORISEES[colonne]}
    for ancien, officiel in AUTRES_NOMS.items():
        if officiel in VALEURS_AUTORISEES[colonne]:
            officiels[cle(ancien)] = officiel
    proches = difflib.get_close_matches(cle(valeur), officiels, n=1, cutoff=0.88)
    return officiels[proches[0]] if proches else None


def r04_libelles(t, cles, journal):
    sexe = t["Sexe"].map(lambda v: CODES_SEXE.get(sans_accents(v)), na_action="ignore")
    corriger_colonne(t, "Sexe", sexe, journal)
    for colonne in cles:
        if colonne in VALEURS_AUTORISEES:
            # on cherche une seule fois chaque valeur différente : beaucoup plus rapide
            table = {v: trouver_nom_officiel(v, colonne) for v in t[colonne].dropna().unique()}
            corriger_colonne(t, colonne, t[colonne].map(table), journal)


def corriger_colonne(t, colonne, officiel, journal):
    ancien = t[colonne].copy()
    noter(journal, t, ancien.notna() & officiel.isna(), "R04", "BLOQUANT", colonne,
          "Valeur absente de la liste officielle")
    noter(journal, t, officiel.notna() & (officiel != ancien), "R04", "CORRIGE", colonne,
          "Écriture non officielle corrigée")
    t[colonne] = officiel.where(officiel.notna(), ancien)


# ------------------------------------------------------------------ famille 2 : la logique
def r05_province_dans_region(t, journal):
    if "Province" in t:
        vraie_region = t["Province"].map(REGION_DE)
        faux = vraie_region.notna() & t["Région"].notna() & (vraie_region != t["Région"])
        noter(journal, t, faux, "R05", "BLOQUANT", "Province", "Province hors de sa région")


def r06_r07_nombres(t, mesures, journal):
    for colonne in mesures:
        t[colonne] = pd.to_numeric(t[colonne].str.replace(",", ".", regex=False))
        noter(journal, t, t[colonne].isna(), "R06", "ALERTE", colonne,
              "Mesure manquante : gardée vide, jamais inventée")
        noter(journal, t, t[colonne] < 0, "R07", "BLOQUANT", colonne, "Valeur négative")


def r08_coherence(t, type_fichier, mesures, journal):
    if type_fichier in ("A1_propriete", "A1_age", "A2_exploitation"):
        nombre, superficie = mesures[0], mesures[1]
        noter(journal, t, (t[nombre] == 0) & (t[superficie] > 0), "R08", "BLOQUANT", nombre,
              "0 unité mais une superficie")
    for partie, total in (("Nbre_Expl_Directe", "Nbre_Propriétés"),
                          ("Nbre_Hypothèque", "Nbre_Propriétés"),
                          ("Nbre_Cas_Résolus", "Nbre_Cas")):
        if partie in t:
            noter(journal, t, t[partie] > t[total], "R08", "BLOQUANT", partie,
                  "La partie dépasse le total")


# ------------------------------------------------------------------ famille 3 : les unités
def ecart_au_groupe(logarithme, t):
    """Écart à la médiane des lignes comparables (même vocation, même milieu, même sexe)."""
    groupe = [t["Vocation"], t["Localisation"], t["Sexe"]]
    return logarithme - logarithme.groupby(groupe).transform("median")


def r09_unites(t, journal):
    utiles = ~t["bloque"] & (t["Nbre_Propriétés"] > 0) & (t["Superficie"] > 0)
    par_propriete = np.log((t["Superficie"] / t["Nbre_Propriétés"]).where(utiles))
    en_m2 = ecart_au_groupe(par_propriete, t) > np.log(1000)
    noter(journal, t, en_m2, "R09", "CORRIGE", "Superficie", "Saisie en m² : divisée par 10 000")
    t.loc[en_m2, "Superficie"] = (t.loc[en_m2, "Superficie"] / 10_000).round(2)

    utiles = utiles & (t["Valeur_Propriétés"] > 0)
    prix_ha = np.log((t["Valeur_Propriétés"] / t["Superficie"]).where(utiles))
    en_milliers = ecart_au_groupe(prix_ha, t) < -np.log(200)
    noter(journal, t, en_milliers, "R09", "CORRIGE", "Valeur_Propriétés",
          "Saisie en milliers de MAD : multipliée par 1 000")
    t.loc[en_milliers, "Valeur_Propriétés"] *= 1000


def z_robuste(logarithme, t):
    """Combien de fois l'écart habituel ? Au-delà de 4, la valeur est très anormale."""
    ecart = ecart_au_groupe(logarithme, t)
    groupe = [t["Vocation"], t["Localisation"], t["Sexe"]]
    ecart_habituel = 1.4826 * ecart.abs().groupby(groupe).transform("median")
    return ecart / ecart_habituel


def r10_aberrantes(t, journal):
    utiles = ~t["bloque"] & (t["Nbre_Propriétés"] > 0) & (t["Superficie"] > 0)
    par_propriete = np.log((t["Superficie"] / t["Nbre_Propriétés"]).where(utiles))
    t["z_superficie"] = z_robuste(par_propriete, t)
    t["aberrant"] = t["z_superficie"].abs() > 4
    noter(journal, t, t["aberrant"], "R10", "ALERTE", "Superficie",
          "Superficie aberrante : exclue des calculs de superficie et de valeur")


# ------------------------------------------------------------------ famille 4 : les doublons
def r11_r12_doublons(t, cles, mesures, journal):
    exact = t.duplicated(subset=cles + mesures, keep="first") & ~t["bloque"]
    noter(journal, t, exact, "R11", "CORRIGE", cles[0], "Ligne en double : supprimée")
    reste = t[~t["bloque"] & ~exact]
    meme_cle = reste.duplicated(subset=cles, keep=False)
    noter(journal, t, t.index.isin(meme_cle[meme_cle].index), "R12", "ALERTE", mesures[0],
          "Même clé, chiffres différents : dernière ligne gardée")
    ancienne = reste.duplicated(subset=cles, keep="last")
    t["doublon"] = exact | t.index.isin(ancienne[ancienne].index)


def r13_paires(t, cles, journal):
    """Une part de femmes se calcule avec DEUX lignes : Femme et Homme."""
    gardees = t[~t["bloque"] & ~t["doublon"]]
    sans_sexe = [c for c in cles if c != "Sexe"]
    nb_sexes = gardees.groupby(sans_sexe)["Sexe"].transform("nunique")
    t["paire_ok"] = t.index.isin(nb_sexes[nb_sexes == 2].index)
    seules = t.index.isin(nb_sexes[nb_sexes < 2].index)
    noter(journal, t, seules, "R13", "ALERTE", "Sexe",
          "Ligne Femme ou Homme manquante : combinaison exclue des parts")


# ------------------------------------------------------------------ famille 5 : le signal
def r14_isolation_forest(t, journal):
    """Un modèle de machine learning signale les combinaisons bizarres. Il ne décide rien."""
    utiles = t[~t["bloque"] & (t["Superficie"] > 0) & (t["Valeur_Propriétés"] > 0)]
    x = pd.DataFrame({
        "nombre": np.log1p(utiles["Nbre_Propriétés"]),
        "superficie": utiles["z_superficie"],
        "prix": z_robuste(np.log(utiles["Valeur_Propriétés"] / utiles["Superficie"]), utiles),
    }).dropna()
    modele = IsolationForest(n_estimators=200, contamination=0.003, random_state=0)
    bizarre = pd.Series(modele.fit_predict(x) == -1, index=x.index)
    noter(journal, t, t.index.isin(bizarre[bizarre].index), "R14", "INFO", "Superficie",
          "Combinaison atypique selon Isolation Forest")


def controler(t, type_fichier, journal):
    """Applique toutes les règles à un tableau, dans l'ordre."""
    cles, mesures = CONTRATS[type_fichier]
    t = t.copy()
    t["bloque"] = False                 # au départ, aucune ligne n'est en cause
    t["aberrant"] = False
    t["doublon"] = False
    r02_cles_manquantes(t, cles, journal)
    r03_annee(t, journal)
    r04_libelles(t, cles, journal)
    r05_province_dans_region(t, journal)
    r06_r07_nombres(t, mesures, journal)
    r08_coherence(t, type_fichier, mesures, journal)
    if type_fichier == "A1_propriete":
        r09_unites(t, journal)
        r10_aberrantes(t, journal)
        r14_isolation_forest(t, journal)
    r11_r12_doublons(t, cles, mesures, journal)
    r13_paires(t, cles, journal)
    return t


def main():
    journal = []
    for type_fichier in CONTRATS:
        bronze = pd.read_parquet(BRONZE / f"{type_fichier}.parquet")
        controle = controler(bronze, type_fichier, journal)
        controle.to_parquet(BRONZE / f"{type_fichier}_controle.parquet", index=False)
        print(f"  contrôle {type_fichier:<18} {len(controle):>6} lignes, "
              f"{controle['bloque'].sum():>4} bloquées, {controle['doublon'].sum():>4} doublons")
    entetes = pd.read_csv(RESULTATS / "anomalies_entetes.csv")
    anomalies = pd.concat([entetes] + journal, ignore_index=True)
    anomalies.to_csv(RESULTATS / "journal_anomalies.csv", index=False)
    print(f"  {len(anomalies)} lignes dans le journal des anomalies")


if __name__ == "__main__":
    main()
