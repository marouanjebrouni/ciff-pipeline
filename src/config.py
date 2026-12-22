"""Réglages communs du projet : dossiers, listes officielles, contrat avec les parties prenantes.

Tous les autres fichiers lisent ces listes ici. Si une province change de nom, on la corrige
à UN seul endroit : c'est la « source unique de vérité » du projet.
"""
import os
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------- 1. les dossiers
RACINE = Path(__file__).resolve().parents[1]
RAW = RACINE / "data" / "1_raw"          # fichiers reçus : on n'y touche jamais
BRONZE = RACINE / "data" / "2_bronze"    # les mêmes données, lues et empilées
SILVER = RACINE / "data" / "3_silver"    # les données contrôlées et corrigées
GOLD = RACINE / "data" / "4_gold"        # la base de données
VERITE = RACINE / "data" / "0_verite"    # le corrigé de la simulation (pour l'évaluation)
RESULTATS = RACINE / "resultats"
GRAPHES = RESULTATS / "graphiques"
POWERBI = RACINE / "powerbi"
SQL = RACINE / "sql"

for dossier in (BRONZE, SILVER, GOLD, RESULTATS, GRAPHES, POWERBI):
    dossier.mkdir(parents=True, exist_ok=True)

# Adresse de la base : SQLite par défaut, PostgreSQL si la variable DATABASE_URL existe
URL_BASE = os.environ.get("DATABASE_URL") or f"sqlite:///{GOLD / 'ciff.db'}"

# ---------------------------------------------------------------- 2. les listes officielles
ANNEES = list(range(2019, 2026))
SEXES = ["Femme", "Homme"]

# code : (nom de la région, ses provinces)
REGIONS = {
    "01": ("Tanger-Tétouan-Al Hoceïma", ["Tanger-Assilah", "M'diq-Fnideq", "Tétouan", "Fahs-Anjra",
                                         "Larache", "Al Hoceïma", "Chefchaouen", "Ouezzane"]),
    "02": ("L'Oriental", ["Oujda-Angad", "Nador", "Driouch", "Jerada", "Berkane", "Taourirt",
                          "Guercif", "Figuig"]),
    "03": ("Fès-Meknès", ["Fès", "Meknès", "El Hajeb", "Ifrane", "Moulay Yacoub", "Sefrou",
                          "Boulemane", "Taounate", "Taza"]),
    "04": ("Rabat-Salé-Kénitra", ["Rabat", "Salé", "Skhirate-Témara", "Kénitra", "Khémisset",
                                  "Sidi Kacem", "Sidi Slimane"]),
    "05": ("Béni Mellal-Khénifra", ["Béni Mellal", "Azilal", "Fquih Ben Salah", "Khénifra",
                                      "Khouribga"]),
    "06": ("Casablanca-Settat", ["Casablanca", "Mohammedia", "El Jadida", "Nouaceur", "Médiouna",
                                 "Benslimane", "Berrechid", "Settat", "Sidi Bennour"]),
    "07": ("Marrakech-Safi", ["Marrakech", "Chichaoua", "Al Haouz", "El Kelâa des Sraghna",
                              "Essaouira",
                              "Rehamna", "Safi", "Youssoufia"]),
    "08": ("Drâa-Tafilalet", ["Errachidia", "Ouarzazate", "Midelt", "Tinghir", "Zagora"]),
    "09": ("Souss-Massa", ["Agadir Ida-Outanane", "Inezgane-Aït Melloul", "Chtouka-Aït Baha",
                           "Taroudannt", "Tiznit", "Tata"]),
    "10": ("Guelmim-Oued Noun", ["Guelmim", "Assa-Zag", "Tan-Tan", "Sidi Ifni"]),
    "11": ("Laâyoune-Sakia El Hamra", ["Laâyoune", "Boujdour", "Tarfaya", "Es-Semara"]),
    "12": ("Dakhla-Oued Ed-Dahab", ["Oued Ed-Dahab", "Aousserd"]),
}

REGION_NOMS = [nom for nom, _ in REGIONS.values()]
REGION_DE = {prov: nom for nom, provinces in REGIONS.values() for prov in provinces}

REGION_ABR = {
    "Tanger-Tétouan-Al Hoceïma": "TTA", "L'Oriental": "ORI", "Fès-Meknès": "FM",
    "Rabat-Salé-Kénitra": "RSK", "Béni Mellal-Khénifra": "BMK", "Casablanca-Settat": "CS",
    "Marrakech-Safi": "MS", "Drâa-Tafilalet": "DT", "Souss-Massa": "SM",
    "Guelmim-Oued Noun": "GON", "Laâyoune-Sakia El Hamra": "LSH", "Dakhla-Oued Ed-Dahab": "DOD",
}

VOCATIONS = ["Habitation", "Commerciale", "Industrielle", "Agricole en Bour",
             "Agricole en irrigué", "Terres non cultivables"]
STATUTS = ["Propriété privée (Melk)", "Terres des Collectivités Ethniques (TCE)", "Guich",
           "Foncier public de l'État"]
