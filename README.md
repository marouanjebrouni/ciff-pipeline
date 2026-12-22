# Pipeline de données CIFF : femmes et foncier au Maroc

[![Pipeline CIFF](https://github.com/marouanjebrouni/ciff-pipeline/actions/workflows/ciff.yml/badge.svg)](https://github.com/marouanjebrouni/ciff-pipeline/actions)

**[Voir le site](https://marouanjebrouni.github.io/ciff-pipeline/)**, publié automatiquement par GitHub Actions.

> **Toutes les données de ce dépôt sont simulées.** Elles sont fabriquées par `simulation/simuler_donnees.py`.
> Aucun chiffre ne vient de l'ANCFCC, de la DGI, de la DSS, du ministère de la Justice ou du ministère de l'Intérieur.
> Ce projet n'est pas un produit officiel du CIFF ni du Pôle Digital. Il montre une méthode.

Projet d'apprentissage de Marouan Jebrouni, inspiré de la plateforme du Centre d'Inclusion des Femmes au Foncier étudiée pendant un stage en 2024. Code préparé avec l'aide d'une IA (Claude).

## Ce que fait le projet

25 fichiers de cinq institutions (Excel et CSV, avec des erreurs réalistes) deviennent 11 indicateurs sur l'accès des femmes au foncier.

| Couche | Contenu | Programme |
|---|---|---|
| `data/1_raw` | fichiers reçus, jamais modifiés | |
| `data/2_bronze` | fichiers lus et empilés, avec leur trace | `src/etape1_bronze.py` |
| contrôle | 14 règles, 4 gravités, un journal | `src/etape2_qualite.py` |
| `data/3_silver` | données propres, notes des livraisons, fiches de retour | `src/etape3_silver.py` |
| `data/4_gold` | base en étoile : 14 dimensions, 5 tables de faits, 13 vues | `src/etape4_gold.py`, `sql/` |
| `resultats`, `powerbi`, `site` | indicateurs, analyses, graphiques, tableau de bord | `src/etape5` à `etape8` |

## Résultat principal (données simulées)

Sans contrôle qualité, la part des femmes en superficie (A1.b) passe de 52,6 % en 2019 à 2,9 % en 2025, ce qui n'a pas de sens. Avec le contrôle, elle va de 9,4 % à 12,1 %, à moins de 0,1 point de la vérité connue de la simulation.

![Effet du contrôle qualité](resultats/graphiques/03_impact_du_controle.png)

## Tableau de bord Power BI (données simulées)

![Le rapport dans Power BI Desktop](powerbi/captures/0_power_bi_desktop.png)

| Territoires | Droits et gouvernance | Qualité des fichiers |
|---|---|---|
| ![Territoires](powerbi/captures/2_territoires.png) | ![Droits et gouvernance](powerbi/captures/3_droits_gouvernance.png) | ![Qualité des fichiers](powerbi/captures/4_qualite.png) |

Modèle en étoile de 19 tables, 31 relations, 28 mesures DAX, 4 pages. Pour l'ouvrir : `powerbi/CIFF.pbix` (données incluses), ou `powerbi/CIFF.pbip` (version texte, suivie par Git) puis **Actualiser**. Si le fichier Excel n'est pas trouvé, corriger le paramètre `Dossier` (Transformer les données > Modifier les paramètres).

## Lancer le projet

Python 3.13 :

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python run_pipeline.py
    python -m pytest -q

Avec Docker :

    docker build -t ciff .
    docker run --rm ciff

Avec PostgreSQL et Airflow (copier d'abord `.env.exemple` en `.env`) :

    docker compose up -d --build
    docker compose up -d --build base airflow

## Limites

- Les règles ont été écrites en connaissant les types d'erreurs cachées : le rappel de 100 % serait plus bas sur de vraies données.
- Les effets (milieu, vocation, statut) sont des hypothèses du simulateur, pas des résultats.
- La projection 2030 prolonge une droite sur sept points.
