"""Étape 1 : classes métier Produit et Client.

Les objets sont validés dès leur construction : une base de données ne
reçoit donc jamais un prix négatif ou un e-mail mal formé, quelle que soit
la base utilisée (SQLite ou MySQL).

`id` vaut None tant que l'objet n'a pas été enregistré : c'est la base qui
attribue l'identifiant (AUTOINCREMENT / AUTO_INCREMENT).
"""
import math
import re

from .exceptions import DonneeInvalideError

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")
NOM_MAX = 100          # mêmes limites que les colonnes VARCHAR des schémas
EMAIL_MAX = 254        # longueur maximale d'une adresse (RFC 5321)
PRIX_MAX = 99_999_999.99   # DECIMAL(10, 2)


def _valider_id(id_):
    if id_ is None:
        return None
    if isinstance(id_, bool) or not isinstance(id_, int) or id_ <= 0:
        raise DonneeInvalideError(f"Identifiant invalide : {id_!r}.")
    return id_


def _valider_nom(nom):
    if not isinstance(nom, str) or not nom.strip():
        raise DonneeInvalideError("Le nom est obligatoire.")
    nom = " ".join(nom.split())          # espaces superflus supprimés
    if len(nom) > NOM_MAX:
        raise DonneeInvalideError(f"Le nom dépasse {NOM_MAX} caractères.")
    return nom


def valider_prix(prix):
    """Prix strictement positif, fini, arrondi au centime."""
    if isinstance(prix, bool) or not isinstance(prix, (int, float)):
        raise DonneeInvalideError(f"Le prix doit être un nombre (reçu : {prix!r}).")
    if not math.isfinite(prix) or prix <= 0:
        raise DonneeInvalideError(f"Le prix doit être strictement positif (reçu : {prix}).")
    if prix > PRIX_MAX:
        raise DonneeInvalideError(f"Le prix dépasse le maximum autorisé ({PRIX_MAX}).")
    return round(float(prix), 2)


def normaliser_email(email):
    """E-mail validé et mis en minuscules : « Alice@Mail.com » et
    « alice@mail.com » désignent le même client."""
    if not isinstance(email, str):
        raise DonneeInvalideError("L'e-mail doit être une chaîne.")
    email = email.strip().lower()
    if len(email) > EMAIL_MAX or not _EMAIL.fullmatch(email):
        raise DonneeInvalideError(f"Adresse e-mail invalide : {email!r}.")
    return email


class Produit:
    def __init__(self, nom, prix, id=None):
        self.id = _valider_id(id)
        self.nom = _valider_nom(nom)
        self.prix = valider_prix(prix)

    def __str__(self):
        ident = f"#{self.id}" if self.id is not None else "(non enregistré)"
        return f"Produit {ident} : {self.nom} — {self.prix:.2f} €"

    def __repr__(self):
        return f"Produit(id={self.id!r}, nom={self.nom!r}, prix={self.prix!r})"

    def __eq__(self, autre):
        if not isinstance(autre, Produit):
            return NotImplemented
        return (self.id, self.nom, self.prix) == (autre.id, autre.nom, autre.prix)


class Client:
    def __init__(self, nom, email, id=None):
        self.id = _valider_id(id)
        self.nom = _valider_nom(nom)
        self.email = normaliser_email(email)

    def __str__(self):
        ident = f"#{self.id}" if self.id is not None else "(non enregistré)"
        return f"Client {ident} : {self.nom} <{self.email}>"

    def __repr__(self):
        return f"Client(id={self.id!r}, nom={self.nom!r}, email={self.email!r})"

    def __eq__(self, autre):
        if not isinstance(autre, Client):
            return NotImplemented
        return (self.id, self.nom, self.email) == (autre.id, autre.nom, autre.email)
