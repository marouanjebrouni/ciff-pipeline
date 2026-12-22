"""Étape 8 — SITE : un tableau de bord interactif dans une seule page web (site/index.html)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import RACINE, RESULTATS
from etape7_graphiques import CASES, tableau_des_notes

ROUGE, BLEU, OCRE, GRIS = "#C0313A", "#2C7FB0", "#B8860B", "#B9BEC5"

PAGE = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Femmes et foncier : tableau de bord (données simulées)</title>
<style>
  body {{ margin: 0; background: #F4F5F7; color: #22262B; font: 16px/1.5 "Segoe UI", sans-serif; }}
  header {{ background: #7E1D25; color: white; padding: 28px 5vw; }}
  h1 {{ margin: 0 0 6px; font-size: 28px; }}
  main {{ display: grid; gap: 18px; padding: 22px 5vw 40px;
         grid-template-columns: repeat(auto-fit, minmax(min(100%, 460px), 1fr)); }}
  .cartes {{ grid-column: 1 / -1; display: grid; gap: 14px;
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); }}
  .carte, .bloc {{ background: white; border-radius: 10px; padding: 16px 18px; min-width: 0; }}
  .carte b {{ display: block; font-size: 32px; line-height: 1.2; }}
  .carte small {{ color: #5A626B; }}
</style>
</head>
<body>
<header>
  <h1>Accès des femmes au foncier au Maroc</h1>
  Prototype de Marouan Jebrouni, sur données simulées
</header>
<main>
  <section class="cartes">{cartes}</section>
  {blocs}
</main>
</body>
</html>"""


def carte(titre, serie, annees):
    """Un grand chiffre : la valeur de 2025 et son évolution depuis 2019."""
    evolution = serie.iloc[-1] - serie.iloc[0]
    valeur = f"{serie.iloc[-1]:.1f}".replace(".", ",")
    ecart = f"{evolution:+.1f}".replace(".", ",")
    return (f'<div class="carte">{titre}<b>{valeur} %</b>'
            f"<small>{ecart} points depuis {annees.iloc[0]}</small></div>")


def habiller(figure, titre):
    figure.update_layout(title=titre, template="plotly_white", height=430, legend_title=None,
                         margin=dict(l=10, r=20, t=60, b=10), xaxis_title=None, yaxis_title=None,
                         legend=dict(orientation="h", y=-0.12), font_family="Segoe UI, sans-serif")
    return figure


def courbes(synthese, noms, titre):
    t = synthese.rename(columns=noms).melt("annee", list(noms.values()), "indicateur", "part")
    figure = px.line(t, x="annee", y="part", color="indicateur", markers=True,
                     color_discrete_sequence=[ROUGE, BLEU, OCRE])
    figure.update_yaxes(rangemode="tozero", ticksuffix=" %")
    return habiller(figure, titre)


def commencer_en_2025(figure):
    """La page s'ouvre sur la dernière année ; le curseur permet de remonter le temps."""
    figure.update(data=figure.frames[-1].data)
    figure.layout.sliders[0].active = len(figure.frames) - 1
    return figure


def barres_par_annee(t, categorie, valeur, titre):
    """Barres horizontales avec un curseur pour choisir l'année."""
    ordre = t[t["annee"] == t["annee"].max()].sort_values(valeur)[categorie].tolist()
    figure = px.bar(t, x=valeur, y=categorie, animation_frame="annee", orientation="h",
                    category_orders={categorie: ordre[::-1]}, color_discrete_sequence=[ROUGE], labels={"annee": "Année"},
                    range_x=[0, t[valeur].max() * 1.1])
    figure.update_xaxes(ticksuffix=" %")
    habiller(figure, titre).update_layout(height=520)
    return commencer_en_2025(figure)


def carte_en_cases(t):
    """Une case par région, à peu près à sa place sur la carte, avec un curseur par année."""
    t = t.assign(x=t["abr"].map(lambda a: CASES[a][1]), y=t["abr"].map(lambda a: -CASES[a][0]),
                 texte="<b>" + t["abr"] + "</b><br>" + t["a1a_nombre"].map("{:.1f} %".format))
    figure = px.scatter(t, x="x", y="y", text="texte", color="a1a_nombre", animation_frame="annee",
                        hover_name="region", color_continuous_scale=["#E3868C", "#7E1D25"],
                        range_color=[12, 30],
                        range_x=[-0.6, 3.6], range_y=[-6.6, 0.6], labels={"annee": "Année"})
    for dessin in list(figure.data) + [f.data[0] for f in figure.frames]:
        dessin.update(marker=dict(symbol="square", size=58), textfont_color="white",
                      hovertemplate="%{hovertext}")
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    habiller(figure, "La carte des régions (A1.a)").update_layout(height=640,
                                                                  coloraxis_showscale=False)
    return commencer_en_2025(figure)


