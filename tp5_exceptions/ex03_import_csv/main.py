"""Point d'entrée de l'import CSV.

Utilisation :
    python3 main.py                      -> démo sur les fichiers de donnees/
    python3 main.py chemin/articles.csv  -> importe ce fichier

Ici, et seulement ici, on transforme les exceptions en messages pour
l'utilisateur. Les détails techniques vont dans erreurs.log.
"""
import logging
import os
import sys
from pathlib import Path

from csv_reader import (CsvException, FichierIntrouvableException,
                        LigneInvalideException, PrixNegatifException,
                        charger_csv)

DOSSIER = Path(__file__).resolve().parent
# Chemins relatifs au dossier du script (la démo s'y place avant de lire).
FICHIERS_DEMO = [
    "donnees/articles_valides.csv",
    "donnees/absent.csv",          # n'existe pas : c'est voulu
    "donnees/prix_texte.csv",
    "donnees/prix_negatif.csv",
    "donnees/colonne_manquante.csv",
]


def configurer_journal(chemin="erreurs.log"):
    """Branche le logger du module csv_reader sur un fichier : on n'y
    écrit que les anomalies (niveau ERROR)."""
    gestionnaire = logging.FileHandler(chemin, encoding="utf-8")
    gestionnaire.setLevel(logging.ERROR)
    gestionnaire.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    journal = logging.getLogger("csv_reader")
    journal.addHandler(gestionnaire)
    journal.setLevel(logging.INFO)


def importer(chemin):
    """Importe un fichier, affiche le résultat, renvoie True si tout va bien."""
    nom = Path(chemin).name
    try:
        articles = charger_csv(chemin)
    # Du plus précis au plus général : le premier except qui correspond gagne.
    except FichierIntrouvableException as e:
        print(f"✗ {nom} : fichier introuvable. Vérifiez le chemin.\n  ({e})")
    except PrixNegatifException as e:
        print(f"✗ {nom} : prix incorrect à la ligne {e.numero_ligne}. "
              f"Un prix doit être supérieur à 0.\n  ({e})")
    except LigneInvalideException as e:
        print(f"✗ {nom} : ligne {e.numero_ligne} mal formée. "
              f"Format attendu : id;nom;prix\n  ({e})")
    except CsvException as e:                     # toute autre erreur d'import
        print(f"✗ {nom} : import impossible.\n  ({e})")
    else:                                         # exécuté seulement sans erreur
        print(f"✓ {nom} : {len(articles)} article(s) importé(s)")
        for a in articles:
            print(f"    #{a['id']:<3} {a['nom']:<20} {a['prix']:>8.2f} €")
        print(f"    Total : {sum(a['prix'] for a in articles):.2f} €")
        return True
    return False


def main(arguments):
    if not arguments:
        os.chdir(DOSSIER)          # la démo fonctionne quel que soit le dossier courant
    configurer_journal()
    fichiers = arguments or FICHIERS_DEMO
    resultats = [importer(f) for f in fichiers]
    if not arguments:
        print("\nLes anomalies sont détaillées dans erreurs.log")
    return 0 if all(resultats) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
