"""Étape 3 — SILVER : garder les bonnes lignes, isoler les mauvaises, noter chaque livraison."""
import pandas as pd

from config import BRONZE, CONTRATS, RESULTATS, SILVER


def drapeau(t, cles, valable):
    """1 si la mesure est valable pour la Femme ET pour l'Homme de la combinaison, sinon 0."""
    sans_sexe = [c for c in cles if c != "Sexe"]
    pour_les_deux = valable.groupby([t[c] for c in sans_sexe]).transform("min")
    return (pour_les_deux & t["paire_ok"]).astype(int)


def ajouter_drapeaux(t, type_fichier):
    cles, mesures = CONTRATS[type_fichier]
    t["nb_ok"] = drapeau(t, cles, t[mesures[0]].notna())
    if len(mesures) > 1:
        t["sup_ok"] = drapeau(t, cles, t[mesures[1]].notna() & ~t["aberrant"])
    if "Valeur_Propriétés" in mesures:
        t["val_ok"] = drapeau(t, cles, t["Valeur_Propriétés"].notna() & ~t["aberrant"])
    return t


def fiches_de_retour(quarantaine, journal):
    """Un Excel avec une feuille par partie prenante : lignes à corriger et motif."""
    motifs = (journal[journal["gravite"] == "BLOQUANT"].groupby(["fichier", "ligne"])["message"]
              .agg(lambda m: " ; ".join(sorted(set(m)))).rename("motif").reset_index())
    a_corriger = quarantaine.merge(motifs, on=["fichier", "ligne"], how="left")
    a_corriger["source"] = a_corriger["fichier"].str.split("/").str[0]
    with pd.ExcelWriter(RESULTATS / "fiches_retour_PP.xlsx") as classeur:
        for source, lignes in a_corriger.groupby("source"):
            colonnes = ["fichier", "ligne", "motif"]
            colonnes += [c for c in lignes if c[0].isupper() and lignes[c].notna().any()]
            lignes[colonnes].to_excel(classeur, sheet_name=source, index=False)


def noter_les_lots(lots, journal):
    """Note sur 100 : 90 points pour les lignes sans anomalie, 10 pour la ponctualité (R15)."""
    graves = journal[journal["ligne"].notna() & (journal["gravite"] != "INFO")]
    touchees = graves.groupby("fichier")["ligne"].nunique()
    lots["lignes_en_anomalie"] = lots["fichier"].map(touchees).fillna(0).astype(int)
    retard = pd.to_datetime(lots["date_reception"]) - pd.to_datetime(lots["echeance"])
    lots["retard_jours"] = retard.dt.days.clip(lower=0)
    propres = 1 - lots["lignes_en_anomalie"] / lots["lignes_recues"]
    a_l_heure = 1 - (lots["retard_jours"] / 90).clip(upper=1)
    lots["score_qualite"] = (90 * propres + 10 * a_l_heure).round(1)
    return lots


def main():
    journal = pd.read_csv(RESULTATS / "journal_anomalies.csv", low_memory=False)
    quarantaine = []
    for type_fichier in CONTRATS:
        t = pd.read_parquet(BRONZE / f"{type_fichier}_controle.parquet")
        quarantaine.append(t[t["bloque"]])
        bonnes = t[~t["bloque"] & ~t["doublon"]].copy()
        bonnes = ajouter_drapeaux(bonnes, type_fichier)
        bonnes.to_parquet(SILVER / f"{type_fichier}.parquet", index=False)
        print(f"  silver  {type_fichier:<18} {len(t):>6} reçues -> {len(bonnes):>6} gardées")

    quarantaine = pd.concat(quarantaine, ignore_index=True)
    quarantaine.to_csv(RESULTATS / "quarantaine.csv", index=False)
    fiches_de_retour(quarantaine, journal)
    lots = noter_les_lots(pd.read_csv(RESULTATS / "lots.csv"), journal)
    lots.to_csv(RESULTATS / "lots_notes.csv", index=False)
    print(f"  {len(quarantaine)} lignes en quarantaine")
    notes = lots.groupby("source")["score_qualite"].mean().round(1)
    print("  note moyenne par source :", notes.to_dict())


if __name__ == "__main__":
    main()
