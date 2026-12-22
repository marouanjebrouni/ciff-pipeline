# Femmes et foncier au Maroc : du fichier reçu au tableau de bord

[![Pipeline CIFF](https://github.com/marouanjebrouni/ciff-pipeline/actions/workflows/ciff.yml/badge.svg)](https://github.com/marouanjebrouni/ciff-pipeline/actions)
![Python](https://img.shields.io/badge/Python-3.13-2C7FB0) ![SQL](https://img.shields.io/badge/SQL-SQLite%20%7C%20PostgreSQL-2C7FB0) ![Power BI](https://img.shields.io/badge/Power%20BI-37%20mesures%20DAX-B8860B) ![Docker](https://img.shields.io/badge/Docker-Compose-2C7FB0) ![Airflow](https://img.shields.io/badge/Airflow-3-C0313A)

Une chaîne de données complète, de bout en bout : 25 fichiers Excel et CSV de cinq institutions sont lus, contrôlés, rangés dans une base SQL en étoile, puis transformés en 11 indicateurs sur l'accès des femmes au foncier. **[Voir le site](https://marouanjebrouni.github.io/ciff-pipeline/)**

![Le rapport dans Power BI Desktop](powerbi/captures/0_power_bi_desktop.png)

## Le problème

Le Centre d'Inclusion des Femmes au Foncier (CIFF) reçoit des fichiers de plusieurs institutions, chacune avec son format et ses erreurs. J'ai étudié sa plateforme pendant mon stage de 2024 au Pôle Digital. Ce projet personnel automatise ce que l'analyste fait à la main : contrôler, corriger, calculer, publier.

## Le résultat

**Sans contrôle qualité, l'indicateur est faux.** La part des femmes en superficie va de 53 % à 3 % selon les années, à cause de quelques surfaces saisies en m² au lieu d'hectares. Avec le pipeline, elle va de 9,4 % à 12,1 %, à moins de 0,1 point de la valeur exacte.

![Effet du contrôle qualité](resultats/graphiques/03_impact_du_controle.png)

| | |
|---|---|
| ![Carte des régions](resultats/graphiques/05_a1_regions.png) | ![Profils des provinces](resultats/graphiques/12_groupes_provinces.png) |
| ![Rappel et précision](resultats/graphiques/13_rappel_precision.png) | ![Projection 2030](resultats/graphiques/11_projection_2030.png) |

## Comment ça marche

| Étape | Ce qui se passe | Fichier |
|---|---|---|
| 1. Bronze | lire les 25 fichiers sans rien modifier | `src/etape1_bronze.py` |
| 2. Qualité | 14 règles, un journal de chaque anomalie | `src/etape2_qualite.py` |
| 3. Silver | garder, isoler, noter chaque livraison | `src/etape3_silver.py` |
| 4. Gold | base en étoile : 14 dimensions, 5 tables de faits, 13 vues | `src/etape4_gold.py`, `sql/` |
| 5. Indicateurs | 11 indicateurs calculés en SQL | `src/etape5_indicateurs.py` |
| 6. Analyses | k-means et ACP, tendance 2030, test de Wilcoxon | `src/etape6_analyses.py` |
| 7. Graphiques | 16 images | `src/etape7_graphiques.py` |
| 8. Site | tableau de bord web interactif | `src/etape8_site.py` |

**Automatisation.** À chaque envoi, GitHub Actions relance le pipeline et les 18 tests, remplit une base PostgreSQL en ligne (Neon), publie le site et construit l'image Docker. Airflow planifie la même chaîne chaque mois.

## Le tableau de bord Power BI

| Territoires | Analyses |
|---|---|
| ![Territoires](powerbi/captures/2_territoires.png) | ![Analyses](powerbi/captures/4_analyses.png) |
| **Droits et gouvernance** | **Qualité des fichiers** |
| ![Droits et gouvernance](powerbi/captures/3_droits_gouvernance.png) | ![Qualité des fichiers](powerbi/captures/5_qualite.png) |

5 pages, 22 tables, 31 relations, 37 mesures DAX. Pour l'ouvrir : `powerbi/CIFF.pbix`, ou `powerbi/CIFF.pbip` (version texte, suivie par Git). Si le fichier Excel n'est pas trouvé, corriger le paramètre `Dossier` (Transformer les données > Modifier les paramètres).

## Lancer le projet

Avec Python 3.13 :

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python run_pipeline.py
    python -m pytest -q

Avec Docker, puis avec PostgreSQL et Airflow (copier d'abord `.env.exemple` en `.env`) :

    docker build -t ciff .
    docker run --rm ciff
    docker compose up -d --build base airflow

## Données et limites

- Les fichiers d'entrée sont synthétiques, produits par `simulation/simuler_donnees.py`. Aucun chiffre ne vient des institutions citées. Cela permet de mesurer le contrôle qualité : on connaît les erreurs cachées et la valeur exacte.
- Le rappel de 100 % vient de types d'erreurs connus. Il serait plus bas sur de vraies données.
- La projection 2030 prolonge une droite sur sept points.

**Marouan Jebrouni**, ingénieur d'État agronome, IAV Hassan II, filière Data Science en Agriculture · [Portfolio](https://marouanjebrouni.github.io/)
