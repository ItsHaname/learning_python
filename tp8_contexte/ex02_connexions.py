"""Exercice 2 : connexion simulée + journal, composés avec ExitStack.

Partie 1 : ConnectionManager se connecte dans __enter__ et se
           déconnecte dans __exit__, même en cas d'erreur.
Partie 2 : ExitStack ouvre un fichier de log ET une connexion.
Partie 3 : une exception dans le bloc : les deux ressources sont fermées,
           dans l'ordre inverse de leur ouverture (LIFO).

Extensions réalisées :
  1. classe Logger + JournalisableMixin + décorateur @journaliser ;
  2. horodatage automatique de chaque ligne de log ;
  3. plusieurs connexions utilisées en parallèle (threads).

Correction de l'énoncé : dans la partie 2, le "\\n" de log.write(...) est
écrit comme un vrai retour à la ligne au milieu de la f-string, ce qui
est une SyntaxError. Ici il est écrit "\\n".
"""
import functools
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime


# =============================================================================
# Extension 1 + 2 : Logger, mixin et décorateur
# =============================================================================
class Logger:
    """Journal horodaté, lui-même gestionnaire de contexte (ouvre/ferme
    son fichier). Un verrou le rend utilisable par plusieurs threads :
    deux lignes écrites en même temps ne se mélangent pas."""

    def __init__(self, chemin=None, echo=True):
        self.chemin = chemin
        self.echo = echo
        self._fichier = None
        self._verrou = threading.Lock()

    def __enter__(self):
        if self.chemin is not None:
            self._fichier = open(self.chemin, "a", encoding="utf-8")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._fichier is not None:
            self._fichier.close()
            self._fichier = None
        return False

    def ecrire(self, message, horodater=True):
        ligne = f"[{datetime.now()}] {message}" if horodater else message
        with self._verrou:                       # un Lock est aussi un gestionnaire de contexte
            if self.echo:
                print(ligne)
            if self._fichier is not None:
                self._fichier.write(ligne + "\n")
                self._fichier.flush()


class JournalisableMixin:
    """Donne une méthode log() à n'importe quelle classe. Sans Logger,
    on se contente d'afficher la ligne horodatée."""
    logger = None

    def log(self, message, horodater=True):
        if self.logger is not None:
            self.logger.ecrire(message, horodater)
        else:
            print(f"[{datetime.now()}] {message}" if horodater else message)


def journaliser(methode):
    """Décorateur : trace l'appel, sa durée et son éventuel échec."""
    @functools.wraps(methode)
    def enveloppe(self, *args, **kwargs):
        appel = f"{methode.__name__}({', '.join(map(repr, args))})"
        debut = time.perf_counter()
        try:
            resultat = methode(self, *args, **kwargs)
        except Exception as e:
            self.log(f"{appel} a échoué : {type(e).__name__}: {e}")
            raise
        duree = (time.perf_counter() - debut) * 1000
        self.log(f"{appel} -> {resultat!r} ({duree:.1f} ms)")
        return resultat
    return enveloppe


# =============================================================================
# Partie 1 : ConnectionManager
# =============================================================================
class ConnexionFermeeError(ConnectionError):
    pass


class ConnectionManager(JournalisableMixin):
    def __init__(self, service_name, logger=None, latence=0.0, echec_connexion=False):
        self.service_name = service_name
        self.logger = logger
        self.latence = latence                   # simule un service lent
        self.echec_connexion = echec_connexion   # simule un service injoignable
        self.connecte = False

    def __enter__(self):
        if self.echec_connexion:
            # Si __enter__ lève une exception, __exit__ n'est PAS appelé :
            # il n'y a rien à fermer puisque rien n'a été ouvert.
            self.log(f"Échec de connexion à {self.service_name}.")
            raise ConnectionError(f"{self.service_name} injoignable")
        self.connecte = True
        self.log(f"Connexion à {self.service_name} établie.")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.connecte = False
        self.log(f"Déconnexion de {self.service_name}.")
        if exc_type:
            self.log(f"Erreur détectée : {exc_type.__name__} — {exc_value}", horodater=False)
        return False      # l'exception continue sa route : on la signale, on ne la cache pas

    @journaliser
    def envoyer(self, requete):
        if not self.connecte:
            raise ConnexionFermeeError(f"Pas de connexion ouverte vers {self.service_name}.")
        time.sleep(self.latence)
        return f"{self.service_name} a traité « {requete} »"


# =============================================================================
# Extension 3 : plusieurs connexions en parallèle
# =============================================================================
def traiter_en_parallele(services, requete, logger=None, latence=0.2):
    """Ouvre toutes les connexions avec ExitStack, puis envoie la requête
    à chacune dans un thread séparé. Si UNE connexion échoue à l'ouverture,
    celles déjà ouvertes sont refermées avant que l'erreur remonte."""
    with ExitStack() as stack:
        connexions = [stack.enter_context(ConnectionManager(s, logger, latence))
                      for s in services]
        with ThreadPoolExecutor(max_workers=len(connexions)) as pool:
            # pool.map conserve l'ordre des résultats ; le with du pool
            # attend la fin de tous les threads avant de continuer.
            return list(pool.map(lambda c: c.envoyer(requete), connexions))


if __name__ == "__main__":
    print("=== Partie 1 : ConnectionManager ===")
    with ConnectionManager("API Météo") as conn:
        print("Connecté :", conn.connecte)
    print("Connecté après le with :", conn.connecte)

    print("\n=== Partie 2 : ExitStack (log.txt + connexion) ===")
    with ExitStack() as stack:
        log = stack.enter_context(open("log.txt", "a", encoding="utf-8"))
        conn = stack.enter_context(ConnectionManager("Serveur X"))
        log.write(f"[{datetime.now()}] Tâche effectuée sur {conn.service_name}\n")
    print("log.txt fermé :", log.closed)

    print("\n=== Partie 3 : erreur dans le bloc ===")
    try:
        with ExitStack() as stack:
            log = stack.enter_context(open("log.txt", "a", encoding="utf-8"))
            conn = stack.enter_context(ConnectionManager("Base Y"))
            raise RuntimeError("Erreur de traitement")
    except RuntimeError as e:
        print(f"RuntimeError remontée : {e}")
    print("log.txt fermé :", log.closed, "| connexion fermée :", not conn.connecte)

    print("\n=== Extension 1 + 2 : Logger, mixin, décorateur ===")
    with Logger("log.txt") as logger, ConnectionManager("CRM", logger) as crm:
        crm.envoyer("liste des clients")
    try:
        crm.envoyer("trop tard")                # connexion fermée
    except ConnexionFermeeError as e:
        print(f"ConnexionFermeeError: {e}")

    print("\n=== Extension 3 : connexions en parallèle ===")
    services = ["Serveur A", "Serveur B", "Serveur C"]
    with Logger("log.txt") as logger:
        debut = time.perf_counter()
        resultats = traiter_en_parallele(services, "sauvegarde", logger, latence=0.2)
        duree = time.perf_counter() - debut
    print(f"{len(resultats)} réponses en {duree:.2f} s (au lieu d'environ 0.6 s en séquentiel)")

    print("\n=== Une connexion échoue à l'ouverture ===")
    try:
        with ExitStack() as stack:
            stack.enter_context(ConnectionManager("Serveur A"))
            stack.enter_context(ConnectionManager("Serveur B"))
            stack.enter_context(ConnectionManager("Serveur C", echec_connexion=True))
    except ConnectionError as e:
        print(f"ConnectionError: {e} (A et B ont été refermés, dans l'ordre B puis A)")

    print("\nToutes les traces sont aussi dans log.txt")
