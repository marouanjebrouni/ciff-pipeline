"""Étape 4 — GOLD : créer la base de données en étoile, la remplir, puis créer les vues."""
import pandas as pd
from sqlalchemy import create_engine, text

import config as c

# ---------------------------------------------------------------- tables de description
LISTES = {
    "sexe": c.SEXES, "vocation": c.VOCATIONS, "statut": c.STATUTS, "milieu": c.MILIEUX,
    "regime": c.REGIMES, "tranche": c.TRANCHES_AGE, "mode": c.MODES_EXPLOITATION,
    "nature": c.NATURES_DROIT, "recours": c.MODES_REVENDICATION, "instance": c.INSTANCES,
}

# colonne du fichier -> nom de la dimension
CLES = {
    "Année": "annee", "Région": "region", "Province": "province", "Sexe": "sexe",
    "Vocation": "vocation", "Statut_Foncier_Origine": "statut", "Localisation": "milieu",
    "Régime_Juridique": "regime", "Tranches_Age": "tranche", "Mode_Exploitation": "mode",
    "Nature_Droit": "nature", "Mode_Revendication": "recours", "Instance": "instance",
}

# type de fichier -> (table de faits, {colonne du fichier : colonne de la table})
FAITS = {
    "A1_propriete": ("fact_propriete", {
        "Nbre_Propriétés": "nb_proprietes", "Superficie": "superficie_ha",
        "Valeur_Propriétés": "valeur_mad", "Nbre_Expl_Directe": "nb_expl_directe",
        "Nbre_Hypothèque": "nb_hypotheque"}),
    "A1_age": ("fact_age", {
        "Nbre_Propriétés": "nb_proprietes", "Superficie": "superficie_ha",
        "Valeur_Propriétés": "valeur_mad"}),
    "A2_exploitation": ("fact_exploitation", {
        "Nbre_Exploitations": "nb_exploitations", "Superficie_Exploitée": "superficie_ha"}),
    "A4_revendication": ("fact_revendication", {
        "Nbre_Cas": "nb_cas", "Superficie_Revendiquée": "superficie_ha",
        "Nbre_Cas_Résolus": "nb_resolus"}),
    "G1_instances": ("fact_gouvernance", {"Nbre_Membres": "nb_membres"}),
}


def executer_script(base, nom_fichier):
    """Exécute un fichier .sql, instruction par instruction."""
    script = (c.SQL / nom_fichier).read_text(encoding="utf-8")
    sans_commentaires = "\n".join(ligne.split("--")[0] for ligne in script.splitlines())
    for instruction in sans_commentaires.split(";"):
        if instruction.strip():
            base.execute(text(instruction))


def vider(base):
    """Supprime les anciennes vues et tables, pour pouvoir relancer l'étape sans erreur."""
    vues = [v for v in reversed(lire_noms("2_vues.sql", "VIEW"))]
    tables = [t for t in reversed(lire_noms("1_tables.sql", "TABLE"))]
    for vue in vues:
        base.execute(text(f"DROP VIEW IF EXISTS {vue}"))
    for table in tables:
        base.execute(text(f"DROP TABLE IF EXISTS {table}"))


def lire_noms(nom_fichier, genre):
    """Liste, dans l'ordre, les tables ou les vues créées par un script SQL."""
    lignes = (c.SQL / nom_fichier).read_text(encoding="utf-8").splitlines()
    return [ligne.split()[2] for ligne in lignes if ligne.startswith(f"CREATE {genre}")]


def construire_dimensions():
    """Fabrique chaque table dim_ : un numéro (1, 2, 3…) et un libellé."""
    dims = {"dim_annee": pd.DataFrame({"annee_id": range(1, 8), "annee": c.ANNEES})}
    regions = [(i, code, nom, c.REGION_ABR[nom])
               for i, (code, (nom, _)) in enumerate(c.REGIONS.items(), start=1)]
    dims["dim_region"] = pd.DataFrame(regions, columns=["region_id", "code", "region", "abr"])
    numero_region = dict(zip(dims["dim_region"]["region"], dims["dim_region"]["region_id"]))
    provinces = [(i, province, numero_region[region])
                 for i, (province, region) in enumerate(c.REGION_DE.items(), start=1)]
    dims["dim_province"] = pd.DataFrame(provinces,
                                        columns=["province_id", "province", "region_id"])
    for nom, valeurs in LISTES.items():
        dims[f"dim_{nom}"] = pd.DataFrame({f"{nom}_id": range(1, len(valeurs) + 1),
                                           nom: valeurs})
    dims["dim_lot"] = pd.read_csv(c.RESULTATS / "lots_notes.csv")
    return dims


def construire_faits(type_fichier, dims):
    """Remplace chaque texte par son numéro : « Femme » devient sexe_id = 1."""
    table, mesures = FAITS[type_fichier]
    silver = pd.read_parquet(c.SILVER / f"{type_fichier}.parquet")
    cles, _ = c.CONTRATS[type_fichier]
    fait = pd.DataFrame({"fact_id": range(1, len(silver) + 1)})
    for colonne in cles:
        nom = CLES[colonne]
        if nom == "region" and "Province" in cles:
            continue                        # la province donne déjà la région
        dim = dims[f"dim_{nom}"]
        fait[f"{nom}_id"] = silver[colonne].map(dict(zip(dim[nom], dim[f"{nom}_id"])))
    fait["lot_id"] = silver["lot"]
    for colonne, nouveau_nom in mesures.items():
        fait[nouveau_nom] = silver[colonne]
    for flag in ("nb_ok", "sup_ok", "val_ok"):
        if flag in silver:
            fait[flag] = silver[flag]
    return table, fait


def main():
    moteur = create_engine(c.URL_BASE)
    print(f"  base : {moteur.dialect.name}")     # sqlite sur le PC, postgresql ailleurs
    with moteur.begin() as base:            # begin : tout réussit, ou rien n'est enregistré
        vider(base)
        executer_script(base, "1_tables.sql")
        dims = construire_dimensions()
        for table, dim in dims.items():
            dim.to_sql(table, base, if_exists="append", index=False)
        for type_fichier in FAITS:
            table, fait = construire_faits(type_fichier, dims)
            fait.to_sql(table, base, if_exists="append", index=False, chunksize=5000)
            print(f"  gold    {table:<20} {len(fait):>6} lignes")
        executer_script(base, "2_vues.sql")
    print(f"  {len(dims)} dimensions, {len(FAITS)} tables de faits, "
          f"{len(lire_noms('2_vues.sql', 'VIEW'))} vues")


if __name__ == "__main__":
    main()
