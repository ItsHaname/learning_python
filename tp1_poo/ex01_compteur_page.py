"""Exercice 1 : compteur de visites de pages.

Notion : attribut de CLASSE (partagé) vs attribut d'INSTANCE (propre
à chaque objet).
"""


class CompteurPage:
    # Attribut de classe : UN SEUL exemplaire, rangé dans la classe,
    # partagé par toutes les pages.
    total_visites = 0

    def __init__(self, nom_page):
        # Attributs d'instance : chaque objet a les siens.
        self.nom_page = nom_page
        self.visites = 0
        # On passe par le NOM DE LA CLASSE pour modifier le compteur
        # partagé. Avec self.total_visites += 1, Python créerait un
        # nouvel attribut DANS l'objet, et le compteur global ne
        # bougerait pas.
        CompteurPage.total_visites += 1

    def ajouter_visite(self):
        self.visites += 1                 # compteur de CETTE page
        CompteurPage.total_visites += 1   # compteur de TOUTES les pages

    def afficher_statistiques(self):
        return (f"Page '{self.nom_page}': {self.visites} visites. "
                f"Total global: {CompteurPage.total_visites}")


if __name__ == "__main__":
    page1 = CompteurPage("Accueil")
    page2 = CompteurPage("Contact")

    page1.ajouter_visite()
    page1.ajouter_visite()
    page2.ajouter_visite()

    # Remarque : le total vaut 5 et non 3 comme l'annonce le TP, car
    # __init__ ajoute aussi 1 à chaque création de page (2 pages + 3
    # visites).
    print(page1.afficher_statistiques())
    print(page2.afficher_statistiques())
    print(CompteurPage.total_visites)

    # Preuve : les visites sont dans chaque objet, pas le total.
    print(page1.__dict__)
