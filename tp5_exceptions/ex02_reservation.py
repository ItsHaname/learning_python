"""Exercice 2 : système de réservation robuste.

Notions : hiérarchie d'exceptions métier, validation des entrées,
journalisation.

Extensions réalisées :
  1. logger qui trace TOUTES les tentatives (réussies ou non) ;
  2. file d'attente quand la capacité est atteinte (libérée par annuler()) ;
  3. identifiant unique pour chaque réservation.
"""
import logging
from collections import deque
from dataclasses import dataclass
from itertools import count

journal = logging.getLogger("reservation")
journal.addHandler(logging.NullHandler())


# =============================================================================
# Hiérarchie d'exceptions
# =============================================================================
class ReservationException(Exception):
    def __init__(self, message):
        super().__init__(message)


class CapaciteDepasseeException(ReservationException):
    def __init__(self, message, places_restantes=None):
        super().__init__(message)
        self.places_restantes = places_restantes


class NombreInvalideException(ReservationException):
    pass


class NomClientInvalideException(ReservationException):
    pass


class ReservationIntrouvableException(ReservationException):
    pass


# =============================================================================
@dataclass(frozen=True)
class Reservation:
    """Extension 3 : chaque réservation a un identifiant unique."""
    identifiant: str
    client: str
    places: int


class Evenement:
    _compteur = count(1)    # partagé : deux événements ne donnent jamais le même id

    def __init__(self, nom, capacite):
        if not isinstance(nom, str) or not nom.strip():
            raise ValueError("Le nom de l'événement est obligatoire.")
        if isinstance(capacite, bool) or not isinstance(capacite, int) or capacite <= 0:
            raise ValueError("La capacité doit être un entier strictement positif.")
        self._nom = nom
        self._capacite = capacite
        self._reservations = {}            # identifiant -> Reservation
        self._file_attente = deque()       # (client, places), premier arrivé, premier servi

    # --- attributs "-" de l'UML, en lecture seule ---------------------------
    @property
    def nom(self):
        return self._nom

    @property
    def capacite(self):
        return self._capacite

    @property
    def places_reservees(self):
        # Calculé à partir des réservations : impossible d'avoir un
        # compteur désynchronisé.
        return sum(r.places for r in self._reservations.values())

    @property
    def places_restantes(self):
        return self._capacite - self.places_reservees

    @property
    def reservations(self):
        return tuple(self._reservations.values())

    @property
    def file_attente(self):
        return tuple(self._file_attente)

    # --- validation ----------------------------------------------------------
    def _valider(self, nom_client, nb_places, depuis_file=False):
        if not isinstance(nom_client, str) or not nom_client.strip():
            raise NomClientInvalideException("Nom du client requis.")
        if isinstance(nb_places, bool) or not isinstance(nb_places, int) or nb_places <= 0:
            raise NombreInvalideException("Nombre de places invalide.")
        if nb_places > self._capacite:
            # Même avec une salle vide, ce serait impossible.
            raise CapaciteDepasseeException(
                f"Capacité dépassée : l'événement n'a que {self._capacite} places.", 0)
        if nb_places > self.places_restantes:
            raise CapaciteDepasseeException("Capacité dépassée.", self.places_restantes)
        if self._file_attente and not depuis_file:
            # Équité : tant que des clients attendent, personne ne passe devant.
            raise CapaciteDepasseeException(
                "Capacité dépassée : des clients sont déjà en file d'attente.",
                self.places_restantes)

    # --- interface publique --------------------------------------------------
    def reserver(self, nom_client, nb_places):
        return self._reserver(nom_client, nb_places, depuis_file=False)

    def _reserver(self, nom_client, nb_places, depuis_file):
        try:
            self._valider(nom_client, nb_places, depuis_file)
        except ReservationException as e:
            # Extension 1 : l'échec est tracé, puis l'exception remonte
            # telle quelle (raise sans argument garde la trace d'origine).
            journal.warning("%s | ÉCHEC client=%r places=%r : %s (%s)",
                            self._nom, nom_client, nb_places, e, type(e).__name__)
            raise
        reservation = Reservation(f"R-{next(Evenement._compteur):04d}",
                                  nom_client.strip(), nb_places)
        self._reservations[reservation.identifiant] = reservation
        journal.info("%s | OK %s client=%r places=%d (%d/%d)", self._nom,
                     reservation.identifiant, reservation.client, nb_places,
                     self.places_reservees, self._capacite)
        print(f"Réservation confirmée pour {reservation.client} ({nb_places} places).")
        return reservation

    def reserver_ou_attendre(self, nom_client, nb_places):
        """Extension 2 : si c'est complet, le client passe en file d'attente.

        Renvoie la Reservation, ou None si le client est en attente. Les
        AUTRES erreurs (nom vide, nombre invalide, demande plus grande que
        la salle) remontent normalement : attendre ne servirait à rien.
        """
        try:
            return self.reserver(nom_client, nb_places)
        except CapaciteDepasseeException as e:
            if nb_places > self._capacite:
                raise
            self._file_attente.append((nom_client.strip(), nb_places))
            journal.info("%s | ATTENTE client=%r places=%d (position %d)",
                         self._nom, nom_client, nb_places, len(self._file_attente))
            print(f"Complet : {nom_client} est en file d'attente "
                  f"(position {len(self._file_attente)}).")
            return None

    def annuler(self, identifiant):
        try:
            reservation = self._reservations.pop(identifiant)
        except KeyError:
            # On traduit l'erreur technique (KeyError) en erreur métier.
            raise ReservationIntrouvableException(
                f"Aucune réservation {identifiant!r}.") from None
        journal.info("%s | ANNULATION %s (%d places libérées)",
                     self._nom, identifiant, reservation.places)
        print(f"Réservation {identifiant} de {reservation.client} annulée.")
        return self._servir_file_attente()

    def _servir_file_attente(self):
        """Sert la file dans l'ordre d'arrivée, tant que la tête de file
        peut être servie (pas de resquille par une demande plus petite)."""
        servies = []
        while self._file_attente and self._file_attente[0][1] <= self.places_restantes:
            client, places = self._file_attente.popleft()
            servies.append(self._reserver(client, places, depuis_file=True))
        return servies

    def afficher(self):
        print(f"Événement: {self._nom} — {self.places_reservees}/{self._capacite} places réservées")


