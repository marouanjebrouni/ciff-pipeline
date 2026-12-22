"""Étape 7 — GRAPHIQUES : 12 images PNG, chacune répond à une question."""
import matplotlib

matplotlib.use("Agg")                       # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import pandas as pd

from config import GRAPHES, RESULTATS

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


def main():
    ind = {nom.replace("feuille ", ""): t for nom, t in
           pd.read_excel(RESULTATS / "indicateurs.xlsx", sheet_name=None).items()}
    ana = pd.read_excel(RESULTATS / "analyses.xlsx", sheet_name=None)
    lots = pd.read_csv(RESULTATS / "lots_notes.csv")
    journal = pd.read_csv(RESULTATS / "journal_anomalies.csv", low_memory=False)
    synthese = ind["Synthese"]
    en_2025 = {nom: t[t["annee"] == 2025] for nom, t in ind.items()}

    # 1 et 2 : la qualité des fichiers
    regles = journal[journal["regle"] != "R04"]["regle"].value_counts().sort_index(ascending=False)
    barres(regles.index, regles.values, "Anomalies trouvées par règle (hors R04 : "
           f"{(journal['regle'] == 'R04').sum()} libellés)", "01_anomalies_par_regle", decimales=0)
    pires = lots.nsmallest(10, "score_qualite").iloc[::-1]
    barres(pires["fichier"].str.split("/").str[-1], pires["score_qualite"],
           "Les 10 livraisons les moins bien notées (sur 100)", "02_notes_des_lots",
           [ROUGE if n < 50 else GRIS for n in pires["score_qualite"]])

    # 3 : à quoi sert le contrôle qualité ?
    courbes(ana["impact_controle"], {"sans_controle": "Sans contrôle qualité",
            "avec_controle": "Avec notre pipeline"},
            "A1.b avec et sans contrôle qualité", "03_impact_du_controle")

    # 4 à 7 : l'accès à la propriété (A1)
    courbes(synthese, {"a1a_nombre": "A1.a nombre", "a1c_valeur": "A1.c valeur",
                       "a1b_superficie": "A1.b superficie"},
            "A1 : part des femmes dans les propriétés, Maroc", "04_a1_national")
    regions = en_2025["A1_region"].sort_values("a1a_nombre")
    barres(regions["region"], regions["a1a_nombre"], "A1.a par région en 2025 (%)",
           "05_a1_regions")
    criteres = en_2025["A1_critere"].iloc[::-1]
    noms = criteres["critere"] + " : " + criteres["modalite"]
    noms = noms.str.replace("Terres des Collectivités Ethniques (TCE)", "TCE", regex=False)
    barres(noms, criteres["a1a_nombre"], "A1.a selon le type de foncier en 2025 (%)",
           "06_a1_criteres")
    age = en_2025["A1_age"]
    barres(age["tranche"].iloc[::-1], age["a1a_nombre"].iloc[::-1],
           "A1.a par tranche d'âge en 2025 (%)", "07_a1_age")

    # 8 à 10 : exploitation (A2), droits (A3), revendications (A4), instances (G1)
    courbes(synthese, {"a2a_nombre": "A2.a nombre", "a2b_superficie": "A2.b superficie"},
            "A2 : part des femmes dans les exploitations agricoles", "08_a2_exploitation")
    courbes(synthese, {"a4c_resolution": "A4.c taux de résolution", "a4a_cas": "A4.a part des cas"},
            "A4 : revendications des femmes", "09_a4_revendications")
    instances = ind["G1_instance"].pivot(index="instance", columns="annee", values="g11_presence")
    instances = instances[[2019, 2025]].sort_values(2025)
    plt.hlines(instances.index, instances[2019], instances[2025], color=GRIS, linewidth=2)
    plt.scatter(instances[2019], instances.index, color=GRIS, s=70, label="2019", zorder=3)
    plt.scatter(instances[2025], instances.index, color=ROUGE, s=70, label="2025", zorder=3)
    plt.title("G1.1 : part des femmes dans les instances (%)")
    plt.legend(loc="lower right")
    enregistrer("10_g1_instances")

    # 11 et 12 : les analyses
    tendance = ana["tendance_2030"].sort_values("projection_2030")
    barres(tendance["region"], tendance["projection_2030"],
           "A1.a prolongé jusqu'en 2030 si la tendance continue (%)", "11_projection_2030",
           [BLEU if r == "Maroc" else GRIS for r in tendance["region"]])
    groupes = ana["groupes_provinces"]
    for numero, couleur in ((1, BLEU), (2, ROUGE)):
        g = groupes[groupes["groupe"] == numero]
        plt.scatter(g["a1a_nombre"], g["a1b_superficie"], color=couleur, s=55,
                    edgecolor="white", label=f"Groupe {numero} ({len(g)} provinces)")
    plt.xlabel("A1.a : part en nombre (%)")
    plt.ylabel("A1.b : part en superficie (%)")
    plt.title("Deux profils de provinces en 2025 (k-means)")
    plt.legend(loc="upper left")
    enregistrer("12_groupes_provinces")
    print(f"  {len(list(GRAPHES.glob('*.png')))} graphiques dans resultats/graphiques")


if __name__ == "__main__":
    main()
