"""Étape 1 — BRONZE : lire tous les fichiers reçus et les empiler, sans corriger les valeurs."""
import pandas as pd

from config import BRONZE, CONTRATS, RAW, RESULTATS, SYNONYMES, sans_accents


def lire_csv(chemin):
    """Lit un CSV en essayant deux encodages, et devine le séparateur ( ; ou , )."""
    for encodage in ("utf-8", "cp1252"):
        try:
            premiere_ligne = chemin.read_text(encoding=encodage).split("\n")[0]
            break
        except UnicodeDecodeError:
            continue                        # mauvais encodage : on essaie le suivant
    separateur = ";" if ";" in premiere_ligne else ","
    return pd.read_csv(chemin, sep=separateur, encoding=encodage, dtype=str)


def lire_fichier(chemin, nom):
    """Renvoie {nom : tableau}. Un Excel à plusieurs feuilles donne plusieurs tableaux."""
    if chemin.suffix == ".csv":
        return {nom: lire_csv(chemin)}
    feuilles = pd.read_excel(chemin, sheet_name=None, dtype=str)
    if len(feuilles) == 1:
        return {nom: list(feuilles.values())[0]}
    return {f"{nom}#{feuille}": tableau for feuille, tableau in feuilles.items()}


def renommer_colonnes(tableau, type_fichier, nom, anomalies):
    """Règle R01 : les en-têtes doivent être ceux du contrat."""
    cles, mesures = CONTRATS[type_fichier]
    attendues = {sans_accents(c): c for c in cles + mesures}
    nouveaux_noms = {}
    for colonne in tableau.columns:
        court = sans_accents(colonne)
        officiel = attendues.get(court) or SYNONYMES.get(court)
        if officiel is None:
            raise ValueError(f"{nom} : colonne inconnue « {colonne} », fichier refusé")
        if officiel != colonne:
            anomalies.append({"fichier": nom, "regle": "R01", "gravite": "CORRIGE",
                              "colonne": colonne, "valeur": colonne,
                              "message": f"En-tête renommé en {officiel}"})
        nouveaux_noms[colonne] = officiel
    return tableau.rename(columns=nouveaux_noms)[cles + mesures]


def main():
    manifeste = pd.read_csv(RAW / "manifeste_livraisons.csv")
    lots, anomalies, piles = [], [], {}
    for livraison in manifeste.itertuples():
        for nom, tableau in lire_fichier(RAW / livraison.fichier, livraison.fichier).items():
            tableau = renommer_colonnes(tableau, livraison.type_fichier, nom, anomalies)
            lot = f"LOT-{len(lots) + 1:03d}"
            lots.append({"lot_id": lot, "fichier": nom, "source": livraison.source,
                         "type_fichier": livraison.type_fichier,
                         "date_reception": livraison.date_reception,
                         "echeance": livraison.echeance, "lignes_recues": len(tableau)})
            # trois colonnes pour pouvoir toujours revenir au fichier d'origine
            tableau.insert(0, "lot", lot)
            tableau.insert(1, "fichier", nom)
            tableau.insert(2, "ligne", range(2, len(tableau) + 2))   # ligne 1 = en-têtes
            piles.setdefault(livraison.type_fichier, []).append(tableau)

    for type_fichier, tableaux in piles.items():
        bronze = pd.concat(tableaux, ignore_index=True)
        bronze.to_parquet(BRONZE / f"{type_fichier}.parquet", index=False)
        print(f"  bronze  {type_fichier:<18} {len(bronze):>7} lignes")
    pd.DataFrame(lots).to_csv(RESULTATS / "lots.csv", index=False)
    pd.DataFrame(anomalies).to_csv(RESULTATS / "anomalies_entetes.csv", index=False)
    print(f"  {len(lots)} lots lus, {len(anomalies)} en-têtes renommés")


if __name__ == "__main__":
    main()
