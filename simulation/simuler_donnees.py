"""SIMULATION — fabrique les fichiers des parties prenantes (à lire, pas à écrire toi-même).

Le programme fait deux choses :
  1. il invente des données « vraies », cohérentes avec les règles du CIFF ;
  2. il y cache 2 627 erreurs réalistes et note chacune dans data/0_verite/.
On connaît donc la vérité : on peut mesurer si le contrôle qualité trouve les erreurs.

    python simulation/simuler_donnees.py      (recrée data/1_raw et data/0_verite)
Toutes les valeurs sont fictives. La graine 2024 rend le hasard reproductible.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config  # noqa: E402
from config import (ANNEES, INSTANCES, MILIEUX, RAW, REGIMES, REGIONS, STATUTS, TRANCHES_AGE,  # noqa: E402
                    VERITE, VOCATIONS, sans_accents)

CONTRATS = {nom: cles + mesures for nom, (cles, mesures) in config.CONTRATS.items()}
PROVINCE_REGION = config.REGION_DE
DIMENSIONS = {c for cles, _ in config.CONTRATS.values() for c in cles if c != "Sexe"}
SUPERFICIE_MOYENNE_HA = {"Habitation": 0.03, "Commerciale": 0.06, "Industrielle": 1.2,
                         "Agricole en Bour": 3.5, "Agricole en irrigué": 2.2,
                         "Terres non cultivables": 6.0}
SEED = 2024


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def logit(p):
    return np.log(p / (1 - p))


# ------------------------------------------------------------------------------------------
# 1. Paramètres structurels (hypothèses du simulateur, PAS des statistiques réelles)
# ------------------------------------------------------------------------------------------
GRANDES_VILLES = {"Casablanca", "Rabat", "Fès", "Marrakech", "Tanger-Assilah", "Meknès", "Salé",
                  "Agadir Ida-Outanane", "Oujda-Angad", "Kénitra", "Tétouan", "Inezgane-Aït Melloul",
                  "Mohammedia", "Skhirate-Témara", "Laâyoune"}
SUD = {"10", "11", "12"}
REGIONS_IRRIGUEES = {"09": 1.7, "04": 1.6, "05": 1.6, "07": 1.4, "02": 1.3, "06": 1.3, "03": 1.1}
REGIONS_TCE = {"02": 2.0, "08": 2.2, "05": 1.6, "09": 1.4, "10": 2.0, "11": 1.8, "07": 1.3}
PRIX_REGION = {"06": 1.6, "04": 1.4, "01": 1.2, "07": 1.15, "09": 1.1, "03": 1.0, "02": 0.85,
               "05": 0.85, "08": 0.75, "10": 0.7, "11": 0.75, "12": 0.7}

POIDS_VOCATION = {  # répartition des propriétés par vocation selon le milieu
    "Urbain": [0.78, 0.12, 0.04, 0.02, 0.01, 0.03],
    "Rural": [0.25, 0.03, 0.01, 0.38, 0.18, 0.15],
}
POIDS_REGIME = {"Urbain": [0.75, 0.12, 0.13], "Rural": [0.40, 0.14, 0.46]}

# Effets sur la part des femmes (échelle logit) — hypothèses de simulation
EFFET_VOC = dict(zip(VOCATIONS, [0.35, 0.05, -0.45, -0.35, -0.30, -0.20]))
EFFET_STAT = dict(zip(STATUTS, [0.10, -0.75, -0.40, -0.20]))
EFFET_MIL = {"Urbain": 0.25, "Rural": -0.20}
EFFET_REG = dict(zip(REGIMES, [0.15, 0.0, -0.20]))
PRIX_HA = {  # MAD par hectare (urbain, rural)
    "Habitation": (12e6, 1.5e6), "Commerciale": (25e6, 3e6), "Industrielle": (2.5e6, 0.8e6),
    "Agricole en Bour": (80e3, 60e3), "Agricole en irrigué": (200e3, 150e3),
    "Terres non cultivables": (20e3, 8e3),
}


def simuler_verite(rng):
    """Construit les tables « vraies » (sans erreur) pour A1, âge, A2, A4 et G1."""
    provinces = [(code, nom_r, p) for code, (nom_r, provs) in REGIONS.items() for p in provs]
    eff_region = {c: rng.normal(0, 0.22) for c in REGIONS}
    eff_region["06"] += 0.25
    eff_region["04"] += 0.20
    taille, urb, eff_prov = {}, {}, {}
    for code, _, p in provinces:
        t = rng.lognormal(np.log(5200), 0.5)
        t *= 2.6 if p in GRANDES_VILLES else 1.0
        t *= 0.35 if code in SUD else 1.0
        taille[p] = t
        urb[p] = 0.80 if p in GRANDES_VILLES else rng.uniform(0.25, 0.45)
        eff_prov[p] = rng.normal(0, 0.15)

    # ---------- A1 : accès au foncier par voie de propriété (fichier principal) ----------
    lignes = []
    for (code, nom_r, p), mil, (iv, voc), (it, stat), (ig, reg) in itertools.product(
            provinces, MILIEUX, enumerate(VOCATIONS), enumerate(STATUTS), enumerate(REGIMES)):
        w_m = urb[p] if mil == "Urbain" else 1 - urb[p]
        w_v = POIDS_VOCATION[mil][iv]
        if voc == "Agricole en irrigué":
            w_v *= REGIONS_IRRIGUEES.get(code, 0.8) * (0.3 if code in SUD else 1)
        w_t = [0.78, (0.17 if mil == "Rural" else 0.03) * REGIONS_TCE.get(code, 1.0),
               0.03 if code in {"04", "03", "07", "06"} else 0.004, 0.05][it]
        w_g = POIDS_REGIME[mil][ig]
        attendu = taille[p] * w_m * w_v * w_t * w_g
        if attendu < 3:
            continue
        lignes.append((code, nom_r, p, mil, voc, stat, reg, attendu))
    base = pd.DataFrame(lignes, columns=["code", "Région", "Province", "Localisation", "Vocation",
                                         "Statut_Foncier_Origine", "Régime_Juridique", "attendu"])

    a1 = []
    for annee in ANNEES:
        b = base.copy()
        b["Année"] = annee
        lam = b["attendu"] * (1 + 0.025 * (annee - 2019))
        n_tot = rng.poisson(lam)
        x = (logit(0.17) + b["code"].map(eff_region) + b["Province"].map(eff_prov)
             + b["Vocation"].map(EFFET_VOC) + b["Statut_Foncier_Origine"].map(EFFET_STAT)
             + b["Localisation"].map(EFFET_MIL) + b["Régime_Juridique"].map(EFFET_REG)
             + 0.035 * (annee - 2019) + rng.normal(0, 0.10, len(b)))
        # la melkisation des TCE fait progresser plus vite la part des femmes sur ce statut
        x += np.where(b["Statut_Foncier_Origine"].str.startswith("Terres"), 0.06 * (annee - 2019), 0)
        n_f = rng.binomial(n_tot, sigmoid(x))
        for sexe, n in (("Femme", n_f), ("Homme", n_tot - n_f)):
            d = b[["Année", "code", "Région", "Province", "Vocation", "Statut_Foncier_Origine",
                   "Localisation", "Régime_Juridique"]].copy()
            d.insert(3, "Sexe", sexe)
            d["Nbre_Propriétés"] = n
            moy = d["Vocation"].map(SUPERFICIE_MOYENNE_HA) * np.where(d["code"].isin(SUD), 1.5, 1.0)
            moy = moy * (0.72 if sexe == "Femme" else 1.0)
            d["Superficie"] = np.round(n * moy * rng.lognormal(0, 0.25, len(d)), 2)
            prix = np.array([PRIX_HA[v][0 if m == "Urbain" else 1] for v, m in
                             zip(d["Vocation"], d["Localisation"])])
            prix = prix * d["code"].map(PRIX_REGION).values * (0.93 if sexe == "Femme" else 1.0)
            d["Valeur_Propriétés"] = np.round(d["Superficie"] * prix * rng.lognormal(0, 0.2, len(d)))
            p_dir = (0.55 if sexe == "Femme" else 0.74) + np.where(
                d["Vocation"].str.startswith("Agricole"), 0.08, 0)
            d["Nbre_Expl_Directe"] = rng.binomial(n, p_dir)
            p_hyp = (0.025 if sexe == "Femme" else 0.05) * np.where(d["Localisation"] == "Urbain", 1.5, 1)
            d["Nbre_Hypothèque"] = rng.binomial(n, p_hyp)
            a1.append(d)
    a1 = pd.concat(a1, ignore_index=True)
    a1["Source"] = np.where(a1["Régime_Juridique"] == "Non immatriculé", "DGI", "ANCFCC")

    # ---------- A1 par tranche d'âge (ANCFCC : immatriculé + en cours) ----------
    anc = a1[a1["Source"] == "ANCFCC"].groupby(["Année", "code", "Région", "Province", "Sexe"],
                                                 as_index=False)[["Nbre_Propriétés", "Superficie",
                                                                  "Valeur_Propriétés"]].sum()
    probs = {"Femme": [0.015, 0.07, 0.22, 0.31, 0.385], "Homme": [0.01, 0.09, 0.27, 0.33, 0.30]}
    age = []
    for r in anc.itertuples(index=False):
        rep = rng.multinomial(int(r.Nbre_Propriétés), probs[r.Sexe])
        part = rep / max(rep.sum(), 1)
        bruit = rng.lognormal(0, 0.08, 5)
        part_s = part * bruit / max((part * bruit).sum(), 1e-9)
        for t, n, ps in zip(TRANCHES_AGE, rep, part_s):
            age.append((r.Année, r.code, r.Région, r.Province, r.Sexe, t, int(n),
                        round(r.Superficie * ps, 2), round(r.Valeur_Propriétés * ps)))
    age = pd.DataFrame(age, columns=["Année", "code", "Région", "Province", "Sexe", "Tranches_Age",
                                     "Nbre_Propriétés", "Superficie", "Valeur_Propriétés"])

    # ---------- A2 : accès par voie d'exploitation (DSS) ----------
    agri = a1[a1["Vocation"].str.startswith("Agricole")].groupby(
        ["Année", "code", "Région", "Province", "Vocation"], as_index=False)["Nbre_Propriétés"].sum()
    a2 = []
    for r in agri.itertuples(index=False):
        n_tot = rng.poisson(r.Nbre_Propriétés * 0.6)
        pf = sigmoid(logit(0.07) + 0.8 * eff_region[r.code] + 0.03 * (r.Année - 2019) + rng.normal(0, .1))
        nf = rng.binomial(n_tot, pf)
        for sexe, n in (("Femme", nf), ("Homme", n_tot - nf)):
            pdir = 0.60 if sexe == "Femme" else 0.80
            nd = rng.binomial(n, pdir)
            sup = {"Agricole en Bour": (2.1, 3.4), "Agricole en irrigué": (1.4, 2.3)}[r.Vocation]
            s_moy = sup[0] if sexe == "Femme" else sup[1]
            for mode, k in (("Directe", nd), ("Indirecte", n - nd)):
                a2.append((r.Année, r.code, r.Région, r.Province, sexe, r.Vocation, mode, int(k),
                           round(k * s_moy * rng.lognormal(0, 0.2), 2)))
    a2 = pd.DataFrame(a2, columns=["Année", "code", "Région", "Province", "Sexe", "Vocation",
                                   "Mode_Exploitation", "Nbre_Exploitations", "Superficie_Exploitée"])

    # ---------- A4 : revendications de droits fonciers (MJ) ----------
    compat = {  # (nature, mode) -> poids ; 0 = combinaison impossible
        ("Propriété privée (Melk)", "Recours judiciaire"): 1.0,
        ("Propriété privée (Melk)", "Opposition à l'immatriculation"): 0.8,
        ("Succession", "Recours judiciaire"): 1.4, ("Succession", "Opposition à l'immatriculation"): 0.3,
        ("Jouissance des TCE", "Recours aux instances de tutelle des TCE"): 0.9,
        ("Jouissance des TCE", "Recours judiciaire"): 0.2,
        ("Melkisation des TCE", "Recours aux instances de tutelle des TCE"): 0.5,
        ("Autre", "Recours judiciaire"): 0.3, ("Autre", "Opposition à l'immatriculation"): 0.2,
    }
    pf_nat = {"Propriété privée (Melk)": 0.18, "Succession": 0.45, "Jouissance des TCE": 0.35,
              "Melkisation des TCE": 0.25, "Autre": 0.20}
    sup_nat = {"Propriété privée (Melk)": 1.2, "Succession": 0.8, "Jouissance des TCE": 4.0,
               "Melkisation des TCE": 3.0, "Autre": 1.5}
    a4 = []
    for annee, (code, (nom_r, provs)), ((nat, mode), w) in itertools.product(
            ANNEES, REGIONS.items(), compat.items()):
        poids_tce = REGIONS_TCE.get(code, 1.0) if "TCE" in nat else 1.0
        n_tot = rng.poisson(45 * len(provs) * w * poids_tce * (0.4 if code in SUD else 1))
        pf = sigmoid(logit(pf_nat[nat]) + 0.04 * (annee - 2019) + rng.normal(0, 0.1))
        nf = rng.binomial(n_tot, pf)
        for sexe, n in (("Femme", nf), ("Homme", n_tot - nf)):
            taux = (0.48 if sexe == "Femme" else 0.55) + 0.01 * (annee - 2019)
            a4.append((annee, code, nom_r, sexe, nat, mode, int(n),
                       round(n * sup_nat[nat] * rng.lognormal(0, 0.25), 2), int(rng.binomial(n, taux))))
    a4 = pd.DataFrame(a4, columns=["Année", "code", "Région", "Sexe", "Nature_Droit",
                                   "Mode_Revendication", "Nbre_Cas", "Superficie_Revendiquée",
                                   "Nbre_Cas_Résolus"])

    # ---------- G1.1 : présence des femmes dans les instances représentatives (MI-DAR) ----------
    tailles = {"Conseil régional": 55, "Conseil provincial": 25, "Conseil communal": 2600,
               "Assemblée des Nouabs": 300, "Conseil de tutelle": 40, "CRUI": 18}
    pf_avant = {"Conseil régional": 0.37, "Conseil provincial": 0.05, "Conseil communal": 0.21,
                "Assemblée des Nouabs": 0.01, "Conseil de tutelle": 0.04, "CRUI": 0.12}
    pf_apres = {"Conseil régional": 0.38, "Conseil provincial": 0.30, "Conseil communal": 0.26,
                "Assemblée des Nouabs": 0.03, "Conseil de tutelle": 0.10, "CRUI": 0.17}
    g1 = []
    for code, (nom_r, provs) in REGIONS.items():
        for inst in INSTANCES:
            n_inst = {"Conseil provincial": len(provs), "Conseil communal": 1}.get(inst, 1)
            tot_avant = int(tailles[inst] * n_inst * rng.uniform(0.6, 1.4) * (0.4 if code in SUD else 1))
            tot_apres = int(tot_avant * rng.uniform(0.95, 1.05))
            nf_avant = rng.binomial(tot_avant, pf_avant[inst])
            nf_apres = rng.binomial(tot_apres, pf_apres[inst])
            for annee in ANNEES:  # mandat élu en 2015 puis renouvelé en septembre 2021
                tot, nf = (tot_avant, nf_avant) if annee < 2021 else (tot_apres, nf_apres)
                for sexe, n in (("Femme", nf), ("Homme", tot - nf)):
                    g1.append((annee, code, nom_r, inst, sexe, int(n)))
    g1 = pd.DataFrame(g1, columns=["Année", "code", "Région", "Instance", "Sexe", "Nbre_Membres"])
    return a1, age, a2, a4, g1


# ------------------------------------------------------------------------------------------
# 2. Injection d'erreurs réalistes, consignées dans un journal de vérité
# ------------------------------------------------------------------------------------------
VARIANTES_REGION = {
    "Fès-Meknès": ["Fes-Meknes", "FES MEKNES", "Fès - Meknès"],
    "Rabat-Salé-Kénitra": ["Rabat Sale Kenitra", "Rabat-Sale-Kenitra"],
    "Béni Mellal-Khénifra": ["Beni Mellal-Khenifra", "Béni-Mellal Khénifra"],
    "Casablanca-Settat": ["Casablanca - Settat", "Casa-Settat"],
    "Tanger-Tétouan-Al Hoceïma": ["Tanger-Tetouan-Al Hoceima", "Tanger Tétouan Al Hoceima"],
    "Marrakech-Safi": ["Marrakech Safi", "MARRAKECH-SAFI"],
    "Drâa-Tafilalet": ["Draa-Tafilalet", "Draa Tafilalt"],
    "Souss-Massa": ["Souss Massa", "SOUSS-MASSA"],
    "L'Oriental": ["Oriental", "L’Oriental"],
    "Guelmim-Oued Noun": ["Guelmim Oued Noun"], "Laâyoune-Sakia El Hamra": ["Laayoune-Sakia El Hamra"],
    "Dakhla-Oued Ed-Dahab": ["Dakhla-Oued Eddahab"],
}
VARIANTES_VOCATION = {"Agricole en Bour": ["Agricole Bour", "agricole en bour"],
                      "Agricole en irrigué": ["Agricole irrigué", "agricole en irrigue"],
                      "Habitation": ["Habitat", "habitation "], "Commerciale": ["Commercial"],
                      "Industrielle": ["Industriel"], "Terres non cultivables": ["Terres incultes"]}
CODES_SEXE = {"Femme": ["F", "féminin", "Féminin", "2"], "Homme": ["M", "H", "Masculin", "1"]}


class Injecteur:
    def __init__(self, rng):
        self.rng = rng
        self.journal = []
        self.paires = []

    def injecter(self, df, fichier, taux=1.0, mesures=(), cle_dims=()):
        """Modifie df (copie) et renvoie la version livrée ; journalise chaque erreur par _uid."""
        rng = self.rng
        taux = taux * rng.uniform(0.5, 1.7)  # chaque livraison a sa propre « propreté »
        df = df.copy().reset_index(drop=True).astype(object)
        df["_uid"] = np.arange(len(df), dtype=float)
        n = len(df)
        cle_orig = df[[c for c in df.columns if c in DIMENSIONS]].astype(str).agg("|".join, axis=1).tolist()
        sexe_orig = df["Sexe"].tolist()
        libres = set(range(n))
        erreurs = []  # (uid, type, colonne, avant, après)

        def tirer(frac, mini=1, condition=None):
            pool = [i for i in libres if condition is None or condition(i)]
            k = min(len(pool), max(mini, int(round(frac * n * taux))))
            choix = list(rng.choice(pool, size=k, replace=False)) if k else []
            libres.difference_update(choix)
            return choix

        def poser(i, type_e, col, val):
            avant = df.iat[i, df.columns.get_loc(col)]
            df.iat[i, df.columns.get_loc(col)] = val
            erreurs.append((float(df.iat[i, df.columns.get_loc("_uid")]), type_e, col, avant, val))

        cols = df.columns
        num = lambda i, c: pd.notna(df.iat[i, cols.get_loc(c)]) and float(df.iat[i, cols.get_loc(c)]) > 0
        # E03 — libellé non standard (région, vocation)
        for i in tirer(0.004):
            poser(i, "E03_libelle_non_standard", "Région",
                  rng.choice(VARIANTES_REGION[df.iat[i, cols.get_loc("Région")]]))
        if "Vocation" in cols:
            for i in tirer(0.002):
                poser(i, "E03_libelle_non_standard", "Vocation",
                      rng.choice(VARIANTES_VOCATION[df.iat[i, cols.get_loc("Vocation")]]))
        # E09 — codage du sexe
        for i in tirer(0.003):
            poser(i, "E09_codage_sexe", "Sexe", rng.choice(CODES_SEXE[df.iat[i, cols.get_loc("Sexe")]]))
        # E13 — année mal formatée
        for i in tirer(0.002):
            a = int(df.iat[i, cols.get_loc("Année")])
            poser(i, "E13_format_annee", "Année", rng.choice([f"{a}.0", f" {a}", f"'{a}"]))
        # E07 — mesure manquante
        for i in tirer(0.003):
            poser(i, "E07_mesure_manquante", m := rng.choice(list(mesures)), np.nan)
        # E08 — dimension clé manquante
        for i in tirer(0.0006):
            poser(i, "E08_dimension_manquante", rng.choice(list(cle_dims)), np.nan)
        # E06 — valeur négative
        m0 = mesures[0]
        for i in tirer(0.0006, condition=lambda i: num(i, m0)):
            poser(i, "E06_valeur_negative", m0, -abs(float(df.iat[i, cols.get_loc(m0)])))
        if "Vocation" in cols and "Valeur_Propriétés" in cols:  # contrôles propres au fichier A1
            # E05 — superficie saisie en m² au lieu d'hectares
            for i in tirer(0.0015, condition=lambda i: num(i, "Superficie")):
                poser(i, "E05_unite_m2", "Superficie", round(float(df.iat[i, cols.get_loc("Superficie")]) * 1e4, 0))
            # E15 — valeur saisie en milliers de MAD
            for i in tirer(0.001, condition=lambda i: num(i, "Valeur_Propriétés")):
                poser(i, "E15_valeur_en_milliers", "Valeur_Propriétés",
                      round(float(df.iat[i, cols.get_loc("Valeur_Propriétés")]) / 1000, 1))
            # E10 — valeur aberrante (superficie multipliée par 30 à 80)
            for i in tirer(0.001, condition=lambda i: num(i, "Superficie")):
                poser(i, "E10_valeur_aberrante", "Superficie",
                      round(float(df.iat[i, cols.get_loc("Superficie")]) * rng.uniform(30, 80), 2))
            # E14 — incohérence logique : 0 propriété mais une superficie
            for i in tirer(0.0005, condition=lambda i: num(i, "Superficie")):
                poser(i, "E14_incoherence_logique", "Nbre_Propriétés", 0)
        if "Province" in cols:  # E04 — province qui n'appartient pas à la région déclarée
            provs = list(PROVINCE_REGION)
            for i in tirer(0.0005):
                reg = df.iat[i, cols.get_loc("Région")]
                autre = rng.choice([p for p in provs if PROVINCE_REGION[p] != reg])
                poser(i, "E04_province_hors_region", "Province", autre)

        # E11 — paire incomplète : on supprime la ligne « Homme » d'une combinaison
        cles = [c for c in df.columns if c in DIMENSIONS]
        a_supprimer = []
        for i in tirer(0.001, condition=lambda i: df.iat[i, cols.get_loc("Sexe")] == "Femme"):
            ligne = df.iloc[i]
            masque = (df["Sexe"] == "Homme")
            for c in cles:
                masque &= df[c].astype(str) == str(ligne[c])
            idx = list(df.index[masque])
            if idx:
                a_supprimer += idx
                erreurs.append((float(ligne["_uid"]), "E11_paire_incomplete", "Sexe", "Homme", "absent"))
        uids_supprimes = set(df.loc[a_supprimer, "_uid"])
        erreurs = [e for e in erreurs if e[0] not in uids_supprimes]
        df = df.drop(index=a_supprimer)

        # E02 — doublon de clé avec mesures contradictoires ; E01 — doublon exact
        ajouts = []
        presents = set(df.index)
        restants = sorted(i for i in libres if i in presents)
        restants_e02 = [i for i in restants if pd.notna(df.loc[i, m0]) and float(df.loc[i, m0]) >= 1]
        for j, i in enumerate(rng.choice(restants_e02, size=max(1, int(0.001 * n * taux)), replace=False)):
            copie = df.loc[i].copy()
            if pd.notna(copie[m0]) and float(copie[m0]) > 0:
                facteur = rng.uniform(1.1, 1.3)
                copie[m0] = (int(round(float(copie[m0]) * facteur)) if m0.startswith("Nbre")
                             else round(float(copie[m0]) * facteur, 2))
            else:
                copie[m0] = 5
            copie["_uid"] = df.loc[i, "_uid"] + 0.5
            ajouts.append(copie)
            erreurs.append((float(df.loc[i, "_uid"]), "E02_doublon_conflictuel", m0, "", ""))
            erreurs.append((float(copie["_uid"]), "E02_doublon_conflictuel", m0, "", ""))
        libres.difference_update(set(df.index[df["_uid"].isin([e[0] for e in erreurs])]))
        restants = sorted(i for i in libres if i in presents)
        for i in rng.choice(restants, size=max(1, int(0.003 * n * taux)), replace=False):
            copie = df.loc[i].copy()
            copie["_uid"] = df.loc[i, "_uid"] + 0.25
            ajouts.append(copie)
            erreurs.append((float(copie["_uid"]), "E01_doublon_exact", "*", "", ""))
        if ajouts:
            df = pd.concat([df, pd.DataFrame(ajouts)], ignore_index=True)
        df = df.sort_values("_uid", kind="stable").reset_index(drop=True)

        ligne_de = {u: k + 2 for k, u in enumerate(df["_uid"])}  # ligne 1 = en-têtes
        # table des paires Femme/Homme d'origine : sert à évaluer la règle R12
        prem = {}
        for u in df["_uid"]:
            prem.setdefault((cle_orig[int(u)], sexe_orig[int(u)]), ligne_de[u])
        for u in df["_uid"]:
            autre = "Homme" if sexe_orig[int(u)] == "Femme" else "Femme"
            self.paires.append((fichier, ligne_de[u], prem.get((cle_orig[int(u)], autre))))
        for uid, t, c, av, ap in erreurs:
            self.journal.append({"fichier": fichier, "ligne": ligne_de[uid], "type_erreur": t,
                                 "colonne": c, "avant": av, "apres": ap})
        return df.drop(columns=["_uid", "code"], errors="ignore")

    def erreur_fichier(self, fichier, type_e, colonne, avant, apres):
        self.journal.append({"fichier": fichier, "ligne": None, "type_erreur": type_e,
                             "colonne": colonne, "avant": avant, "apres": apres})


def ecrire_excel(df, chemin, feuille="Donnees"):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(chemin, engine="xlsxwriter") as w:
        df.to_excel(w, sheet_name=feuille, index=False, na_rep="")


def main():
    VERITE.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    inj = Injecteur(rng)
    a1, age, a2, a4, g1 = simuler_verite(rng)
    # tables « vérité » (sans erreur) gardées pour l'évaluation et les tests
    for nom, t in (("A1_propriete", a1), ("A1_age", age), ("A2_exploitation", a2),
                   ("A4_revendication", a4), ("G1_instances", g1)):
        t.to_csv(VERITE / f"verite_{nom}.csv.gz", index=False)

    manifeste = []
    mesures_a1 = ("Superficie", "Valeur_Propriétés", "Nbre_Propriétés")
    dims_a1 = ("Vocation", "Statut_Foncier_Origine", "Localisation", "Régime_Juridique")
    echeance = lambda a: pd.Timestamp(a + 1, 3, 31)
    for annee in ANNEES:
        # --- ANCFCC : A1 immatriculé + en cours, Excel conforme au template
        d = a1[(a1["Année"] == annee) & (a1["Source"] == "ANCFCC")][["code"] + CONTRATS["A1_propriete"]]
        f = f"ANCFCC/ANCFCC_A1_propriete_{annee}.xlsx"
        liv = inj.injecter(d, f, 1.0, mesures_a1, dims_a1)
        if annee == 2022:  # E12 — le template a été modifié par la PP
            liv = liv.rename(columns={"Nbre_Propriétés": "Nombre de propriétés"})
            inj.erreur_fichier(f, "E12_colonne_renommee", "Nbre_Propriétés", "Nbre_Propriétés",
                               "Nombre de propriétés")
        ecrire_excel(liv, RAW / f)
        manifeste.append((f, "ANCFCC", "A1_propriete", annee, echeance(annee) - pd.Timedelta(
            days=int(rng.integers(-40, 25)))))
        # --- DGI : A1 non immatriculé, CSV « à la française » (;  , décimale  cp1252)
        d = a1[(a1["Année"] == annee) & (a1["Source"] == "DGI")][["code"] + CONTRATS["A1_propriete"]]
        f = f"DGI/DGI_A1_non_immatricule_{annee}.csv"
        liv = inj.injecter(d, f, 1.0, mesures_a1, dims_a1)
        if annee == 2021:  # libellés en majuscules sans accents sur tout le fichier
            for c in ("Région", "Province", "Vocation", "Localisation", "Statut_Foncier_Origine"):
                liv[c] = liv[c].map(lambda s: s if pd.isna(s) else sans_accents(s).replace("’", "'").upper())
            inj.erreur_fichier(f, "E03_libelle_non_standard", "Région…", "casse/accents", "MAJUSCULES")
        if annee == 2023:  # codes F / M sur tout le fichier
            liv["Sexe"] = liv["Sexe"].replace({"Femme": "F", "Homme": "M"})
            inj.erreur_fichier(f, "E09_codage_sexe", "Sexe", "Femme/Homme", "F/M")
        entetes = {"Année": "ANNEE", "Région": "REGION", "Province": "PROVINCE", "Sexe": "SEXE",
                   "Vocation": "VOCATION", "Statut_Foncier_Origine": "STATUT_FONCIER",
                   "Localisation": "MILIEU", "Régime_Juridique": "REGIME",
                   "Nbre_Propriétés": "NB_PROPRIETES", "Superficie": "SUPERFICIE_HA",
                   "Valeur_Propriétés": "VALEUR_MAD", "Nbre_Expl_Directe": "NB_EXPL_DIRECTE",
                   "Nbre_Hypothèque": "NB_HYPOTHEQUE"}
        inj.erreur_fichier(f, "E12_colonne_renommee", "*", "template", "en-têtes DGI")
        for c in ("Nbre_Propriétés", "Superficie", "Valeur_Propriétés", "Nbre_Expl_Directe",
                  "Nbre_Hypothèque"):
            liv[c] = pd.to_numeric(liv[c])
        (RAW / "DGI").mkdir(parents=True, exist_ok=True)
        liv.rename(columns=entetes).to_csv(RAW / f, sep=";", decimal=",", index=False,
                                            encoding="cp1252", errors="replace")
        manifeste.append((f, "DGI", "A1_propriete", annee, echeance(annee) + pd.Timedelta(
            days=int(rng.integers(-10, 70)))))
        # --- ANCFCC : déclinaison par tranche d'âge
        d = age[age["Année"] == annee][["code"] + CONTRATS["A1_age"]]
        f = f"ANCFCC/ANCFCC_A1_age_{annee}.xlsx"
        liv = inj.injecter(d, f, 1.0, ("Superficie", "Valeur_Propriétés", "Nbre_Propriétés"),
                           ("Tranches_Age",))
        ecrire_excel(liv, RAW / f)
        manifeste.append((f, "ANCFCC", "A1_age", annee, echeance(annee) + pd.Timedelta(
            days=int(rng.integers(-30, 30)))))
    # --- DSS : un classeur, une feuille par année
    f = "DSS/DSS_A2_exploitation_2019_2025.xlsx"
    (RAW / "DSS").mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(RAW / f, engine="xlsxwriter") as w:
        for annee in ANNEES:
            d = a2[a2["Année"] == annee][["code"] + CONTRATS["A2_exploitation"]]
            liv = inj.injecter(d, f"{f}#{annee}", 1.0, ("Superficie_Exploitée", "Nbre_Exploitations"),
                               ("Vocation", "Mode_Exploitation"))
            liv.to_excel(w, sheet_name=str(annee), index=False, na_rep="")
    manifeste.append((f, "DSS", "A2_exploitation", 2025, pd.Timestamp(2026, 4, 20)))
    # --- MJ : un CSV UTF-8 pour toutes les années
    f = "MJ/MJ_A4_revendications_2019_2025.csv"
    liv = inj.injecter(a4[["code"] + CONTRATS["A4_revendication"]], f, 3.0, ("Superficie_Revendiquée", "Nbre_Cas"),
                       ("Nature_Droit", "Mode_Revendication"))
    (RAW / "MJ").mkdir(parents=True, exist_ok=True)
    liv.to_csv(RAW / f, index=False, encoding="utf-8")
    manifeste.append((f, "MJ", "A4_revendication", 2025, pd.Timestamp(2026, 3, 15)))
    # --- MI-DAR : instances représentatives
    f = "MI-DAR/MI_G1_instances_2019_2025.xlsx"
    liv = inj.injecter(g1[["code"] + CONTRATS["G1_instances"]], f, 3.0, ("Nbre_Membres",), ("Instance",))
    ecrire_excel(liv, RAW / f)
    manifeste.append((f, "MI-DAR", "G1_instances", 2025, pd.Timestamp(2026, 2, 28)))

    pd.DataFrame(manifeste, columns=["fichier", "source", "type_fichier", "annee_couverte",
                                     "date_reception"]).assign(
        echeance=lambda m: pd.to_datetime((m["annee_couverte"] + 1).astype(str) + "-03-31")
    ).to_csv(RAW / "manifeste_livraisons.csv", index=False)
    pd.DataFrame(inj.paires, columns=["fichier", "ligne", "ligne_partenaire"]).to_csv(
        VERITE / "paires_livrees.csv.gz", index=False)
    j = pd.DataFrame(inj.journal)
    j.to_csv(VERITE / "erreurs_injectees.csv", index=False)
    print(f"{len(manifeste)} fichiers écrits, {len(j)} erreurs cachées")


if __name__ == "__main__":
    main()
