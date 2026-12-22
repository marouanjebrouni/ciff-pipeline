"""Tests automatiques. Un test = une phrase vraie que l'ordinateur vérifie.

    python -m pytest -q
"""
import sys
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import config
from etape2_qualite import controler, trouver_nom_officiel
from etape3_silver import ajouter_drapeaux


# ------------------------------------------------------- 1. les petites fonctions
def test_cle_ignore_accents_majuscules_et_tirets():
    assert config.cle(" Fès - Meknès ") == config.cle("FES-MEKNES") == "fesmeknes"


@pytest.mark.parametrize("ecrit, officiel", [
    ("FES MEKNES", "Fès-Meknès"), ("Casa-Settat", "Casablanca-Settat"),
    ("Oriental", "L'Oriental"), ("Draa Tafilalt", "Drâa-Tafilalet")])
def test_libelles_rapproches(ecrit, officiel):
    assert trouver_nom_officiel(ecrit, "Région") == officiel


def test_libelle_inconnu_refuse():
    assert trouver_nom_officiel("Andalousie", "Région") is None


# ------------------------------------------------------- 2. les règles, sur 8 lignes
@pytest.fixture
def mini_fichier():
    """Un faux fichier G1 : 4 couples Femme/Homme, avec 3 erreurs placées exprès."""
    lignes = [("2025", "Souss-Massa", "CRUI", "Femme", "3"),
              ("2025", "Souss-Massa", "CRUI", "Homme", "15"),
              ("2025", "Fes-Meknes", "CRUI", "F", "4"),              # libellé et sexe à corriger
              ("2025", "Fès-Meknès", "CRUI", "Homme", "12"),
              ("2025", "L'Oriental", "CRUI", "Femme", "-2"),         # valeur négative
              ("2025", "L'Oriental", "CRUI", "Homme", "10"),
              ("2025", "Marrakech-Safi", "CRUI", "Femme", None),     # mesure manquante
              ("2025", "Marrakech-Safi", "CRUI", "Homme", "11")]
    t = pd.DataFrame(lignes, columns=["Année", "Région", "Instance", "Sexe", "Nbre_Membres"])
    t.insert(0, "lot", "LOT-T")
    t.insert(1, "fichier", "test.xlsx")
    t.insert(2, "ligne", range(2, 10))
    journal = []
    return controler(t, "G1_instances", journal), pd.concat(journal)


def test_code_sexe_et_region_corriges(mini_fichier):
    t, _ = mini_fichier
    assert t.loc[2, "Sexe"] == "Femme" and t.loc[2, "Région"] == "Fès-Meknès"


def test_valeur_negative_bloquee(mini_fichier):
    t, journal = mini_fichier
    assert t["bloque"].tolist() == [False] * 4 + [True] + [False] * 3
    assert "R07" in set(journal["regle"])


def test_partenaire_dune_ligne_bloquee_perd_sa_paire(mini_fichier):
    t, _ = mini_fichier
    assert not t.loc[5, "paire_ok"]


def test_mesure_manquante_jamais_inventee(mini_fichier):
    t, _ = mini_fichier
    assert pd.isna(t.loc[6, "Nbre_Membres"])
    bonnes = ajouter_drapeaux(t[~t["bloque"]].copy(), "G1_instances")
    assert bonnes.loc[[6, 7], "nb_ok"].tolist() == [0, 0]


# ------------------------------------------------------- 3. la base et les résultats
@pytest.fixture(scope="module")
def base():
    return create_engine(config.URL_BASE)


def compter(base, requete):
    with base.connect() as connexion:
        return connexion.execute(text(requete)).scalar()


def test_aucune_cle_orpheline(base):
    assert compter(base, """SELECT COUNT(*) FROM fact_propriete f
                            LEFT JOIN dim_province p ON p.province_id = f.province_id
                            WHERE p.province_id IS NULL""") == 0


def test_rien_ne_disparait_entre_bronze_et_gold(base):
    recues = len(pd.read_parquet(config.BRONZE / "A1_propriete_controle.parquet"))
    t = pd.read_parquet(config.BRONZE / "A1_propriete_controle.parquet")
    ecartees = (t["bloque"] | t["doublon"]).sum()
    assert compter(base, "SELECT COUNT(*) FROM fact_propriete") == recues - ecartees


def test_parts_entre_0_et_100(base):
    parts = pd.read_sql("SELECT a1a_nombre, a1b_superficie, a1c_valeur FROM v_a1_province", base)
    assert parts.notna().all().all() and parts.min().min() >= 0 and parts.max().max() <= 100


@pytest.mark.skipif(not config.VERITE.exists(), reason="corrigé de la simulation absent")
def test_indicateur_proche_de_la_verite():
    impact = pd.read_excel(config.RESULTATS / "analyses.xlsx", sheet_name="impact_controle")
    assert (impact["avec_controle"] - impact["verite"]).abs().max() < 0.1


# ------------------------------------------------------- 4. les analyses
def analyse(nom):
    return pd.read_excel(config.RESULTATS / "analyses.xlsx", sheet_name=nom)


@pytest.mark.skipif(not config.VERITE.exists(), reason="corrigé de la simulation absent")
def test_toutes_les_erreurs_cachees_sont_retrouvees():
    assert (analyse("rappel_controle")["rappel_pct"] == 100).all()


@pytest.mark.skipif(not config.VERITE.exists(), reason="corrigé de la simulation absent")
def test_les_regles_sures_ont_toujours_raison():
    precision = analyse("precision_controle").set_index("regle")["precision_pct"]
    assert (precision.drop(["R10", "R14"]) == 100).all()      # R10 et R14 sont des signaux


def test_les_deux_causes_expliquent_toute_la_hausse(base):
    national = pd.read_sql("SELECT annee, a1a_nombre FROM v_a1_national", base, index_col="annee")
    hausse = national.loc[2025, "a1a_nombre"] - national.loc[2019, "a1a_nombre"]
    causes = analyse("pourquoi_ca_monte")[["progression", "structure"]].sum().sum()
    assert causes == pytest.approx(hausse, abs=0.01)


def test_chaque_province_a_un_groupe():
    groupes = analyse("groupes_provinces")
    assert len(groupes) == 75 and groupes["groupe"].notna().all()