MILIEUX = ["Urbain", "Rural"]
REGIMES = ["Immatriculé", "En cours d'immatriculation", "Non immatriculé"]
TRANCHES_AGE = ["0-14 ans", "15-29 ans", "30-44 ans", "45-59 ans", "60 ans et +"]
MODES_EXPLOITATION = ["Directe", "Indirecte"]
NATURES_DROIT = ["Propriété privée (Melk)", "Succession", "Jouissance des TCE",
                 "Melkisation des TCE", "Autre"]
MODES_REVENDICATION = ["Recours judiciaire", "Opposition à l'immatriculation",
                       "Recours aux instances de tutelle des TCE"]
INSTANCES = ["Conseil régional", "Conseil provincial", "Conseil communal",
             "Assemblée des Nouabs", "Conseil de tutelle", "CRUI"]

# pour chaque colonne de texte : la liste des valeurs autorisées
VALEURS_AUTORISEES = {
    "Région": REGION_NOMS, "Province": list(REGION_DE), "Vocation": VOCATIONS,
    "Statut_Foncier_Origine": STATUTS, "Localisation": MILIEUX,
    "Régime_Juridique": REGIMES, "Tranches_Age": TRANCHES_AGE,
    "Mode_Exploitation": MODES_EXPLOITATION, "Nature_Droit": NATURES_DROIT,
    "Mode_Revendication": MODES_REVENDICATION, "Instance": INSTANCES,
}

# ---------------------------------------------------------------- 3. le contrat avec les PP
SOURCES = {
    "ANCFCC": "Agence Nationale de la Conservation Foncière, du Cadastre et de la Cartographie",
    "DGI": "Direction Générale des Impôts (MEF)",
    "DSS": "Direction de la Stratégie et des Statistiques (MAPMDREF)",
    "MJ": "Ministère de la Justice",
    "MI-DAR": "Ministère de l'Intérieur – Direction des Affaires Rurales",
}

# pour chaque type de fichier : (colonnes qui identifient la ligne, colonnes de chiffres)
CONTRATS = {
    "A1_propriete": (
        ["Année", "Région", "Province", "Sexe", "Vocation", "Statut_Foncier_Origine",
         "Localisation", "Régime_Juridique"],
        ["Nbre_Propriétés", "Superficie", "Valeur_Propriétés", "Nbre_Expl_Directe",
         "Nbre_Hypothèque"]),
    "A1_age": (
        ["Année", "Région", "Province", "Sexe", "Tranches_Age"],
        ["Nbre_Propriétés", "Superficie", "Valeur_Propriétés"]),
    "A2_exploitation": (
        ["Année", "Région", "Province", "Sexe", "Vocation", "Mode_Exploitation"],
        ["Nbre_Exploitations", "Superficie_Exploitée"]),
    "A4_revendication": (
        ["Année", "Région", "Sexe", "Nature_Droit", "Mode_Revendication"],
        ["Nbre_Cas", "Superficie_Revendiquée", "Nbre_Cas_Résolus"]),
    "G1_instances": (
        ["Année", "Région", "Instance", "Sexe"],
        ["Nbre_Membres"]),
}

# en-têtes rencontrés dans les fichiers (sans accents, en minuscules) -> en-tête du contrat
SYNONYMES = {
    "annee": "Année", "region": "Région", "province": "Province", "sexe": "Sexe",
    "vocation": "Vocation", "statut_foncier": "Statut_Foncier_Origine",
    "milieu": "Localisation", "regime": "Régime_Juridique",
    "nb_proprietes": "Nbre_Propriétés", "nombre de proprietes": "Nbre_Propriétés",
    "superficie_ha": "Superficie", "valeur_mad": "Valeur_Propriétés",
    "nb_expl_directe": "Nbre_Expl_Directe", "nb_hypotheque": "Nbre_Hypothèque",
}

# écritures du sexe rencontrées dans les fichiers
CODES_SEXE = {"femme": "Femme", "f": "Femme", "feminin": "Femme", "2": "Femme",
              "homme": "Homme", "h": "Homme", "m": "Homme", "masculin": "Homme", "1": "Homme"}

# autres noms déjà rencontrés -> nom officiel
AUTRES_NOMS = {
    "casa-settat": "Casablanca-Settat", "habitat": "Habitation",
    "commercial": "Commerciale", "industriel": "Industrielle",
    "terres incultes": "Terres non cultivables",
}


# ---------------------------------------------------------------- 4. deux petites fonctions
def sans_accents(texte):
    """'Fès-Meknès ' devient 'fes-meknes'."""
    decompose = unicodedata.normalize("NFKD", str(texte))
    return "".join(c for c in decompose if not unicodedata.combining(c)).lower().strip()


def cle(texte):
    """Garde seulement les lettres et les chiffres : 'Fès - Meknès' devient 'fesmeknes'."""
    return "".join(c for c in sans_accents(texte) if c.isalnum())
