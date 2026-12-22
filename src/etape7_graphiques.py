"""Étape 7 — GRAPHIQUES : 16 images PNG, chacune répond à une question."""
import matplotlib

matplotlib.use("Agg")                       # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import GRAPHES, REGION_ABR, RESULTATS

ROUGE, BLEU, OCRE, GRIS, ENCRE = "#C0313A", "#2C7FB0", "#B8860B", "#B9BEC5", "#22262B"
plt.rcParams.update({
    "figure.figsize": (9, 5), "figure.dpi": 150, "font.size": 11, "text.color": ENCRE,
    "axes.edgecolor": GRIS, "axes.labelcolor": ENCRE, "axes.titlesize": 13,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 14,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "axes.grid": True, "grid.color": "#ECEEF1", "xtick.color": ENCRE, "ytick.color": ENCRE,
    "legend.frameon": False})


def enregistrer(nom):
    """Ajoute la mention obligatoire et enregistre l'image."""
    plt.figtext(0.99, 0.01, "Données simulées", ha="right", fontsize=9, color="#7A828B")
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    plt.savefig(GRAPHES / f"{nom}.png")
    plt.close()


def courbes(t, colonnes, titre, nom):
    """Une courbe par colonne, avec la dernière valeur écrite au bout."""
    for (colonne, texte), couleur in zip(colonnes.items(), (ROUGE, BLEU, OCRE)):
        plt.plot(t["annee"], t[colonne], color=couleur, linewidth=2.2, marker="o", label=texte)
        dernier = (t["annee"].iloc[-1], t[colonne].iloc[-1])
        plt.annotate(f"{dernier[1]:.1f} %", dernier, xytext=(8, -4), textcoords="offset points")
    plt.xlim(t["annee"].min() - 0.2, t["annee"].max() + 0.8)
    plt.ylim(bottom=0)
    plt.ylabel("Part (%)")
    plt.title(titre)
    plt.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncols=len(colonnes))
    enregistrer(nom)


def barres(noms, valeurs, titre, nom, couleurs=ROUGE, decimales=1):
    """Barres horizontales avec la valeur au bout."""
    dessin = plt.barh(noms, valeurs, color=couleurs, height=0.68)
    plt.bar_label(dessin, fmt=f"%.{decimales}f", padding=4)
    plt.grid(axis="y", visible=False)
    plt.title(titre)
    enregistrer(nom)


def points_relies(noms, gauche, droite, textes, titre, nom, axe, couleurs=(ROUGE, BLEU)):
    """Deux points par ligne, reliés par un trait : la longueur du trait est l'écart."""
    y = np.arange(len(noms))
    plt.hlines(y, gauche, droite, color="#D5D8DC", linewidth=3)
    for valeurs, texte, couleur in zip((gauche, droite), textes, couleurs):
        plt.scatter(valeurs, y, color=couleur, s=60, zorder=3, label=texte)
    plt.yticks(y, noms)
    plt.grid(axis="y", visible=False)
    plt.xlabel(axe)
    plt.title(titre)
    plt.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncols=2)
    enregistrer(nom)


# ------------------------------------------------------------------ la qualité des fichiers
def tableau_des_notes(lots):
    """Une ligne par type de fichier, une colonne par année."""
    lots["ligne"] = lots["source"] + " : " + lots["type_fichier"].str.replace("_", " ")
    # l'année est à la fin du nom : ..._2023.csv, ou ...#2023 pour une feuille Excel
    lots["annee"] = lots["fichier"].str.extract(r"(\d{4})(?:\.\w+)?$")[0]
    lots.loc[lots["source"].isin(["MJ", "MI-DAR"]), "annee"] = "2019-2025"
    return lots.pivot_table(index="ligne", columns="annee", values="score_qualite")


