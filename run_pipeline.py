"""Lance tout le projet, du fichier reçu au site web.

    python run_pipeline.py            toutes les étapes
    python run_pipeline.py 4 5        seulement les étapes 4 et 5
"""
import sys
import time
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

ETAPES = {
    1: ("Bronze : lire les fichiers", "etape1_bronze"),
    2: ("Contrôle qualité", "etape2_qualite"),
    3: ("Silver : garder les bonnes lignes", "etape3_silver"),
    4: ("Gold : base de données et vues", "etape4_gold"),
    5: ("Indicateurs et fichier Power BI", "etape5_indicateurs"),
    6: ("Analyses", "etape6_analyses"),
    7: ("Graphiques", "etape7_graphiques"),
    8: ("Site web", "etape8_site"),
}


def main():
    choix = [int(numero) for numero in sys.argv[1:]] or list(ETAPES)
    debut = time.time()
    for numero in choix:
        titre, module = ETAPES[numero]
        print(f"\n[{numero}/8] {titre}", flush=True)
        import_module(module).main()
    print(f"\nTerminé en {time.time() - debut:.0f} s")


if __name__ == "__main__":
    main()
