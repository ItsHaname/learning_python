"""Exercice 1 : gestionnaires de contexte (__enter__/__exit__, contextlib).

Partie 1 : TempFileWriter, classe avec __enter__ et __exit__.
Partie 2 : temp_file(), même chose avec @contextmanager.
Partie 3 : ouvrir_plusieurs(), plusieurs fichiers avec ExitStack.

Différence avec l'énoncé : on n'écrit PAS dans "temp.txt" du dossier
courant. Un fichier de ce nom qui existerait déjà serait écrasé, puis
SUPPRIMÉ à la sortie du with. tempfile.mkstemp() crée un fichier au nom
unique dans le dossier temporaire du système, sans risque de collision.

Extensions réalisées :
  1. logs automatiques d'ouverture / fermeture (journalise) ;
  2. connexion à une base de données (transaction_sqlite : commit ou rollback) ;
  3. reprise sur exception (Reprise, executer_avec_reprises).
"""
import os
import shutil
import sqlite3
import tempfile
from contextlib import ExitStack, contextmanager
from datetime import datetime
from pathlib import Path


def _nouveau_fichier_temporaire(suffixe, dossier):
    """mkstemp crée le fichier (nom unique, droits réservés à l'utilisateur)
    et renvoie un descripteur bas niveau, que l'on ferme aussitôt pour
    rouvrir le fichier avec open() classique."""
    descripteur, chemin = tempfile.mkstemp(suffix=suffixe, dir=dossier)
    os.close(descripteur)
    return Path(chemin)


# =============================================================================
# Partie 1 : __enter__ / __exit__
# =============================================================================
class TempFileWriter:
    def __init__(self, suffixe=".txt", dossier=None, encoding="utf-8"):
        self.suffixe = suffixe
        self.dossier = dossier
        self.encoding = encoding
        self.filepath = None
        self.f = None

    def __enter__(self):
        self.filepath = _nouveau_fichier_temporaire(self.suffixe, self.dossier)
        try:
            self.f = self.filepath.open("w", encoding=self.encoding)
        except BaseException:
            # Si __enter__ échoue, __exit__ ne sera PAS appelé : on nettoie ici.
            self.filepath.unlink(missing_ok=True)
            raise
        return self.f

    def __exit__(self, exc_type, exc_val, exc_tb):
        # Appelé à la sortie du with, AVEC ou SANS exception.
        try:
            self.f.close()
        finally:
            # missing_ok : pas d'erreur si le bloc a déjà supprimé le fichier.
            self.filepath.unlink(missing_ok=True)
        return False   # False : on ne cache pas l'exception éventuelle du bloc


# =============================================================================
# Partie 2 : @contextmanager
# =============================================================================
@contextmanager
def temp_file(suffixe=".txt", dossier=None, encoding="utf-8"):
    # Tout ce qui précède yield joue le rôle de __enter__ ; le finally
    # joue celui de __exit__ et s'exécute même si le bloc lève une exception.
    path = _nouveau_fichier_temporaire(suffixe, dossier)
    try:
        f = path.open("w", encoding=encoding)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    try:
        yield f
    finally:
        f.close()
        path.unlink(missing_ok=True)


# =============================================================================
# Partie 3 : ExitStack
# =============================================================================
@contextmanager
def ouvrir_plusieurs(chemins, mode="w", encoding="utf-8"):
    """Ouvre N fichiers (N connu seulement à l'exécution) et garantit de
    TOUS les fermer, y compris si l'ouverture du 3e échoue : les 2 premiers
    sont alors refermés avant que l'erreur remonte."""
    with ExitStack() as stack:
        yield [stack.enter_context(open(p, mode, encoding=encoding)) for p in chemins]


# =============================================================================
# Extension 1 : logs automatiques d'ouverture / fermeture
# =============================================================================
@contextmanager
def journalise(nom, gestionnaire, journal=print):
    """Enveloppe N'IMPORTE QUEL gestionnaire de contexte et trace son cycle de vie."""
    journal(f"[{datetime.now():%H:%M:%S.%f}] ouverture : {nom}")
    try:
        with gestionnaire as ressource:
            yield ressource
    except BaseException as e:
        journal(f"[{datetime.now():%H:%M:%S.%f}] erreur dans {nom} : {type(e).__name__}: {e}")
        raise
    finally:
        journal(f"[{datetime.now():%H:%M:%S.%f}] fermeture : {nom}")