def configurer_journal(chemin="reservations.log"):
    gestionnaire = logging.FileHandler(chemin, encoding="utf-8")
    gestionnaire.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
    journal.addHandler(gestionnaire)
    journal.setLevel(logging.INFO)
    return gestionnaire


if __name__ == "__main__":
    configurer_journal()

    # --- Exemple du TP ---------------------------------------------------------
    try:
        event = Evenement("Concert", 5)
        event.reserver("", 2)
    except ReservationException as e:
        print("Erreur:", e)

    # --- Chaque type d'erreur --------------------------------------------------
    print("\n--- Validation ---")
    event = Evenement("Concert", 5)
    for client, nb in [("   ", 1), ("Alice", 0), ("Alice", "2"), ("Alice", 10),
                       ("Alice", 3), ("Bob", 3)]:
        try:
            event.reserver(client, nb)
        except NomClientInvalideException as e:
            print(f"Nom invalide       -> {e}")
        except NombreInvalideException as e:
            print(f"Nombre invalide    -> {e}")
        except CapaciteDepasseeException as e:
            print(f"Capacité dépassée  -> {e} (places restantes : {e.places_restantes})")
    event.afficher()

    # --- Extensions 2 et 3 : file d'attente + identifiants -------------------
    print("\n--- File d'attente ---")
    bob = event.reserver_ou_attendre("Bob", 2)
    event.reserver_ou_attendre("Chloé", 3)
    event.reserver_ou_attendre("David", 1)
    event.afficher()
    print("Réservations :", [f"{r.identifiant}:{r.client}" for r in event.reservations])
    print("En attente   :", event.file_attente)

    premiere = event.reservations[0]
    servies = event.annuler(premiere.identifiant)
    print("Servis depuis la file :", [f"{r.identifiant}:{r.client}" for r in servies])
    event.afficher()

    try:
        event.annuler("R-9999")
    except ReservationException as e:
        print("Erreur:", e)

    print("\nToutes les tentatives sont tracées dans reservations.log")
