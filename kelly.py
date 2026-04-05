"""
kelly.py - Strategies de bet sizing (dimensionnement des paris)

Ce fichier contient 3 strategies :
1. Fixed Stake : mise fixe (simple mais sous-optimal)
2. Full Kelly : mathematiquement optimal mais trop agressif
3. Fractional Kelly : le compromis ideal (ce qu'on utilise)

CONCEPT CLE : POURQUOI LA TAILLE DU PARI COMPTE
Imagine deux parieurs qui trouvent les memes bons paris :
- Parieur A mise toujours 1 euro -> profit lent mais sur
- Parieur B mise toujours 500 euros -> ruine apres quelques pertes
- Parieur C utilise Kelly -> mise plus quand l'edge est gros,
  moins quand l'edge est petit. Croissance optimale.

Kelly maximise la croissance GEOMETRIQUE du bankroll sur le long terme.
C'est prouve mathematiquement depuis 1956 (John L. Kelly, Bell Labs).
"""


class FixedStake:
    """
    Strategie 1 : Mise fixe

    La plus simple. Tu mises toujours le meme montant.
    Avantage : facile a comprendre et a appliquer.
    Inconvenient : ne tient pas compte de la taille de ton edge
    ni de ton bankroll restant.

    Params :
        stake : montant fixe a miser (en unites)
        min_edge : edge minimum pour parier (filtre de securite)
    """

    def __init__(self, stake=1.0, min_edge=0.0):
        self.stake = stake
        self.min_edge = min_edge
        self.name = "Fixed Stake"

    def calculate_stake(self, bankroll, prob, odds):
        """
        Retourne la mise pour un pari donne.

        bankroll : argent disponible
        prob : probabilite estimee par le modele (ex: 0.65)
        odds : cote decimale du bookmaker (ex: 2.10)
        """
        # Calculer l'expected value
        # EV = prob * odds - 1
        # Si EV > 0, le pari est profitable en moyenne
        ev = prob * odds - 1

        # Ne parier que si l'edge depasse le seuil
        # et qu'on a assez de bankroll
        if ev <= self.min_edge or bankroll < self.stake:
            return 0.0

        return self.stake


class FullKelly:
    """
    Strategie 2 : Kelly Criterion complet

    La formule : f = (p * odds - 1) / (odds - 1)

    f = fraction du bankroll a miser
    p = probabilite estimee par ton modele
    odds = cote decimale du bookmaker

    DEMONSTRATION INTUITIVE :
    - Le numerateur (p * odds - 1) c'est l'expected value
    - Le denominateur (odds - 1) c'est le gain potentiel
    - Donc Kelly = EV / gain_potentiel
    - Plus l'EV est grand par rapport au gain, plus on mise

    PROBLEME : Kelly est trop agressif en pratique.
    Si ton modele dit 60% mais la realite c'est 55%, Kelly te fait
    trop miser et tu perds gros. C'est pour ca qu'on utilise
    Fractional Kelly a la place.

    Params :
        max_fraction : mise maximale en % du bankroll (securite)
    """

    def __init__(self, max_fraction=0.25):
        self.max_fraction = max_fraction
        self.name = "Full Kelly"

    def calculate_stake(self, bankroll, prob, odds):
        """
        Calcule la mise selon la formule Kelly.

        Exemple :
            prob=0.65, odds=2.10
            kelly = (0.65 * 2.10 - 1) / (2.10 - 1)
            kelly = (1.365 - 1) / 1.10
            kelly = 0.365 / 1.10
            kelly = 0.332 (33.2% du bankroll !)
        """
        # La formule Kelly
        kelly_fraction = (prob * odds - 1) / (odds - 1)

        # Si Kelly est negatif ou nul, pas de pari
        # (le pari n'a pas de valeur positive)
        if kelly_fraction <= 0:
            return 0.0

        # Plafonner la mise pour eviter les catastrophes
        # min() prend la plus petite des deux valeurs
        fraction = min(kelly_fraction, self.max_fraction)

        return bankroll * fraction


class FractionalKelly:
    """
    Strategie 3 : Fractional Kelly (LA strategie recommandee)

    On calcule le Kelly complet puis on n'en prend qu'une fraction.
    Typiquement 25% (= kelly_fraction * 0.25).

    POURQUOI 25% ?
    1. Nos probabilites ne sont pas parfaites (erreur du modele)
    2. Le Kelly complet suppose des probabilites EXACTES
    3. Avec des probas approximatives, full Kelly sur-mise
    4. 25% est le consensus academique (Uhrin et al. 2021)

    L'ANALOGIE :
    Tu conduis sur une route de montagne. Le GPS dit "vitesse max 100 km/h".
    Mais il pleut et tu ne connais pas la route. Tu roules a 25 km/h.
    Le GPS (Kelly) donne l'optimum theorique, toi (Fractional Kelly)
    tu adaptes a la realite de tes incertitudes.

    Params :
        fraction : quelle part du Kelly complet utiliser (0.25 = 25%)
        min_edge : edge minimum pour parier
        max_bet_pct : mise maximale en % du bankroll
    """

    def __init__(self, fraction=0.25, min_edge=0.02, max_bet_pct=0.10):
        self.fraction = fraction
        self.min_edge = min_edge
        self.max_bet_pct = max_bet_pct
        self.name = f"Fractional Kelly ({int(fraction*100)}%)"

    def calculate_stake(self, bankroll, prob, odds):
        """
        Calcule la mise en Fractional Kelly.

        Exemple avec fraction=0.25 :
            prob=0.65, odds=2.10
            kelly = (0.65 * 2.10 - 1) / (2.10 - 1) = 0.332
            mise = bankroll * 0.332 * 0.25 = bankroll * 0.083

            Sur un bankroll de 1000 euros : mise = 83 euros
            (au lieu de 332 euros en full Kelly)
        """
        # Calculer l'expected value pour filtrer
        ev = prob * odds - 1

        # Filtrer les paris sous le seuil d'edge
        if ev < self.min_edge:
            return 0.0

        # Kelly complet
        kelly_fraction = (prob * odds - 1) / (odds - 1)

        if kelly_fraction <= 0:
            return 0.0

        # Appliquer la fraction ET le plafond
        bet_fraction = kelly_fraction * self.fraction
        bet_fraction = min(bet_fraction, self.max_bet_pct)

        return bankroll * bet_fraction


def calculate_ev(prob, odds):
    """
    Calcule l'Expected Value d'un pari.

    EV = prob * odds - 1

    Interpretation :
    - EV > 0 : pari profitable en moyenne (ex: 0.10 = +10% par euro mise)
    - EV = 0 : pari neutre (breakeven)
    - EV < 0 : pari perdant en moyenne (ex: -0.05 = -5% par euro mise)

    Un bookmaker typique a des EV negatives sur tous ses paris
    (c'est sa marge). Ton modele cherche les cas ou TES probabilites
    donnent un EV positif malgre la marge du bookmaker.
    """
    return prob * odds - 1


def calculate_edge(model_prob, odds):
    """
    Calcule l'edge (avantage) par rapport au bookmaker.

    edge = model_prob - implied_prob
    implied_prob = 1 / odds

    Exemple :
        model_prob = 0.55 (55% selon ton modele)
        odds = 2.10 (implied = 47.6%)
        edge = 0.55 - 0.476 = 0.074 (7.4% d'avantage)
    """
    implied_prob = 1 / odds
    return model_prob - implied_prob
