"""Exercice 3 : moyens de paiement interchangeables.

Notions : classe abstraite Paiement (interface commune payer()),
substitution (CarteBancaire, PayPal et Crypto sont tous des Paiement),
collection hétérogène traitée SANS isinstance : chaque objet sait
lui-même comment se payer.

Sécurité : les données sensibles (numéro de carte, CVV, token, wallet)
sont protégées (préfixe _) et ne sont JAMAIS affichées en clair : les
messages et repr() n'en montrent qu'une version masquée.

Les numéros utilisés dans la démo sont des numéros de TEST publics
(4111 1111 1111 1111...), qui passent l'algorithme de Luhn mais ne
correspondent à aucune vraie carte.
"""
import math
import re
from abc import ABC, abstractmethod
from itertools import count


class PaiementInvalide(ValueError):
    """Erreur levée quand les données d'un paiement sont incorrectes."""


class Paiement(ABC):
    _compteur = count(1)   # numéros de transaction uniques, partagés

    def __init__(self, montant: float) -> None:
        if isinstance(montant, bool) or not isinstance(montant, (int, float)):
            raise PaiementInvalide("Le montant doit être un nombre.")
        if not math.isfinite(montant) or montant <= 0:
            raise PaiementInvalide(f"Le montant doit être strictement positif (reçu : {montant}).")
        if round(montant, 2) != montant:
            raise PaiementInvalide("Le montant ne peut pas avoir plus de 2 décimales.")
        self._montant = float(montant)
        self._reference = f"TX-{next(Paiement._compteur):05d}"
        self._effectue = False

    # --- interface publique commune ----------------------------------------
    @property
    def montant(self) -> float:
        return self._montant

    @property
    def reference(self) -> str:
        return self._reference

    @property
    def effectue(self) -> bool:
        return self._effectue

    def payer(self) -> str:
        """Méthode "modèle" (patron Template Method) :
        la partie commune (empêcher un double paiement, marquer le
        paiement effectué) est écrite UNE fois ici, et la partie qui
        varie est déléguée à _executer(), redéfinie par chaque classe."""
        if self._effectue:
            raise RuntimeError(f"Le paiement {self._reference} a déjà été effectué.")
        detail = self._executer()
        self._effectue = True
        return (f"[{self._reference}] Paiement de {self._montant:.2f} € "
                f"par {self.type_paiement} ({detail}) : accepté.")

    # --- ce que chaque sous-classe DOIT fournir ------------------------------
    @property
    @abstractmethod
    def type_paiement(self) -> str:
        """Nom lisible du moyen de paiement."""

    @abstractmethod
    def _executer(self) -> str:
        """Réalise le paiement et renvoie un détail masqué pour le reçu."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}(montant={self._montant:.2f}, ref={self._reference})"


# =============================================================================
class CarteBancaire(Paiement):
    def __init__(self, montant: float, numero: str, cvv: str) -> None:
        super().__init__(montant)
        numero = re.sub(r"[ -]", "", str(numero))   # accepte "4111 1111 ..."
        if not re.fullmatch(r"\d{13,19}", numero):
            raise PaiementInvalide("Le numéro de carte doit contenir 13 à 19 chiffres.")
        if not luhn_valide(numero):
            raise PaiementInvalide("Numéro de carte invalide (contrôle de Luhn).")
        if not re.fullmatch(r"\d{3,4}", str(cvv)):
            raise PaiementInvalide("Le CVV doit contenir 3 ou 4 chiffres.")
        self._numero = numero
        self._cvv = str(cvv)

    @property
    def type_paiement(self) -> str:
        return "Carte bancaire"

    @property
    def numero_masque(self) -> str:
        return "**** " + self._numero[-4:]

    def _executer(self) -> str:
        # Ici, un vrai système contacterait la banque avec numéro + CVV.
        return f"carte {self.numero_masque}"


def luhn_valide(numero: str) -> bool:
    """Algorithme de Luhn (clé de contrôle des numéros de carte).

    En partant de la droite, on double un chiffre sur deux (en
    soustrayant 9 si le double dépasse 9), puis on additionne tout :
    le numéro est valide si la somme est un multiple de 10.
    """
    total = 0
    for i, chiffre in enumerate(reversed(numero)):
        n = int(chiffre)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


# =============================================================================
class PayPal(Paiement):
    _EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}")

    def __init__(self, montant: float, email: str, token: str) -> None:
        super().__init__(montant)
        if not isinstance(email, str) or not self._EMAIL.fullmatch(email):
            raise PaiementInvalide(f"Adresse e-mail invalide : {email!r}.")
        if not isinstance(token, str) or len(token) < 8:
            raise PaiementInvalide("Le token d'API doit contenir au moins 8 caractères.")
        self._email = email
        self._token = token

    @property
    def type_paiement(self) -> str:
        return "PayPal"

    @property
    def email_masque(self) -> str:
        nom, domaine = self._email.split("@")
        return f"{nom[0]}***@{domaine}"

    def _executer(self) -> str:
        # Le token servirait à s'authentifier auprès de l'API PayPal.
        return f"compte {self.email_masque}"


# =============================================================================
class Crypto(Paiement):
    RESEAUX = {"BTC": "Bitcoin", "ETH": "Ethereum", "SOL": "Solana", "USDT": "Tether"}

    def __init__(self, montant: float, wallet_id: str, reseau: str) -> None:
        super().__init__(montant)
        reseau = str(reseau).upper()
        if reseau not in self.RESEAUX:
            raise PaiementInvalide(f"Réseau non supporté : {reseau!r} "
                                   f"(choix : {', '.join(self.RESEAUX)}).")
        if not isinstance(wallet_id, str) or not re.fullmatch(r"[A-Za-z0-9]{20,64}", wallet_id):
            raise PaiementInvalide("Identifiant de portefeuille invalide "
                                   "(20 à 64 caractères alphanumériques).")
        self._wallet_id = wallet_id
        self._reseau = reseau

    @property
    def type_paiement(self) -> str:
        return f"Crypto {self._reseau}"

    @property
    def reseau(self) -> str:
        return self._reseau

    def _executer(self) -> str:
        return f"wallet {self._wallet_id[:6]}…{self._wallet_id[-4:]} sur {self.RESEAUX[self._reseau]}"


# =============================================================================
def traiter_paiements(paiements) -> list:
    """Paie chaque élément, affiche sa confirmation et renvoie la liste
    des confirmations.

    Aucun isinstance : on appelle payer() et chaque objet fait ce qu'il
    faut (polymorphisme). Un paiement refusé n'arrête pas les suivants.
    """
    confirmations = []
    for paiement in paiements:
        try:
            message = paiement.payer()
        except (PaiementInvalide, RuntimeError) as e:
            print(f"ÉCHEC {paiement!r} : {e}")
            continue
        print(message)
        confirmations.append(message)
    return confirmations


if __name__ == "__main__":
    paiements = [
        CarteBancaire(49.99, "4111 1111 1111 1111", "123"),
        PayPal(15.00, "alice@example.com", "tok_live_8f3k2m9x"),
        Crypto(250.00, "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh", "BTC"),
        CarteBancaire(120.00, "5555-5555-5555-4444", "456"),
        PayPal(8.50, "client.test@example.org", "tok_sandbox_77ab91cd"),
        Crypto(75.25, "0x52908400098527886E0F7030069857D2E4169EE7", "eth"),
    ]

    print("=== Traitement des paiements ===")
    confirmations = traiter_paiements(paiements)
    total = sum(p.montant for p in paiements if p.effectue)
    print(f"\n{len(confirmations)} paiement(s) accepté(s), total : {total:.2f} €")

    print("\n=== Double paiement refusé ===")
    traiter_paiements(paiements[:1])

    print("\n=== Données invalides ===")
    essais = [
        lambda: CarteBancaire(10, "4111 1111 1111 1112", "123"),   # Luhn faux
        lambda: CarteBancaire(10, "4111 1111 1111 1111", "12"),    # CVV trop court
        lambda: PayPal(-5, "a@b.com", "tok_12345678"),             # montant négatif
        lambda: PayPal(5, "pas-un-email", "tok_12345678"),
        lambda: Crypto(5, "abc", "BTC"),
        lambda: Crypto(5, "0x52908400098527886E0F7030069857D2E4169EE7", "DOGE"),
        lambda: Paiement(10),                                      # classe abstraite
    ]
    for essai in essais:
        try:
            essai()
        except (PaiementInvalide, TypeError) as e:
            print(f"{type(e).__name__}: {e}")
