"""Étape 4 : point d'entrée, menu CLI pour tester les opérations CRUD.

    python3 main.py                        # demande quelle base utiliser
    python3 main.py --base sqlite          # SQLite (fichier boutique.db)
    python3 main.py --base mysql           # MySQL (voir variables BOUTIQUE_MYSQL_*)
    python3 main.py --demo                 # test automatique sur les DEUX bases
    python3 main.py --demo --base sqlite   # test automatique sur une seule base

Le menu ne connaît que l'interface BoutiqueDAO : il fonctionne à l'identique
avec SQLite ou MySQL.
"""
import argparse
import sys

from boutique import (BASES, BaseInaccessibleError, BoutiqueError, Client,
                      DoublonError, IntrouvableError, Produit, creer_dao)


# =============================================================================
# Menu interactif
# =============================================================================
class Application:
    """Le menu. `entree` et `sortie` sont injectables (input/print par
    défaut) : les tests simulent ainsi un utilisateur sans clavier."""

    def __init__(self, dao, entree=input, sortie=print):
        self.dao = dao
        self.entree = entree
        self.sortie = sortie
        self.actions = {
            "1": ("Ajouter un produit", self.ajouter_produit),
            "2": ("Lister les produits", self.lister_produits),
            "3": ("Modifier le prix d'un produit", self.modifier_prix),
            "4": ("Supprimer un produit", self.supprimer_produit),
            "5": ("Ajouter un client", self.ajouter_client),
            "6": ("Lister les clients", self.lister_clients),
            "7": ("Rechercher un client par e-mail", self.rechercher_client),
            "8": ("Supprimer un client", self.supprimer_client),
            "0": ("Quitter", None),
        }

    # --- boucle principale ---------------------------------------------------
    def executer(self):
        self.sortie(f"\nConnecté à {self.dao.nom_base} : {self.dao!r}")
        while True:
            self.afficher_menu()
            try:
                choix = self.entree("Votre choix : ").strip()
            except (EOFError, KeyboardInterrupt):
                choix = "0"
            if choix == "0":
                self.sortie("Au revoir.")
                return
            action = self.actions.get(choix)
            if action is None:
                self.sortie("✗ Choix invalide, tapez un numéro du menu.")
                continue
            try:
                action[1]()
            except (EOFError, KeyboardInterrupt):
                self.sortie("\nOpération annulée.")
            except BaseInaccessibleError as e:
                self.sortie(f"✗ Base inaccessible : {e}")
            except BoutiqueError as e:
                # Doublon, introuvable, donnée invalide... : message clair,
                # puis retour au menu. L'application ne s'arrête pas.
                self.sortie(f"✗ {e}")

    def afficher_menu(self):
        self.sortie(f"\n=== Boutique ({self.dao.nom_base}) ===")
        for numero, (libelle, _) in self.actions.items():
            self.sortie(f" {numero}. {libelle}")

    # --- saisies -------------------------------------------------------------
    def demander(self, question):
        while True:
            reponse = self.entree(question).strip()
            if reponse:
                return reponse
            self.sortie("  Ce champ est obligatoire.")

    def demander_nombre(self, question, conversion, libelle):
        while True:
            texte = self.demander(question).replace(",", ".")   # « 12,50 » accepté
            try:
                return conversion(texte)
            except ValueError:
                self.sortie(f"  « {texte} » n'est pas {libelle}.")

    def demander_id(self, question):
        return self.demander_nombre(question, int, "un identifiant entier")

    def demander_prix(self, question):
        return self.demander_nombre(question, float, "un prix valide")

    def confirmer(self, question):
        return self.entree(f"{question} (o/n) : ").strip().lower() in ("o", "oui", "y")

    # --- actions -------------------------------------------------------------
    def ajouter_produit(self):
        produit = Produit(self.demander("Nom du produit : "), self.demander_prix("Prix (€) : "))
        self.dao.ajouter_produit(produit)
        self.sortie(f"✓ Ajouté : {produit}")

    def lister_produits(self):
        produits = self.dao.lister_produits()
        if not produits:
            self.sortie("Aucun produit.")
        for p in produits:
            self.sortie(f"  {p}")

    def modifier_prix(self):
        produit = self.dao.trouver_produit(self.demander_id("Id du produit : "))
        self.sortie(f"  Actuel : {produit}")
        modifie = self.dao.modifier_prix_produit(produit.id, self.demander_prix("Nouveau prix (€) : "))
        self.sortie(f"✓ Modifié : {modifie}")

    def supprimer_produit(self):
        produit = self.dao.trouver_produit(self.demander_id("Id du produit : "))
        if self.confirmer(f"Supprimer {produit} ?"):
            self.dao.supprimer_produit(produit.id)
            self.sortie("✓ Produit supprimé.")
        else:
            self.sortie("Suppression annulée.")

    def ajouter_client(self):
        client = Client(self.demander("Nom du client : "), self.demander("E-mail : "))
        self.dao.ajouter_client(client)
        self.sortie(f"✓ Ajouté : {client}")

    def lister_clients(self):
        clients = self.dao.lister_clients()
        if not clients:
            self.sortie("Aucun client.")
        for c in clients:
            self.sortie(f"  {c}")

    def rechercher_client(self):
        client = self.dao.rechercher_client_par_email(self.demander("E-mail recherché : "))
        self.sortie(f"✓ Trouvé : {client}" if client else "Aucun client avec cet e-mail.")

    def supprimer_client(self):
        id_client = self.demander_id("Id du client : ")
        if self.confirmer(f"Supprimer le client #{id_client} ?"):
            self.dao.supprimer_client(id_client)
            self.sortie("✓ Client supprimé.")
        else:
            self.sortie("Suppression annulée.")