def notes_des_lots(t):
    """Une case par livraison. Vert = bon fichier, rouge = mauvais fichier."""
    plt.imshow(t, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    for i, j in zip(*np.where(t.notna())):
        plt.text(j, i, f"{t.iloc[i, j]:.0f}", ha="center", va="center", fontweight="bold")
    plt.xticks(range(len(t.columns)), t.columns)
    plt.yticks(range(len(t)), t.index)
    plt.grid(visible=False)
    plt.title("Note de chaque livraison (sur 100)")
    enregistrer("02_notes_des_lots")


def impact(t):
    """La vérité, le calcul sans contrôle, et notre pipeline."""
    x, largeur = np.arange(len(t)), 0.27
    for k, (colonne, texte, couleur) in enumerate((
            ("verite", "Vérité", GRIS), ("sans_controle", "Sans contrôle qualité", OCRE),
            ("avec_controle", "Avec notre pipeline", ROUGE))):
        dessin = plt.bar(x + (k - 1) * largeur, t[colonne], largeur, color=couleur, label=texte)
        plt.bar_label(dessin, fmt="%.0f", padding=2, fontsize=9)
    plt.xticks(x, t["annee"])
    plt.grid(axis="x", visible=False)
    plt.ylabel("A1.b : part en superficie (%)")
    plt.title("Sans contrôle qualité, l'indicateur est faux")
    plt.legend()
    enregistrer("03_impact_du_controle")


def rappel_et_precision(rappel, precision):
    """À gauche : les erreurs retrouvées. À droite : les alertes qui avaient raison."""
    _, (g, d) = plt.subplots(1, 2, figsize=(11, 5.2))
    rappel = rappel.sort_values("cachees")
    noms = rappel["type_erreur"].str[:3] + " " + rappel["type_erreur"].str[4:].str.replace("_", " ")
    g.barh(noms, rappel["cachees"], color="#E3E5E8", height=0.8, label="cachées")
    g.barh(noms, rappel["trouvees"], color=BLEU, height=0.45, label="retrouvées")
    for i, pct in enumerate(rappel["rappel_pct"]):
        g.text(rappel["cachees"].iloc[i] + 8, i, f"{pct:.0f} %", va="center", fontsize=9)
    g.set_title("Rappel : erreurs retrouvées")
    g.legend(loc="lower right")
    precision = precision.iloc[::-1]
    couleurs = [BLEU if p == 100 else OCRE for p in precision["precision_pct"]]
    d.barh(precision["regle"], precision["precision_pct"], color=couleurs, height=0.7)
    for i, (pct, n) in enumerate(zip(precision["precision_pct"], precision["alertes"])):
        d.text(pct + 2, i, f"{pct:.0f} % ({n} alertes)", va="center", fontsize=9)
    d.set_xlim(0, 150)
    d.set_xticks(range(0, 101, 25))
    d.set_title("Précision : alertes justifiées")
    for dessin in (g, d):
        dessin.grid(axis="y", visible=False)
        dessin.tick_params(labelsize=9)
    enregistrer("13_rappel_precision")


# ------------------------------------------------------------------ les territoires
CASES = {"TTA": (0, 2), "ORI": (0, 3), "RSK": (1, 1), "FM": (1, 2), "CS": (2, 0), "BMK": (2, 1),
         "DT": (2, 2), "MS": (3, 0), "SM": (3, 1), "GON": (4, 0), "LSH": (5, 0), "DOD": (6, 0)}


def carte_en_cases(t):
    """Une case par région, à peu près à sa place sur la carte. Foncé = plus de femmes."""
    t = t.pivot(index="abr", columns="annee", values="a1a_nombre")
    mini, maxi = t[2025].min(), t[2025].max()
    plt.figure(figsize=(6.4, 7.6))
    for abr, (ligne, colonne) in CASES.items():
        force = (t.loc[abr, 2025] - mini) / (maxi - mini)
        plt.gca().add_patch(plt.Rectangle((colonne, -ligne), 0.94, 0.92,
                                          color=plt.cm.Reds(0.12 + 0.75 * force)))
        encre = "white" if force > 0.5 else ENCRE
        for texte, hauteur, taille in ((abr, 0.68, 12), (f"{t.loc[abr, 2025]:.1f} %", 0.38, 11.5),
                                       (f"{t.loc[abr, 2025] - t.loc[abr, 2019]:+.1f} pt", 0.13, 9)):
            plt.text(colonne + 0.47, -ligne + hauteur, texte, ha="center", va="center",
                     fontsize=taille, color=encre, fontweight="bold" if texte == abr else None)
    plt.xlim(-0.05, 4)
    plt.ylim(-6.1, 1)
    plt.axis("off")
    plt.title("A1.a en 2025, et progression depuis 2019")
    enregistrer("05_a1_regions")


def contributions(t):
    """Quelle région fait monter le chiffre national ?"""
    t = t.sort_values("progression")
    plt.barh(t["region"], t["progression"], color=ROUGE, height=0.68,
             label="la part des femmes progresse dans la région")
    plt.barh(t["region"], t["structure"], left=t["progression"].where(t["structure"] > 0, 0),
             color=OCRE, height=0.68, label="la région pèse plus, ou moins, dans le pays")
    plt.axvline(0, color=ENCRE, linewidth=0.8)
    plt.grid(axis="y", visible=False)
    plt.xlabel("Points apportés à la hausse nationale")
    total = t["progression"].sum() + t["structure"].sum()
    plt.title(f"D'où viennent les {total:+.1f} points entre 2019 et 2025 ?")
    plt.legend(loc="lower right", fontsize=9)
    enregistrer("14_contribution_regions")


def projections(t):
    """Un petit graphique par région : le passé, la droite jusqu'en 2030, la marge d'erreur."""
    noms = ["Maroc"] + list(REGION_ABR)
    _, cadres = plt.subplots(3, 5, figsize=(11, 6.4), sharex=True, sharey=True)
    for cadre, nom in zip(cadres.flat, noms):
        g = t[t["region"] == nom]
        cadre.fill_between(g["annee"], g["bas"], g["haut"], color=ROUGE, alpha=0.18, linewidth=0)
        cadre.plot(g["annee"], g["prevision"], color=ROUGE, linestyle="--", linewidth=1.3)
        cadre.plot(g["annee"], g["observe"], color=ENCRE, marker="o", markersize=3.5)
        cadre.set_title(f"{REGION_ABR.get(nom, nom)} : {g['prevision'].iloc[-1]:.0f} %", fontsize=11,
                        pad=4)
        cadre.set_xticks([2020, 2025, 2030])
    for cadre in cadres.flat[len(noms):]:
        cadre.axis("off")
    plt.suptitle("A1.a jusqu'en 2030 si la tendance continue (marge à 95 %)", x=0.01, ha="left",
                 fontweight="bold", fontsize=13)
    enregistrer("11_projection_2030")


def groupes(t):
    """À gauche : une province = un point. À droite : le portrait de chaque groupe."""
    colonnes = {"en_nombre": "nombre", "en_superficie": "superficie", "en_valeur": "valeur",
                "rural": "rural", "agricole": "agricole", "taille_f_h": "taille F/H"}
    _, (g, d) = plt.subplots(1, 2, figsize=(11, 5), width_ratios=(1.25, 1))
    for numero, couleur in zip(sorted(t["groupe"].unique()), (OCRE, GRIS, BLEU, ROUGE)):
        p = t[t["groupe"] == numero]
        g.scatter(p["axe1"], p["axe2"], color=couleur, s=45, edgecolor="white",
                  label=f"Groupe {numero} ({len(p)} provinces)")
    for _, p in pd.concat([t.nsmallest(3, "axe1"), t.nlargest(3, "axe1")]).iterrows():
        g.annotate(p["province"], (p["axe1"], p["axe2"]), xytext=(0, 7),
                   textcoords="offset points", ha="center", fontsize=8.5)
    g.margins(x=0.12)
    g.set_xlabel("Axe 1 : accès global des femmes")
    g.set_ylabel("Axe 2 : taille des parcelles")
    g.set_title("75 provinces, 3 profils")
    g.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncols=3, fontsize=9)
    portrait = t.groupby("groupe")[list(colonnes)].mean()
    relatif = (portrait - portrait.min()) / (portrait.max() - portrait.min())
    d.imshow(relatif, cmap="Reds", vmin=-0.2, vmax=1.6, aspect="auto")
    for i, j in np.ndindex(portrait.shape):
        d.text(j, i, f"{portrait.iloc[i, j]:.{2 if j == 5 else 1}f}", ha="center", va="center")
    d.set_xticks(range(6), colonnes.values(), rotation=25)
    d.set_yticks(range(len(portrait)), [f"Groupe {n}" for n in portrait.index])
    d.grid(visible=False)
    d.set_title("Portrait moyen (% ou rapport)")
    enregistrer("12_groupes_provinces")