def deux_points(noms, valeurs, titre, unite, hauteur=520):
    """Deux points par ligne : l'écart se voit tout de suite."""
    figure = go.Figure()
    for (texte, serie), couleur in zip(valeurs.items(), (ROUGE, BLEU)):
        figure.add_scatter(x=serie, y=noms, mode="markers", name=texte,
                           marker=dict(color=couleur, size=11))
    figure.update_xaxes(ticksuffix=unite)
    return habiller(figure, titre).update_layout(height=hauteur)


def pyramide(t):
    """L'âge des propriétaires : femmes à gauche, hommes à droite."""
    figure = go.Figure()
    for nom, colonne, sens, couleur in (("Femmes", "nb_femmes", -1, ROUGE),
                                        ("Hommes", "nb_hommes", 1, BLEU)):
        part = 100 * t[colonne] / t[colonne].sum()
        figure.add_bar(x=sens * part, y=t["tranche"], orientation="h", name=nom,
                       marker_color=couleur, text=part.map("{:.0f} %".format),
                       hovertemplate="%{y} : %{text}")
    figure.update_xaxes(visible=False)
    return habiller(figure, "Âge des propriétaires en 2025").update_layout(barmode="relative")


def classement(t):
    """Les 75 provinces, de la plus forte à la plus faible part de femmes."""
    t = t.sort_values("a1a_nombre", ascending=False)
    figure = go.Figure(go.Table(
        header=dict(values=["Rang", "Province", "Région", "Nombre", "Superficie", "Valeur"],
                    fill_color="#7E1D25", font_color="white", align="left", height=30),
        cells=dict(values=[list(range(1, len(t) + 1)), t["province"], t["region"]]
                   + [t[c].map("{:.1f} %".format) for c in
                      ("a1a_nombre", "a1b_superficie", "a1c_valeur")], align="left", height=26),
        columnwidth=[0.5, 1.6, 1.9, 0.9, 1, 0.8]))
    return habiller(figure, "Les 75 provinces en 2025").update_layout(height=520)


def main():
    ind = {nom.replace("feuille ", ""): t for nom, t in
           pd.read_excel(RESULTATS / "indicateurs.xlsx", sheet_name=None).items()}
    s = ind["Synthese"]
    criteres = ind["A1_critere"][ind["A1_critere"]["annee"] == 2025].iloc[::-1]
    droits = ind["A4_region"][ind["A4_region"]["annee"] == 2025].sort_values("a4c_resolution")
    notes = tableau_des_notes(pd.read_csv(RESULTATS / "lots_notes.csv"))
    cartes = "".join(carte(titre, s[colonne], s["annee"]) for titre, colonne in (
        ("A1.a Propriétés, en nombre", "a1a_nombre"),
        ("A1.b Propriétés, en superficie", "a1b_superficie"),
        ("A2.a Exploitations", "a2a_nombre"),
        ("A4.a Revendications", "a4a_cas"),
        ("G1.1 Membres des instances", "g11_presence")))
    figures = [
        courbes(s, {"a1a_nombre": "A1.a nombre", "a1c_valeur": "A1.c valeur",
                    "a1b_superficie": "A1.b superficie"}, "Part des femmes dans les propriétés"),
        courbes(s, {"a3a_directe": "A3.a exploitées directement",
                    "a4c_resolution": "A4.c revendications résolues"},
                "Exercice et défense des droits"),
        carte_en_cases(ind["A1_region"]),
        barres_par_annee(ind["A1_region"], "region", "a1a_nombre", "A1.a par région"),
        deux_points(criteres["modalite"], {"en nombre (A1.a)": criteres["a1a_nombre"],
                    "en superficie (A1.b)": criteres["a1b_superficie"]},
                    "Selon le type de foncier, en 2025", " %"),
        pyramide(ind["A1_age"][ind["A1_age"]["annee"] == 2025]),
        barres_par_annee(ind["G1_instance"], "instance", "g11_presence", "G1.1 par instance"),
        deux_points(droits["region"], {"Femmes": droits["a4c_resolution"],
                    "Hommes": droits["resolution_hommes"]},
                    "Revendications résolues en faveur du demandeur, en 2025", " %"),
        classement(ind["A1_province"][ind["A1_province"]["annee"] == 2025]),
        px.imshow(notes, color_continuous_scale="RdYlGn", zmin=0, zmax=100, text_auto=".0f",
                  aspect="auto"),
    ]
    habiller(figures[-1], "Note de chaque fichier reçu (sur 100)")
    figures[-1].update_layout(coloraxis_showscale=False)
    blocs = ""
    for numero, figure in enumerate(figures):
        # le programme Plotly n'est chargé qu'une fois, avec le premier graphique
        code = figure.to_html(full_html=False, include_plotlyjs="cdn" if numero == 0 else False,
                              auto_play=False, config={"displayModeBar": False})
        blocs += f'<section class="bloc">{code}</section>\n'
    dossier = RACINE / "site"
    dossier.mkdir(exist_ok=True)
    (dossier / "index.html").write_text(PAGE.format(cartes=cartes, blocs=blocs), encoding="utf-8")
    print("  site/index.html créé")


if __name__ == "__main__":
    main()