# =============================================================================
# Test automatique d'insertion et de lecture (--demo)
# =============================================================================
def demo(dao, sortie=print):
    """Scénario complet sur une base. Tout ce qui est inséré est supprimé à
    la fin (même en cas d'échec) : la démo laisse la base dans son état
    initial et peut être relancée autant de fois que voulu.
    Renvoie True si toutes les vérifications passent."""
    verifications = []

    def verifier(libelle, condition):
        verifications.append(condition)
        sortie(f"  {'✓' if condition else '✗'} {libelle}")

    sortie(f"\n=== Démo sur {dao.nom_base} ({dao!r}) ===")
    produits = [Produit("Clavier mécanique", 89.90), Produit("Souris sans fil", 24.50)]
    clients = [Client("Alice Martin", "demo.alice@example.com"),
               Client("Bob Durand", "demo.bob@example.com")]
    ajoutes = []
    try:
        # Si une démo précédente a été interrompue, on nettoie ses restes.
        for c in clients:
            ancien = dao.rechercher_client_par_email(c.email)
            if ancien:
                dao.supprimer_client(ancien.id)

        for p in produits:
            dao.ajouter_produit(p)
            ajoutes.append(("produit", p.id))
        for c in clients:
            dao.ajouter_client(c)
            ajoutes.append(("client", c.id))
        verifier("insertion : des ids ont été attribués par la base",
                 all(o.id is not None for o in produits + clients))

        lus = {p.id: p for p in dao.lister_produits()}
        verifier("lecture : les produits relus sont identiques aux produits insérés",
                 all(lus.get(p.id) == p for p in produits))
        lus = {c.id: c for c in dao.lister_clients()}
        verifier("lecture : les clients relus sont identiques aux clients insérés",
                 all(lus.get(c.id) == c for c in clients))

        trouve = dao.rechercher_client_par_email("DEMO.Alice@Example.com")
        verifier("recherche par e-mail (insensible à la casse)", trouve == clients[0])
        verifier("recherche d'un e-mail inconnu -> None",
                 dao.rechercher_client_par_email("inconnu@example.com") is None)

        modifie = dao.modifier_prix_produit(produits[0].id, 79.99)
        verifier("modification du prix : 89.90 -> 79.99",
                 modifie.prix == 79.99 and dao.trouver_produit(produits[0].id).prix == 79.99)

        try:
            dao.ajouter_client(Client("Alice bis", "DEMO.ALICE@example.com"))
            verifier("doublon d'e-mail refusé", False)
        except DoublonError:
            verifier("doublon d'e-mail refusé (DoublonError)", True)

        try:
            dao.modifier_prix_produit(999_999_999, 10)
            verifier("produit inexistant signalé", False)
        except IntrouvableError:
            verifier("produit inexistant signalé (IntrouvableError)", True)
    finally:
        for genre, id_ in reversed(ajoutes):
            try:
                (dao.supprimer_produit if genre == "produit" else dao.supprimer_client)(id_)
            except BoutiqueError:
                pass
    produits_restants = {p.id for p in dao.lister_produits()}
    clients_restants = {c.id for c in dao.lister_clients()}
    verifier("nettoyage : les données de la démo ont été supprimées",
             all(p.id not in produits_restants for p in produits)
             and all(c.id not in clients_restants for c in clients))
    sortie(f"  -> {sum(verifications)}/{len(verifications)} vérifications réussies")
    return all(verifications)


# =============================================================================
def choisir_base(entree=input, sortie=print):
    sortie("Quelle base utiliser ?\n 1. SQLite (fichier local boutique.db)\n 2. MySQL (serveur)")
    while True:
        choix = entree("Votre choix : ").strip().lower()
        if choix in ("1", "sqlite"):
            return "sqlite"
        if choix in ("2", "mysql"):
            return "mysql"
        sortie("✗ Tapez 1 ou 2.")


def options_dao(type_base, args):
    return {"chemin": args.fichier} if type_base == "sqlite" else {}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gestion d'une boutique (SQLite ou MySQL).")
    parser.add_argument("--base", choices=BASES, help="base à utiliser")
    parser.add_argument("--fichier", default="boutique.db", help="fichier SQLite (défaut : boutique.db)")
    parser.add_argument("--demo", action="store_true",
                        help="test automatique d'insertion et de lecture")
    args = parser.parse_args(argv)

    if args.demo:
        bases = [args.base] if args.base else list(BASES)
        resultats = []
        for type_base in bases:
            try:
                with creer_dao(type_base, **options_dao(type_base, args)) as dao:
                    resultats.append(demo(dao))
            except BaseInaccessibleError as e:
                print(f"\n=== Démo sur {type_base} : impossible ===\n  ✗ {e}")
                resultats.append(False)
        return 0 if all(resultats) else 1

    try:
        type_base = args.base or choisir_base()
    except (EOFError, KeyboardInterrupt):
        return 0
    try:
        with creer_dao(type_base, **options_dao(type_base, args)) as dao:
            Application(dao).executer()
    except BaseInaccessibleError as e:
        print(f"✗ Impossible d'ouvrir la base : {e}")
        if type_base == "mysql":
            print("  Vérifiez que le serveur MySQL est démarré et les variables "
                  "BOUTIQUE_MYSQL_* (voir README.md).")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
