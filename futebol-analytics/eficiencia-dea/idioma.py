"""Idioma dos gráficos: `--en` na linha de comando gera em inglês, em figuras/en/."""
import sys
from pathlib import Path

EN = "--en" in sys.argv
if EN:
    sys.argv.remove("--en")  # o 03, reaproveitado pelo 07, também lê os argumentos
BASE = sys.argv[1] if len(sys.argv) > 1 else "../../../dados-fotmob/consolidado/br40"
FIGURAS = Path(__file__).parent / "figuras" / ("en" if EN else "")

DADOS_EN = {
    "Atacante": "Striker", "Ponta": "Winger", "Meia atacante": "Attacking midfielder",
    "Volante": "Defensive/central midfielder", "Lateral": "Full-back", "Zagueiro": "Centre-back",
    "Goleiro": "Goalkeeper", "Ponta E": "Left winger", "Ponta D": "Right winger", "Lateral E": "Left-back",
    "Lateral D": "Right-back", "Zagueiro E": "Centre-back (L)", "Zagueiro D": "Centre-back (R)",
    "Gols": "Goals", "Assistências": "Assists", "Criação": "Creation", "Defesa": "Defence",
    "Erros": "Errors", "Passe": "Passing", "Apoio": "Attacking support", "Defesa no chão": "Ground defending",
    "Área": "Box defending", "Jogo aéreo": "Aerial duels", "Saída de bola": "Build-up", "Defesas": "Saves",
    "Domínio da área": "Command of the area", "nenhum sozinho": "none on its own",
}
ESTATISTICAS_EN = {
    "goals": "Goals", "assists": "Assists", "big_chance_created_team_title": "Big chances created",
    "chances_created": "Chances created", "recoveries": "Recoveries", "matchstats.headers.tackles": "Tackles",
    "interceptions": "Interceptions", "dispossessed": "Times dispossessed", "Offsides": "Offsides",
    "big_chance_missed_title": "Big chances missed", "fouls": "Fouls", "dribbled_past": "Times dribbled past",
    "dribbles_succeeded": "Successful dribbles", "accurate_crosses": "Accurate crosses",
    "line_breaking_passes": "Line-breaking passes", "was_fouled": "Fouls won", "penalties_won": "Penalties won",
    "accurate_passes": "Accurate passes", "long_balls_accurate": "Accurate long balls",
    "aerials_won": "Aerial duels won", "clearances": "Clearances", "shot_blocks": "Shot blocks", "saves": "Saves",
    "goals_prevented": "Goals prevented", "keeper_high_claim": "High claims", "keeper_sweeper": "Sweeper actions",
    "punches": "Punches",
}


def tx(pt, en):
    return en if EN else pt


def dado(v):
    return DADOS_EN[v] if EN else v


def num(texto):
    """Número já formatado com ponto decimal; em português vira vírgula."""
    return texto if EN else texto.replace(".", ",")
