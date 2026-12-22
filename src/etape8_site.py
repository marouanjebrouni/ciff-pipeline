"""Étape 8 — SITE : un tableau de bord interactif dans une seule page web (site/index.html)."""
import pandas as pd
import plotly.express as px

from config import RACINE, RESULTATS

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
  Prototype de Marouan Jebrouni. Toutes les données sont simulées :
  elles montrent la méthode, pas la situation réelle.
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


def barres_par_annee(t, categorie, valeur, titre):
    """Barres horizontales avec un curseur pour choisir l'année."""
    ordre = t[t["annee"] == t["annee"].max()].sort_values(valeur)[categorie].tolist()
    figure = px.bar(t, x=valeur, y=categorie, animation_frame="annee", orientation="h",
                    category_orders={categorie: ordre[::-1]}, color_discrete_sequence=[ROUGE], labels={"annee": "Année"},
                    range_x=[0, t[valeur].max() * 1.1])
    figure.update_xaxes(ticksuffix=" %")
    habiller(figure, titre).update_layout(height=520)
    return figure


def main():
    ind = {nom.replace("feuille ", ""): t for nom, t in
           pd.read_excel(RESULTATS / "indicateurs.xlsx", sheet_name=None).items()}
    s = ind["Synthese"]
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
        barres_par_annee(ind["A1_region"], "region", "a1a_nombre", "A1.a par région"),
        barres_par_annee(ind["G1_instance"], "instance", "g11_presence", "G1.1 par instance"),
    ]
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
