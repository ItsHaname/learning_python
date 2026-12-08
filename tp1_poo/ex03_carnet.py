"""Exercice 3 : carnet d'adresses minimal.

Notions : liste d'objets, @property, __repr__, __len__.
"""


class Contact:
    def __init__(self, nom: str, telephone: str, email: str) -> None:
        self.nom = nom
        self.telephone = telephone
        self.email = email

    @property
    def initiale(self) -> str:
        """Première lettre du nom en majuscule (lecture seule).

        On écrit contact.initiale, sans parenthèses.
        """
        # self.nom[0] : premier caractère du texte.
        # "x if condition else y" : un if/else écrit sur une ligne.
        return self.nom[0].upper() if self.nom else ""

    def __repr__(self) -> str:
        # __repr__ sert quand l'objet est affiché dans une liste.
        return f"Contact(nom='{self.nom}', email='{self.email}')"


class Carnet:
    def __init__(self) -> None:
        # Une liste vide, propre à CHAQUE carnet.
        self.contacts: list[Contact] = []

    def ajouter(self, contact: Contact) -> None:
        # append ajoute un élément à la fin de la liste (la liste est
        # modifiable : pas de nouvel objet créé).
        self.contacts.append(contact)

    def chercher(self, nom_partiel: str) -> list[Contact]:
        """Contacts dont le nom contient le texte donné."""
        nom_partiel_lower = nom_partiel.lower()
        # Version avec une boucle classique, plus lisible au début :
        resultats = []
        for c in self.contacts:
            if nom_partiel_lower in c.nom.lower():
                resultats.append(c)
        return resultats
        # Version courte du TP ("compréhension de liste"), identique :
        # return [c for c in self.contacts
        #         if nom_partiel_lower in c.nom.lower()]

    def __len__(self) -> int:
        # len(carnet) appelle carnet.__len__().
        return len(self.contacts)


if __name__ == "__main__":
    carnet = Carnet()
    c1 = Contact("Alice Dupont", "0612345678", "alice@example.com")
    c2 = Contact("Bob Martin", "0698765432", "bob@example.com")
    carnet.ajouter(c1)
    carnet.ajouter(c2)

    print(c1.initiale)
    print(carnet.chercher("ali"))
    print(len(carnet))
