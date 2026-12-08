"""Símbolo do centro do logo, um por ramo.

Cada símbolo é uma lista de primitivas em coordenadas do quadrado 0-100:
- {"tipo": "linha", "pontos": [(x, y), ...], "largura": w}  (pontas e cantos arredondados)
- {"tipo": "circulo", "centro": (x, y), "raio": r}
"""
from math import cos, sin, tau


def _linha(pontos, largura):
    return {"tipo": "linha", "pontos": pontos, "largura": largura}


def _circulo(x, y, r):
    return {"tipo": "circulo", "centro": (x, y), "raio": r}


SIMBOLOS = {
    # Vasco Mercados
    "carrinho": [
        _linha([(18, 28), (27, 28), (35, 62), (70, 62)], 6),
        _linha([(30, 40), (80, 40), (72, 62)], 6),
        _linha([(33, 51), (76, 51)], 4),
        _circulo(41, 72, 5.5),
        _circulo(66, 72, 5.5),
    ],
    # Vasco Logística (exemplo do sistema)
    "caminhao": [
        _linha([(16, 34), (58, 34), (58, 64), (16, 64), (16, 34)], 6),
        _linha([(58, 44), (74, 44), (84, 54), (84, 64), (58, 64)], 6),
        _circulo(30, 72, 6),
        _circulo(72, 72, 6),
    ],
    # Vasco Scout (análise de jogadores): bola com pentágono no centro
    "bola": [
        _linha([(50 + 30 * cos(a / 24 * tau), 50 + 30 * sin(a / 24 * tau)) for a in range(25)], 6),
        _linha([(50 + 11 * cos(-tau / 4 + k * tau / 5), 50 + 11 * sin(-tau / 4 + k * tau / 5)) for k in range(6)], 5),
        *[_linha([(50 + 11 * cos(-tau / 4 + k * tau / 5), 50 + 11 * sin(-tau / 4 + k * tau / 5)),
                  (50 + 29 * cos(-tau / 4 + k * tau / 5), 50 + 29 * sin(-tau / 4 + k * tau / 5))], 4) for k in range(5)],
    ],
    # Vasco Política (votações da Câmara): Congresso Nacional, com as duas torres, a cuia e a cúpula
    "congresso": [
        _linha([(46, 14), (46, 64)], 5),
        _linha([(54, 14), (54, 64)], 5),
        _linha([(46, 34), (54, 34)], 4),
        _linha([(28 + 14 * cos(k / 16 * tau / 2), 50 + 12 * sin(k / 16 * tau / 2)) for k in range(17)], 5),
        _linha([(71 + 12 * cos(k / 16 * tau / 2), 66 - 11 * sin(k / 16 * tau / 2)) for k in range(17)], 5),
        _linha([(12, 66), (88, 66)], 5),
        _linha([(20, 76), (80, 76)], 4),
    ],
}
