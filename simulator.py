"""
simulator.py - Compare les strategies de bet sizing

Ce script simule 3 strategies sur les MEMES paris :
1. Fixed Stake (mise fixe de 1 unite)
2. Full Kelly (mathematiquement optimal mais agressif)
3. Fractional Kelly 25% (le compromis ideal)

On voit comment la taille du pari affecte le resultat final
meme quand les paris selectionnes sont identiques.

Usage :
    python simulator.py
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from kelly import FixedStake, FullKelly, FractionalKelly, calculate_ev, calculate_edge


def generate_bet_sequence(n_bets=500, avg_edge=0.05):
    """
    Genere une sequence de paris realistes pour la simulation.

    On simule des paris avec :
    - Des cotes entre 1.5 et 5.0
    - Un edge moyen de 5% (configurable)
    - Une probabilite reelle qui varie autour de la proba du modele
      (le modele n'est pas parfait)

    np.random.uniform(a, b) : nombre aleatoire entre a et b
    np.random.normal(mean, std) : nombre aleatoire autour de mean

    Params :
        n_bets : nombre de paris a simuler
        avg_edge : edge moyen du modele sur le bookmaker
    """
    np.random.seed(42)

    bets = []
    for _ in range(n_bets):
        # Cote du bookmaker (entre 1.5 et 5.0)
        odds = np.random.uniform(1.5, 5.0)

        # Probabilite implicite du bookmaker
        implied_prob = 1 / odds

        # Notre modele a un edge (avantage) par rapport au bookmaker
        # L'edge varie d'un pari a l'autre
        edge = np.random.normal(avg_edge, 0.03)

        # Probabilite selon notre modele = bookmaker + notre edge
        model_prob = implied_prob + edge
        model_prob = max(0.05, min(0.95, model_prob))  # Borner entre 5% et 95%

        # La VRAIE probabilite (inconnue dans la realite)
        # Notre modele est bon mais pas parfait : la verite est proche
        # mais pas exactement egale a notre estimation
        noise = np.random.normal(0, 0.03)  # Erreur du modele
        true_prob = model_prob + noise
        true_prob = max(0.05, min(0.95, true_prob))

        # Le match se joue : le resultat depend de la VRAIE probabilite
        # np.random.random() donne un nombre entre 0 et 1
        # Si ce nombre < true_prob, le pari est gagne
        won = np.random.random() < true_prob

        bets.append({
            "odds": round(odds, 2),
            "implied_prob": round(implied_prob, 4),
            "model_prob": round(model_prob, 4),
            "true_prob": round(true_prob, 4),
            "edge": round(model_prob - implied_prob, 4),
            "ev": round(model_prob * odds - 1, 4),
            "won": won,
        })

    return pd.DataFrame(bets)


def run_simulation(bets_df, strategy, initial_bankroll=1000):
    """
    Simule une strategie sur la sequence de paris.

    Pour chaque pari :
    1. La strategie decide combien miser (ou si elle parie)
    2. Si le pari est gagne : bankroll += mise * (odds - 1)
    3. Si le pari est perdu : bankroll -= mise
    4. On enregistre le bankroll apres chaque pari

    Retourne l'historique du bankroll pour le graphique.
    """
    bankroll = initial_bankroll
    history = [bankroll]
    n_bets_placed = 0
    n_wins = 0
    total_staked = 0

    for _, bet in bets_df.iterrows():
        # La strategie calcule la mise
        stake = strategy.calculate_stake(
            bankroll=bankroll,
            prob=bet["model_prob"],
            odds=bet["odds"],
        )

        # Si mise = 0, on skip ce pari
        if stake <= 0:
            continue

        n_bets_placed += 1
        total_staked += stake

        # Resultat du pari
        if bet["won"]:
            profit = stake * (bet["odds"] - 1)
            bankroll += profit
            n_wins += 1
        else:
            bankroll -= stake

        history.append(bankroll)

        # Si le bankroll tombe a 0, on a fait faillite
        if bankroll <= 0:
            print(f"   RUINE apres {n_bets_placed} paris !")
            break

    # Calculer les stats
    win_rate = n_wins / n_bets_placed if n_bets_placed > 0 else 0
    roi = (bankroll - initial_bankroll) / total_staked * 100 if total_staked > 0 else 0
    profit = bankroll - initial_bankroll

    return {
        "strategy": strategy.name,
        "history": history,
        "final_bankroll": round(bankroll, 2),
        "profit": round(profit, 2),
        "n_bets": n_bets_placed,
        "win_rate": win_rate,
        "roi": roi,
        "total_staked": round(total_staked, 2),
    }


def plot_comparison(results, output_dir):
    """
    Graphique comparatif des 3 strategies.

    On trace l'evolution du bankroll pour chaque strategie.
    """
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    colors = ["#85B7EB", "#F09595", "#5DCAA5"]

    # --- Graphique 1 : Evolution du bankroll ---
    ax1 = axes[0]
    for result, color in zip(results, colors):
        ax1.plot(
            result["history"],
            label=f"{result['strategy']} ({result['final_bankroll']})",
            color=color,
            linewidth=1.5,
        )

    ax1.axhline(y=1000, color="gray", linestyle="--", alpha=0.4, label="Bankroll initial")
    ax1.set_xlabel("Nombre de paris")
    ax1.set_ylabel("Bankroll")
    ax1.set_title("Evolution du bankroll : 3 strategies comparees")
    ax1.legend(loc="upper left")

    # --- Graphique 2 : Barres comparatives ---
    ax2 = axes[1]
    strategies = [r["strategy"] for r in results]
    metrics = {
        "ROI (%)": [r["roi"] for r in results],
        "Profit": [r["profit"] for r in results],
    }

    x = range(len(strategies))
    width = 0.35

    bars1 = ax2.bar([i - width/2 for i in x], metrics["ROI (%)"],
                     width, label="ROI (%)", color=colors, alpha=0.7)
    ax2.set_ylabel("ROI (%)")
    ax2.set_title("Comparaison des performances")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(strategies)

    # Ajouter les valeurs sur les barres
    for bar, roi in zip(bars1, metrics["ROI (%)"]):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                 f"{roi:.1f}%", ha="center", fontsize=11, fontweight="bold")

    plt.tight_layout()

    filepath = output_dir / "strategy_comparison.png"
    plt.savefig(filepath, dpi=150)
    plt.close()
    print(f"\n   Graphique sauvegarde : {filepath}")


def main():
    print("=" * 60)
    print("BET SIZER - Comparaison des strategies de mise")
    print("=" * 60)

    # Generer les paris
    print("\n   Generation de 500 paris simules (edge moyen = 5%)...")
    bets = generate_bet_sequence(n_bets=500, avg_edge=0.05)
    print(f"   Paris generes : {len(bets)}")
    print(f"   Edge moyen : {bets['edge'].mean():.1%}")
    print(f"   Taux de victoire reel : {bets['won'].mean():.1%}")

    # Creer les 3 strategies
    strategies = [
        FixedStake(stake=10, min_edge=0.02),
        FullKelly(max_fraction=0.25),
        FractionalKelly(fraction=0.25, min_edge=0.02, max_bet_pct=0.10),
    ]

    # Simuler chaque strategie
    results = []
    for strategy in strategies:
        print(f"\n   Simulation : {strategy.name}...")
        result = run_simulation(bets, strategy, initial_bankroll=1000)
        results.append(result)

    # Afficher les resultats
    print("\n" + "=" * 60)
    print("RESULTATS")
    print("=" * 60)
    print(f"\n   {'Strategie':<28} {'Paris':>7} {'Win%':>7} {'Profit':>10} {'ROI':>8} {'Final':>10}")
    print(f"   {'-'*70}")

    for r in results:
        print(f"   {r['strategy']:<28} {r['n_bets']:>7} {r['win_rate']:>6.1%} "
              f"{r['profit']:>+10.2f} {r['roi']:>+7.1f}% {r['final_bankroll']:>10.2f}")

    # Le meilleur
    best = max(results, key=lambda x: x["final_bankroll"])
    print(f"\n   Gagnant : {best['strategy']} avec {best['final_bankroll']} "
          f"(+{best['profit']:.0f} profit)")

    # Sauvegarder le graphique
    output_dir = Path("charts")
    output_dir.mkdir(exist_ok=True)
    plot_comparison(results, output_dir)

    # Sauvegarder les paris
    bets.to_csv("data/simulated_bets.csv", index=False)
    Path("data").mkdir(exist_ok=True)
    bets.to_csv("data/simulated_bets.csv", index=False)
    print(f"   Paris sauvegardes : data/simulated_bets.csv")

    print("\n" + "=" * 60)
    print("Simulation terminee !")
    print("=" * 60)


if __name__ == "__main__":
    main()
