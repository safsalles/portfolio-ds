"""Símbolo do centro do logo, um por ramo.

Cada símbolo é uma lista de primitivas em coordenadas do quadrado 0-100:
- {"tipo": "linha", "pontos": [(x, y), ...], "largura": w}  (pontas e cantos arredondados)
- {"tipo": "circulo", "centro": (x, y), "raio": r}
"""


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
}
