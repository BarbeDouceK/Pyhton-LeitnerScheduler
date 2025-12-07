import datetime
import json
import os
from abc import ABC, abstractmethod
from typing import List, Optional
from dataclasses import dataclass

# --- DOMAINE (Les données) ---

@dataclass
class Card:
    """Représente une carte mémoire."""
    question: str
    answer: str
    box: int = 1  # Le numéro du tiroir (1 à 7)
    next_review: datetime.date = datetime.date.today()

    def __str__(self):
        return f"Box {self.box} | Q: {self.question}"

# --- LOGIQUE MÉTIER (Business Logic) ---

class LeitnerScheduler:
    """Gère la logique de répétition espacée (SR)."""
    
    # Configuration des délais pour chaque tiroir (en jours)
    # Box 1: 1 jour, Box 2: 2 jours, Box 3: 4 jours, etc.
    DELAYS = {
        1: 1,
        2: 2,
        3: 4,
        4: 7,
        5: 14,
        6: 30,
        7: 60
    }

    @staticmethod
    def process_result(card: Card, is_correct: bool) -> None:
        """Met à jour le tiroir et la date de la carte selon le résultat."""
        if is_correct:
            if card.box < 7:
                card.box += 1
            # Si déjà au max, elle reste au max (ou on pourrait l'archiver)
        else:
            # En cas d'erreur, retour à la case départ !
            card.box = 1
        
        # Calcul de la prochaine date de révision
        days_to_add = LeitnerScheduler.DELAYS.get(card.box, 1)
        card.next_review = datetime.date.today() + datetime.timedelta(days=days_to_add)

# --- ACCÈS AUX DONNÉES (Interface Segregation / Dependency Inversion) ---

class ICardRepository(ABC):
    """Interface (contrat) pour récupérer des cartes."""
    
    @abstractmethod
    def get_cards_due(self) -> List[Card]:
        pass
    
    @abstractmethod
    def save(self) -> None:
        """Sauvegarde les modifications des cartes."""
        pass
    
    @abstractmethod
    def add_card(self, question: str, answer: str, box: int = 1, next_review: Optional[datetime.date] = None) -> Card:
        """Ajoute une nouvelle carte au repository."""
        pass

class InMemoryRepository(ICardRepository):
    """Implémentation avec sauvegarde dans un fichier JSON."""
    
    JSON_FILE = "cards.json"
    
    def __init__(self):
        self._cards = self._load_from_json()
        # Si le fichier n'existe pas ou est vide, initialiser avec des cartes par défaut
        if not self._cards:
            self._cards = [
                Card("Qu'est-ce que le principe SOLID 'O' ?", "Open/Closed Principle"),
                Card("En Python, comment appelle-t-on une fonction à l'intérieur d'une classe ?", "Une Méthode"),
                Card("Qu'est-ce qu'une métadonnée ?", "Une donnée servant à définir ou décrire une autre donnée"),
                Card("Qui est considéré comme le père de la théorie de l'information ?", "Claude Shannon"),
                Card("Quelle structure de données Python est mutable et ordonnée ?", "La Liste (List)"),
            ]
            self._save_to_json()

    def _load_from_json(self) -> List[Card]:
        """Charge les cartes depuis le fichier JSON."""
        if not os.path.exists(self.JSON_FILE):
            return []
        
        try:
            with open(self.JSON_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Vérifier que data est une liste
                if not isinstance(data, list):
                    print(f"Erreur : Le fichier JSON doit contenir une liste, mais un {type(data).__name__} a été trouvé.")
                    return []
                
                cards = []
                for card_data in data:
                    # Vérifier que chaque élément est un dictionnaire
                    if not isinstance(card_data, dict):
                        print(f"Erreur : Chaque carte doit être un objet JSON, mais un {type(card_data).__name__} a été trouvé.")
                        continue
                    
                    # Convertir la date string en datetime.date
                    next_review = datetime.date.fromisoformat(card_data['next_review'])
                    card = Card(
                        question=card_data['question'],
                        answer=card_data['answer'],
                        box=card_data['box'],
                        next_review=next_review
                    )
                    cards.append(card)
                return cards
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
            print(f"Erreur lors du chargement du fichier JSON : {e}")
            return []

    def _save_to_json(self) -> None:
        """Sauvegarde les cartes dans le fichier JSON."""
        try:
            data = []
            for card in self._cards:
                # Convertir datetime.date en string ISO format
                data.append({
                    'question': card.question,
                    'answer': card.answer,
                    'box': card.box,
                    'next_review': card.next_review.isoformat()
                })
            
            with open(self.JSON_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"Erreur lors de la sauvegarde du fichier JSON : {e}")

    def save(self) -> None:
        """Méthode publique pour sauvegarder les modifications."""
        self._save_to_json()

    def get_cards_due(self) -> List[Card]:
        # Retourne les cartes dont la date est <= aujourd'hui
        today = datetime.date.today()
        return [c for c in self._cards if c.next_review <= today]
    
    def add_card(self, question: str, answer: str, box: int = 1, next_review: Optional[datetime.date] = None) -> Card:
        """Ajoute une nouvelle carte au repository."""
        if next_review is None:
            next_review = datetime.date.today()
        
        new_card = Card(
            question=question,
            answer=answer,
            box=box,
            next_review=next_review
        )
        self._cards.append(new_card)
        self._save_to_json()
        return new_card

# --- INTERFACE UTILISATEUR (Console) ---

class ConsoleApp:
    """Gère l'interaction avec l'utilisateur."""
    
    def __init__(self, repository: ICardRepository):
        # Injection de dépendance : L'app ne sait pas d'où viennent les cartes
        self.repo = repository
        self.scheduler = LeitnerScheduler()

    def start(self):
        print("--- BIENVENUE DANS TON LEITNER SYSTEM (PYTHON) ---")
        print("Sujet du jour : Sciences de l'Information & Dev")
        
        # Récupération des cartes à réviser
        due_cards = self.repo.get_cards_due()
        
        if not due_cards:
            print("Rien à réviser pour aujourd'hui ! Bon travail.")
            return

        print(f"Tu as {len(due_cards)} cartes à réviser aujourd'hui.\n")

        for card in due_cards:
            self._ask_card(card)
            
        print("\n--- Session terminée ! ---")

    def _ask_card(self, card: Card):
        print(f"\n[Tiroir {card.box}] Question : {card.question}")
        input("Appuie sur Entrée pour voir la réponse...")
        print(f"-> Réponse : {card.answer}")
        
        while True:
            user_feedback = input("As-tu trouvé la bonne réponse ? (o/n) : ").lower()
            if user_feedback in ['o', 'y', 'oui', 'yes']:
                self.scheduler.process_result(card, is_correct=True)
                self.repo.save()  # Sauvegarder après modification
                print("Bien joué ! Carte promue au tiroir suivant.")
                break
            elif user_feedback in ['n', 'non', 'no']:
                self.scheduler.process_result(card, is_correct=False)
                self.repo.save()  # Sauvegarder après modification
                print("Dommage. Retour au tiroir 1 pour consolidation.")
                break
            else:
                print("Commande non reconnue.")

# --- POINT D'ENTRÉE ---

if __name__ == "__main__":
    # Assemblage des composants (Composition Root)
    # C'est ici qu'on décidera plus tard de mettre "WikiRepository" au lieu de "InMemoryRepository"
    repo = InMemoryRepository()
    app = ConsoleApp(repo)
    
    app.start()