# =============================================================================
# Extension 2 : connexion à une base de données
# =============================================================================
@contextmanager
def transaction_sqlite(chemin=":memory:"):
    """Connexion + transaction : COMMIT si le bloc réussit, ROLLBACK s'il
    échoue, et fermeture de la connexion dans tous les cas.

    (Le `with connexion:` natif de sqlite3 fait commit/rollback mais NE
    FERME PAS la connexion ; ce gestionnaire fait les deux.)
    """
    connexion = sqlite3.connect(chemin)
    try:
        yield connexion
        connexion.commit()
    except BaseException:
        connexion.rollback()
        raise
    finally:
        connexion.close()


# =============================================================================
# Extension 3 : reprise sur exception
# =============================================================================
class Reprise:
    """Absorbe les exceptions des types indiqués et les mémorise.

    Si __exit__ renvoie True, Python considère l'exception comme traitée
    et le programme continue APRÈS le bloc with. Les autres types
    d'exception remontent normalement.
    """

    def __init__(self, *types):
        self.types = types or (Exception,)
        self.erreur = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None and issubclass(exc_type, self.types):
            self.erreur = exc_val
            return True
        return False

    @property
    def a_echoue(self):
        return self.erreur is not None


def executer_avec_reprises(fonction, tentatives=3, types=(Exception,), journal=print):
    """Un bloc with ne peut pas se ré-exécuter lui-même : pour réessayer,
    on boucle, avec un gestionnaire Reprise neuf à chaque tentative."""
    for numero in range(1, tentatives + 1):
        with Reprise(*types) as reprise:
            return fonction()
        journal(f"tentative {numero}/{tentatives} échouée : {reprise.erreur}")
    raise RuntimeError(f"Échec après {tentatives} tentatives") from reprise.erreur


if __name__ == "__main__":
    print("=== Partie 1 : TempFileWriter ===")
    gestionnaire = TempFileWriter()
    with gestionnaire as f:
        f.write("Contenu temporaire\n")
        print("Fichier créé :", gestionnaire.filepath.name,
              "| existe :", gestionnaire.filepath.exists())
    print("Après le with -> fermé :", f.closed, "| existe :", gestionnaire.filepath.exists())

    try:
        with gestionnaire as f:
            f.write("début\n")
            raise ValueError("erreur au milieu du bloc")
    except ValueError as e:
        print(f"ValueError remontée ({e}) -> fichier supprimé quand même :",
              not gestionnaire.filepath.exists())

    print("\n=== Partie 2 : @contextmanager ===")
    with temp_file() as f:
        f.write("Autre test\n")
        chemin = Path(f.name)
        print("Existe pendant :", chemin.exists())
    print("Existe après :", chemin.exists())

    print("\n=== Partie 3 : ExitStack ===")
    dossier = Path(tempfile.mkdtemp())
    paths = [dossier / n for n in ("a.txt", "b.txt", "c.txt")]
    with ouvrir_plusieurs(paths) as files:
        for f in files:
            f.write("test\n")
    print("Tous fermés :", all(f.closed for f in files))
    print("Contenus :", [p.read_text() for p in paths])

    try:
        with ouvrir_plusieurs([paths[0], paths[1], dossier / "inexistant" / "d.txt"]) as files:
            pass
    except FileNotFoundError:
        print("Ouverture du 3e fichier impossible -> les 2 premiers ont été refermés")

    print("\n=== Extension 1 : logs automatiques ===")
    with journalise("fichier temporaire", temp_file()) as f:
        f.write("journalisé\n")
    try:
        with journalise("fichier temporaire", temp_file()) as f:
            raise OSError("disque plein (simulé)")
    except OSError:
        pass

    print("\n=== Extension 2 : base de données ===")
    base = dossier / "boutique.db"
    with transaction_sqlite(base) as db:
        db.execute("CREATE TABLE produits (nom TEXT, prix REAL)")
        db.execute("INSERT INTO produits VALUES ('Clavier', 49.9)")
    try:
        with transaction_sqlite(base) as db:
            db.execute("INSERT INTO produits VALUES ('Souris', 19.9)")
            raise RuntimeError("panne au milieu de la transaction")
    except RuntimeError:
        print("Transaction annulée (rollback)")
    with transaction_sqlite(base) as db:
        print("Produits en base :", db.execute("SELECT nom FROM produits").fetchall())

    print("\n=== Extension 3 : reprise sur exception ===")
    with Reprise(ZeroDivisionError) as r:
        1 / 0
    print("Le programme continue ; erreur mémorisée :", repr(r.erreur))

    essais = iter([ConnectionError("délai dépassé"), ConnectionError("refusée"), "OK"])

    def appel_instable():
        resultat = next(essais)
        if isinstance(resultat, Exception):
            raise resultat
        return resultat

    print("Résultat :", executer_avec_reprises(appel_instable, types=(ConnectionError,)))

    shutil.rmtree(dossier)          # nettoyage du dossier de démonstration