# ------------------------------------------------------------------ les personnes
def pyramide(t):
    """L'âge des propriétaires : femmes à gauche, hommes à droite."""
    femmes = 100 * t["nb_femmes"] / t["nb_femmes"].sum()
    hommes = 100 * t["nb_hommes"] / t["nb_hommes"].sum()
    for valeurs, sens, texte, couleur in ((femmes, -1, "Femmes", ROUGE), (hommes, 1, "Hommes", BLEU)):
        plt.barh(t["tranche"], sens * valeurs, color=couleur, height=0.75, label=texte)
        for i, v in enumerate(valeurs):
            plt.text(sens * (v + 0.8), i, f"{v:.0f} %", va="center",
                     ha="right" if sens < 0 else "left")
    plt.xlim(-46, 46)
    plt.xticks([])
    plt.grid(visible=False)
    plt.title("Âge des propriétaires en 2025")
    plt.legend(loc="upper center", bbox_to_anchor=(0.5, -0.03), ncols=2)
    enregistrer("07_a1_age")


def main():
    ind = {nom.replace("feuille ", ""): t for nom, t in
           pd.read_excel(RESULTATS / "indicateurs.xlsx", sheet_name=None).items()}
    ana = pd.read_excel(RESULTATS / "analyses.xlsx", sheet_name=None)
    lots = pd.read_csv(RESULTATS / "lots_notes.csv")
    journal = pd.read_csv(RESULTATS / "journal_anomalies.csv", low_memory=False)
    synthese = ind["Synthese"]
    en_2025 = {nom: t[t["annee"] == 2025] for nom, t in ind.items()}

    # la qualité des fichiers
    regles = journal[journal["regle"] != "R04"]["regle"].value_counts().sort_index(ascending=False)
    barres(regles.index, regles.values, "Anomalies trouvées par règle (hors R04 : "
           f"{(journal['regle'] == 'R04').sum()} libellés)", "01_anomalies_par_regle", decimales=0)
    notes_des_lots(tableau_des_notes(lots))
    impact(ana["impact_controle"])
    rappel_et_precision(ana["rappel_controle"], ana["precision_controle"])

    # A1 : la propriété
    courbes(synthese, {"a1a_nombre": "A1.a nombre", "a1c_valeur": "A1.c valeur",
                       "a1b_superficie": "A1.b superficie"},
            "A1 : part des femmes dans les propriétés, Maroc", "04_a1_national")
    carte_en_cases(ind["A1_region"])
    c = en_2025["A1_critere"].iloc[::-1]
    noms = c["modalite"].str.replace("Terres des Collectivités Ethniques (TCE)",
                                     "Terres collectives (TCE)", regex=False)
    points_relies(noms, c["a1b_superficie"], c["a1a_nombre"], ("en superficie (A1.b)",
                  "en nombre (A1.a)"), "Partout, les femmes ont moins de terre que de titres (2025)",
                  "06_a1_criteres", "Part des femmes (%)", (BLEU, ROUGE))
    pyramide(en_2025["A1_age"])
    taille = ana["superficie_moyenne"].sort_values("Homme")
    points_relies(taille["region"], taille["Femme"], taille["Homme"], ("Femmes", "Hommes"),
                  "Taille moyenne d'une propriété agricole en 2025", "15_superficie_moyenne",
                  "Hectares par propriété")

    # A2, A4 et G1 : exploitation, revendications, instances
    courbes(synthese, {"a2a_nombre": "A2.a nombre", "a2b_superficie": "A2.b superficie"},
            "A2 : part des femmes dans les exploitations agricoles", "08_a2_exploitation")
    courbes(synthese, {"a4c_resolution": "A4.c taux de résolution", "a4a_cas": "A4.a part des cas"},
            "A4 : revendications des femmes", "09_a4_revendications")
    droits = en_2025["A4_region"].sort_values("a4c_resolution")
    points_relies(droits["region"], droits["a4c_resolution"], droits["resolution_hommes"],
                  ("Femmes", "Hommes"), "Revendications résolues en faveur du demandeur (2025)",
                  "16_resolution_femmes_hommes", "Cas résolus (%)")
    instances = ind["G1_instance"].pivot(index="instance", columns="annee", values="g11_presence")
    instances = instances.sort_values(2025)
    points_relies(instances.index, instances[2019], instances[2025], ("2019", "2025"),
                  "G1.1 : part des femmes dans les instances", "10_g1_instances",
                  "Part des femmes (%)", (GRIS, ROUGE))

    # les analyses
    projections(ana["projection_2030"])
    groupes(ana["groupes_provinces"])
    contributions(ana["pourquoi_ca_monte"])
    print(f"  {len(list(GRAPHES.glob('*.png')))} graphiques dans resultats/graphiques")


if __name__ == "__main__":
    main()
