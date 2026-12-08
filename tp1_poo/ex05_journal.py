"""Exercice 5 : journal de tâches avec gestion de contexte (with).

Notions : __enter__ / __exit__, ouverture et fermeture de fichier.
"""


class JournalTaches:
    def __init__(self, nom_fichier: str = "journal.txt") -> None:
        self.nom_fichier = nom_fichier
        self.fichier = None

    def __enter__(self):
        """Appelé automatiquement au DÉBUT du bloc with."""
        # 'a' = append : on ajoute à la fin du fichier sans l'effacer.
        self.fichier = open(self.nom_fichier, "a", encoding="utf-8")
        # Ce qu'on renvoie ici est ce que reçoit la variable après
        # "as" dans : with JournalTaches(...) as journal
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Appelé automatiquement à la FIN du bloc with.

        Même si une erreur arrive dans le bloc : le fichier est
        toujours fermé.
        """
        if self.fichier:
            self.fichier.close()
            self.fichier = None
        # False : on ne cache pas l'erreur éventuelle, elle continue.
        return False

    def ajouter_tache(self, description: str) -> None:
        """Ajoute une tâche au journal."""
        if self.fichier:
            self.fichier.write(f"- {description}\n")
        else:
            raise RuntimeError("Le journal n'est pas ouvert. "
                               "Utilisez 'with'.")


if __name__ == "__main__":
    with JournalTaches("taches_demo.txt") as journal:
        journal.ajouter_tache("Réviser la POO")
        journal.ajouter_tache("Faire le TP 1")
    # Ici, __exit__ a déjà fermé le fichier.

    with open("taches_demo.txt", "r", encoding="utf-8") as f:
        print(f.read())

    # Hors d'un with, le fichier n'est pas ouvert :
    try:
        JournalTaches("taches_demo.txt").ajouter_tache("test")
    except RuntimeError as e:
        print("Erreur :", e)
