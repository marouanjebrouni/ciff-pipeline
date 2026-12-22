"""Ton correcteur automatique : compare ton travail aux résultats attendus.

    python verifier.py 5        vérifie la tâche 5
    python verifier.py          vérifie tout ce qui est déjà fait
"""
import sqlite3
import sys
from pathlib import Path

RACINE = Path(__file__).parent
BASE = RACINE / "data" / "4_gold" / "ciff.db"
bilan = {"OK": 0, "NON": 0}


def controle(phrase, obtenu, attendu):
    """Affiche OK ou NON pour une vérification."""
    if isinstance(attendu, float):
        juste = obtenu is not None and abs(obtenu - attendu) < 0.006
    else:
        juste = obtenu == attendu
    bilan["OK" if juste else "NON"] += 1
    detail = f"{obtenu}" if juste else f"tu as {obtenu}, il faut {attendu}"
    print(f"  {'OK ' if juste else 'NON'}  {phrase} : {detail}")


def lire(chemin, **options):
    import pandas as pd
    lecteur = {".parquet": pd.read_parquet, ".csv": pd.read_csv, ".xlsx": pd.read_excel}
    return lecteur[chemin.suffix](chemin, **options)


def sql(requete):
    connexion = sqlite3.connect(BASE)
    resultat = connexion.execute(requete).fetchone()
    connexion.close()
    return resultat[0]


# ---------------------------------------------------------------- une fonction par tâche
def tache_1():
    controle("version de Python", ".".join(map(str, sys.version_info[:2])), "3.13")


def tache_2():
    from importlib.metadata import version
    controle("tu es dans l'environnement .venv", sys.prefix != sys.base_prefix, True)
    for nom, attendu in (("pandas", "3.0.5"), ("SQLAlchemy", "2.1.10"), ("scikit-learn", "1.9.1")):
        controle(f"bibliothèque {nom}", version(nom), attendu)
    fichiers = [f for f in (RACINE / "data" / "1_raw").rglob("*") if f.suffix in (".csv", ".xlsx")]
    controle("fichiers dans data/1_raw", len(fichiers), 25)


def tache_4():
    sys.path.insert(0, str(RACINE / "src"))
    import config
    controle("régions", len(config.REGIONS), 12)
    controle("provinces", len(config.REGION_DE), 75)
    controle("cle(' Fès - Meknès ')", config.cle(" Fès - Meknès "), "fesmeknes")


def tache_5():
    attendus = {"A1_propriete": 80964, "A1_age": 5265, "A2_exploitation": 4209,
                "A4_revendication": 1522, "G1_instances": 1020}
    for nom, lignes in attendus.items():
        controle(f"bronze {nom}", len(lire(RACINE / f"data/2_bronze/{nom}.parquet")), lignes)
    controle("lots", len(lire(RACINE / "resultats/lots.csv")), 30)


def regles(attendus):
    journal = lire(RACINE / "resultats/journal_anomalies.csv", low_memory=False)
    compte = journal["regle"].value_counts()
    for regle, nombre in attendus.items():
        controle(f"anomalies {regle}", int(compte.get(regle, 0)), nombre)


def tache_6():
    regles({"R01": 92, "R02": 71, "R03": 213, "R04": 23512})


def tache_7():
    regles({"R05": 59, "R06": 316, "R07": 71, "R08": 114})


def tache_8():
    regles({"R09": 217, "R10": 111, "R11": 303, "R12": 206, "R13": 350, "R14": 222})


def tache_9():
    controle("silver A1", len(lire(RACINE / "data/3_silver/A1_propriete.parquet")), 80429)
    controle("quarantaine", len(lire(RACINE / "resultats/quarantaine.csv", low_memory=False)), 246)
    notes = lire(RACINE / "resultats/lots_notes.csv").set_index("lot_id")["score_qualite"]
    controle("note du lot LOT-008 (DGI 2021)", float(notes["LOT-008"]), 8.0)


def tache_11():
    for table, lignes in (("dim_province", 75), ("fact_propriete", 80429), ("fact_age", 5222),
                          ("fact_exploitation", 4172), ("fact_revendication", 1505),
                          ("fact_gouvernance", 1000)):
        controle(f"table {table}", sql(f"SELECT COUNT(*) FROM {table}"), lignes)


INDICATEURS_2025 = {
    "a1a_nombre": 25.92, "a1b_superficie": 12.09, "a1c_valeur": 21.67, "a2a_nombre": 9.44,
    "a2b_superficie": 5.89, "a3a_directe": 56.45, "a3a_quater_hypotheque": 3.28,
    "a4a_cas": 34.88, "a4b_superficie": 32.15, "a4c_resolution": 53.52, "g11_presence": 24.08}


def tache_13():
    controle("nombre de vues", sql("SELECT COUNT(*) FROM sqlite_master WHERE type = 'view'"), 13)
    for nom, valeur in INDICATEURS_2025.items():
        obtenu = round(sql(f"SELECT {nom} FROM v_synthese WHERE annee = 2025"), 2)
        controle(f"{nom} en 2025 (%)", obtenu, valeur)


def tache_14():
    import openpyxl
    for chemin, nombre in (("resultats/indicateurs.xlsx", 10), ("powerbi/modele_ciff.xlsx", 19)):
        classeur = openpyxl.load_workbook(RACINE / chemin, read_only=True)
        controle(f"feuilles de {chemin}", len(classeur.sheetnames), nombre)


def tache_15():
    rappel = lire(RACINE / "resultats/analyses.xlsx", sheet_name="rappel_controle")
    controle("types d'erreurs tous retrouvés", int((rappel["rappel_pct"] == 100).sum()), 14)
    impact = lire(RACINE / "resultats/analyses.xlsx", sheet_name="impact_controle").iloc[0]
    controle("A1.b 2019 sans contrôle (%)", float(impact["sans_controle"]), 52.64)
    controle("A1.b 2019 avec contrôle (%)", float(impact["avec_controle"]), 9.41)


def tache_16():
    controle("graphiques", len(list((RACINE / "resultats/graphiques").glob("*.png"))), 12)
    controle("site web", (RACINE / "site/index.html").exists(), True)


def main():
    taches = {int(nom.split("_")[1]): f for nom, f in globals().items() if nom.startswith("tache_")}
    choix = [int(n) for n in sys.argv[1:]] or sorted(taches)
    for numero in choix:
        if numero not in taches:
            print(f"Tâche {numero} : pas de contrôle automatique, compare avec le tutoriel.")
            continue
        print(f"Tâche {numero}")
        try:
            taches[numero]()
        except Exception as erreur:
            bilan["NON"] += 1
            print(f"  NON  pas encore fait, ou erreur : {type(erreur).__name__} : {erreur}")
    print(f"\n{bilan['OK']} contrôles réussis, {bilan['NON']} à revoir")


if __name__ == "__main__":
    main()
