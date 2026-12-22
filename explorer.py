"""Tâche 3 — Explorer un fichier reçu avant de toucher à quoi que ce soit."""
import pandas as pd

fichier = "data/1_raw/ANCFCC/ANCFCC_A1_propriete_2025.xlsx"
t = pd.read_excel(fichier, dtype=str)       # dtype=str : tout lire comme du texte

print("1. Taille (lignes, colonnes) :", t.shape)
print("\n2. Les 2 premières lignes :")
print(t.head(2).T.to_string())
print("\n3. Cases vides par colonne :")
print(t.isna().sum()[t.isna().sum() > 0].to_string())
print("\n4. Lignes répétées à l'identique :", t.duplicated().sum())
print("\n5. Toutes les façons d'écrire le sexe :")
print(t["Sexe"].value_counts().to_string())
print("\n6. Noms de région qui ne sont pas dans les 12 plus fréquents :")
print(t["Région"].value_counts().iloc[12:].to_string())
superficie = pd.to_numeric(t["Superficie"])
print("\n7. Superficie : minimum, médiane, maximum :")
print(superficie.min(), superficie.median(), superficie.max())
