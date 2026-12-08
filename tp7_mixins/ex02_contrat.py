"""Exercice 2 : mixins de traçabilité, sérialisation et journalisation.

Règle commune à tous les mixins de ce fichier : les données MÉTIER d'un
objet sont ses attributs publics (id, description...). L'état interne
des mixins (historique, horodatage) est stocké dans des attributs qui
commencent par « _ ». Les mixins le savent et ne mélangent jamais les deux.

Corrections par rapport au code de l'énoncé :
  - to_json() de l'énoncé sérialisait tout __dict__, donc aussi
    "historique", qui contient des datetime : json.dumps levait
    TypeError dès la première modification. On ne sérialise que les
    données métier ;
  - "Révisé" serait devenu "R\\u00e9vis\\u00e9" : ensure_ascii=False ;
  - enregistrer_etat() copiait __dict__ avec l'historique lui-même
    (chaque état contenait les précédents) : on ne copie que l'état métier ;
  - Historisable.__init__ est coopératif (super()), au lieu d'être appelé
    par son nom dans Contrat.

Extensions réalisées :
  1. mixin Horodatable (dates de création et de dernière modification) ;
  2. export CSV et XML via les mixins CsvExportable et XmlExportable ;
  3. le même modèle appliqué à Contrat, Client et Commande.
"""
import copy
import csv
import io
import json
import xml.etree.ElementTree as ET
from datetime import datetime


# =============================================================================
# Mixins
# =============================================================================
class _DonneesMetier:
    """Outil partagé : les données métier = les attributs publics."""

    def donnees(self):
        return {k: v for k, v in vars(self).items() if not k.startswith("_")}


class Serializable(_DonneesMetier):
    def to_json(self):
        return json.dumps(self.donnees(), ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str):
        donnees = json.loads(json_str)
        if not isinstance(donnees, dict):
            raise ValueError("Le JSON doit décrire un objet {...}.")
        try:
            return cls(**donnees)
        except TypeError as e:          # champ manquant ou inconnu
            raise ValueError(f"JSON incompatible avec {cls.__name__} : {e}") from e


class Historisable(_DonneesMetier):
    def __init__(self, *args, **kwargs):
        self._historique = []
        super().__init__(*args, **kwargs)

    @property
    def historique(self):
        return list(self._historique)

    def enregistrer_etat(self):
        # deepcopy : si un champ est une liste (ex. lignes d'une commande),
        # la modifier plus tard ne doit pas modifier l'état archivé.
        self._historique.append((datetime.now(), copy.deepcopy(self.donnees())))

    def restaurer(self, index=-1):
        """Remet l'objet dans un état archivé (par défaut le dernier)."""
        _, etat = self._historique[index]
        for nom, valeur in copy.deepcopy(etat).items():
            setattr(self, nom, valeur)


class Journalisable:
    def journaliser(self, message):
        print(f"[Journal] {datetime.now()}: {message}")


# --- Extension 1 -----------------------------------------------------------
class Horodatable:
    def __init__(self, *args, **kwargs):
        self._cree_le = self._modifie_le = datetime.now()
        super().__init__(*args, **kwargs)

    @property
    def cree_le(self):
        return self._cree_le

    @property
    def modifie_le(self):
        return self._modifie_le

    def marquer_modification(self):
        self._modifie_le = datetime.now()


# --- Extension 2 -----------------------------------------------------------
class CsvExportable(_DonneesMetier):
    @classmethod
    def to_csv(cls, objets, separateur=";"):
        """Exporte une liste d'objets ; le module csv gère les guillemets
        si une valeur contient le séparateur."""
        objets = list(objets)
        if not objets:
            return ""
        sortie = io.StringIO()
        ecrivain = csv.DictWriter(sortie, fieldnames=list(objets[0].donnees()),
                                  delimiter=separateur, lineterminator="\n")
        ecrivain.writeheader()
        for objet in objets:
            ecrivain.writerow(objet.donnees())
        return sortie.getvalue()


class XmlExportable(_DonneesMetier):
    def to_xml(self):
        """ElementTree échappe <, > et & : une description contenant
        « <b> » ne casse pas le XML."""
        racine = ET.Element(type(self).__name__.lower())
        for nom, valeur in self.donnees().items():
            ET.SubElement(racine, nom).text = str(valeur)
        return ET.tostring(racine, encoding="unicode")


# =============================================================================
# Classes métier
# =============================================================================
class Contrat(Serializable, Historisable, Journalisable):
    def __init__(self, id, description):
        super().__init__()
        self.id = id
        self.description = description

    def modifier(self, nouvelle_desc):
        self.journaliser(f"Modification du contrat {self.id}")
        self.enregistrer_etat()
        self.description = nouvelle_desc


# --- Extension 3 : le même modèle, d'autres classes -------------------------
class Client(Serializable, Journalisable, Horodatable, CsvExportable, XmlExportable):
    def __init__(self, id, nom, email):
        super().__init__()
        self.id = id
        self.nom = nom
        self.email = email

    def changer_email(self, email):
        self.journaliser(f"Client {self.id} : e-mail modifié")
        self.email = email
        self.marquer_modification()


class Commande(Serializable, Historisable, Journalisable, Horodatable,
               CsvExportable, XmlExportable):
    STATUTS = ("en attente", "payée", "expédiée", "livrée")

    def __init__(self, id, client_id, montant, statut="en attente"):
        super().__init__()
        self.id = id
        self.client_id = client_id
        self.montant = montant
        self.statut = statut

    def avancer(self):
        position = self.STATUTS.index(self.statut)
        if position == len(self.STATUTS) - 1:
            raise ValueError(f"La commande {self.id} est déjà livrée.")
        self.enregistrer_etat()
        self.statut = self.STATUTS[position + 1]
        self.marquer_modification()
        self.journaliser(f"Commande {self.id} : {self.STATUTS[position]} -> {self.statut}")


if __name__ == "__main__":
    c = Contrat(1, "Initial")
    c.modifier("Révisé")
    print(c.to_json())

    # --- Historique et from_json -------------------------------------------
    print("\n--- Historique du contrat ---")
    c.modifier("Révisé deux fois")
    for date, etat in c.historique:
        print(f"  {date:%H:%M:%S}  {etat}")
    copie = Contrat.from_json(c.to_json())
    print("from_json :", copie.to_json())
    c.restaurer(0)
    print("Restauré au premier état :", c.to_json())

    # --- Extension 3 : autres classes métier --------------------------------
    print("\n--- Client et Commande ---")
    clients = [Client(1, "Alice Martin", "alice@example.com"),
               Client(2, "Bob ; & Fils", "bob@example.com")]
    clients[0].changer_email("alice.martin@example.com")
    commande = Commande(101, 1, 249.90)
    commande.avancer()
    commande.avancer()
    print(f"Commande créée à {commande.cree_le:%H:%M:%S}, "
          f"modifiée à {commande.modifie_le:%H:%M:%S}")
    print("États archivés :", [etat["statut"] for _, etat in commande.historique])

    # --- Extension 2 : exports ----------------------------------------------
    print("\n--- Export CSV ---")
    print(Client.to_csv(clients), end="")
    print("\n--- Export XML ---")
    print(commande.to_xml())
    print(clients[1].to_xml())
