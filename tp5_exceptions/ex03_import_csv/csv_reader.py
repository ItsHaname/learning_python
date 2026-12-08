"""Exercice 3 : import CSV sécurisé (fonctions et exceptions).

Format attendu : une ligne par article, séparateur « ; » :

    id;nom;prix
    1;Clavier;49.90

Ce module ne fait AUCUN print : il renvoie des données ou lève une
exception. C'est l'appelant (main.py) qui décide quoi afficher.
Les anomalies sont tracées via le logger "csv_reader" ; main.py le
branche sur le fichier erreurs.log.

Hiérarchie d'exceptions :

    Exception
       └── CsvException
             ├── FichierIntrouvableException
             ├── LigneInvalideException   (colonnes, id, nom, prix non numérique)
             └── PrixNegatifException     (prix <= 0)
"""
import csv
import logging
import math
from typing import NoReturn

journal = logging.getLogger("csv_reader")
journal.addHandler(logging.NullHandler())

SEPARATEUR = ";"
COLONNES = ("id", "nom", "prix")


# =============================================================================
# Exceptions
# =============================================================================
class CsvException(Exception):
    """Base de toutes les erreurs d'import : `except CsvException` les attrape toutes.

    Chaque exception mémorise le fichier et, si besoin, le numéro de ligne
    et le contenu fautif. L'appelant peut ainsi construire son propre message.
    """

    def __init__(self, message, chemin=None, numero_ligne=None, contenu=None):
        self.message = message
        self.chemin = chemin
        self.numero_ligne = numero_ligne
        self.contenu = contenu
        super().__init__(str(self))

    def __str__(self):
        if self.numero_ligne is None:
            return self.message
        return f"ligne {self.numero_ligne} : {self.message}"


class FichierIntrouvableException(CsvException):
    pass


class LigneInvalideException(CsvException):
    pass


class PrixNegatifException(CsvException):
    pass


# =============================================================================
# Lecture
# =============================================================================
def charger_csv(chemin):
    """Lit le fichier et renvoie [{"id": int, "nom": str, "prix": float}, ...].

    - Les lignes vides (ou ne contenant que des espaces) sont ignorées.
    - Une ligne d'en-tête « id;nom;prix » en première position est acceptée.
    - La première ligne invalide arrête l'import : on ne renvoie jamais
      une liste partielle qui pourrait passer pour complète.
    """
    try:
        # utf-8-sig : supprime le BOM qu'ajoute Excel en début de fichier.
        # newline="" : recommandé par le module csv.
        with open(chemin, encoding="utf-8-sig", newline="") as fichier:
            lignes = list(csv.reader(fichier, delimiter=SEPARATEUR))
    except FileNotFoundError:
        _signaler(FichierIntrouvableException(
            f"Le fichier « {chemin} » est introuvable.", chemin))
    except IsADirectoryError:
        _signaler(FichierIntrouvableException(
            f"« {chemin} » est un dossier, pas un fichier.", chemin))
    except PermissionError as e:
        _signaler(CsvException(f"Accès refusé au fichier « {chemin} ».", chemin), e)
    except UnicodeDecodeError as e:
        _signaler(CsvException(
            f"Le fichier « {chemin} » n'est pas un texte UTF-8 valide.", chemin), e)
    except csv.Error as e:
        _signaler(CsvException(f"CSV mal formé : {e}", chemin), e)

    articles = []
    ids_vus = {}
    premiere_ligne_utile = True
    for numero, champs in enumerate(lignes, start=1):
        if all(not c.strip() for c in champs):          # ligne vide -> ignorée
            continue
        if premiere_ligne_utile and _est_entete(champs):
            premiere_ligne_utile = False
            continue
        premiere_ligne_utile = False

        article = _analyser_ligne(champs, chemin, numero)
        if article["id"] in ids_vus:
            _signaler(LigneInvalideException(
                f"id {article['id']} déjà utilisé à la ligne {ids_vus[article['id']]}.",
                chemin, numero, SEPARATEUR.join(champs)))
        ids_vus[article["id"]] = numero
        articles.append(article)

    journal.info("%s : %d article(s) chargé(s)", chemin, len(articles))
    return articles


def _est_entete(champs):
    return tuple(c.strip().lower() for c in champs) == COLONNES


def _analyser_ligne(champs, chemin, numero):
    """Valide UNE ligne et la convertit en dictionnaire."""
    contenu = SEPARATEUR.join(champs)

    def invalide(message, classe=LigneInvalideException, cause=None):
        _signaler(classe(message, chemin, numero, contenu), cause)

    if len(champs) != len(COLONNES):
        invalide(f"{len(COLONNES)} colonnes attendues (id;nom;prix), "
                 f"{len(champs)} trouvée(s) : « {contenu} ».")

    id_texte, nom, prix_texte = (c.strip() for c in champs)

    try:
        identifiant = int(id_texte)
    except ValueError as e:
        invalide(f"l'id « {id_texte} » n'est pas un entier.", cause=e)
    if identifiant <= 0:
        invalide(f"l'id doit être un entier positif (reçu : {identifiant}).")

    if not nom:
        invalide("le nom de l'article est vide.")

    # On accepte la virgule décimale française : « 12,50 ».
    try:
        prix = float(prix_texte.replace(",", "."))
    except ValueError as e:
        invalide(f"le prix « {prix_texte} » n'est pas numérique.", cause=e)
    # float("nan") et float("inf") réussissent : on les refuse explicitement.
    if not math.isfinite(prix):
        invalide(f"le prix « {prix_texte} » n'est pas un nombre fini.")
    if prix <= 0:
        invalide(f"le prix doit être strictement positif (reçu : {prix_texte}).",
                 classe=PrixNegatifException)

    return {"id": identifiant, "nom": nom, "prix": prix}


def _signaler(exception, cause=None) -> NoReturn:
    """Trace l'anomalie dans le journal, puis lève l'exception.

    `raise ... from cause` garde l'erreur technique d'origine (ValueError,
    PermissionError...) dans __cause__ pour le débogage, tandis que
    l'appelant ne manipule que des exceptions métier.
    """
    journal.error("%s | %s | %s", exception.chemin, type(exception).__name__, exception)
    raise exception from cause
