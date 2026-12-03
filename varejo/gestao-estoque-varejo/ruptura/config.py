"""Parâmetros do projeto.

Calibração (Tarefa 6, semente 2026): 4,75% das combinações loja x produto ativas zeradas em
22/05/2016; causas: Compra 10%, Supply 18%, Logística 28%, Fornecedor 30%, Desbalanceamento 15%.
"""
from dataclasses import dataclass, field

HOJE_DIA = 1941  # dia 1941 do M5 = 22/05/2016


@dataclass(frozen=True)
class Config:
    semente: int = 2026
    hoje: int = HOJE_DIA
    dias_simulados: int = 150
    dias_exibidos: int = 90
    janela_venda: int = 90
    intervalo_pedidos: int = 2  # R, dias
    n_fornecedores: int = 24
    prazo_forn_min: int = 5
    prazo_forn_max: int = 25
    lt_min: int = 1
    lt_max: int = 3
    caixas: tuple = (6, 12, 24)
    z_curva: dict = field(default_factory=lambda: {"A": 2.05, "B": 1.65, "C": 1.28})
    corte_a: float = 0.80
    corte_b: float = 0.95
    # taxas de falha (valores iniciais; ajustar na Tarefa 6)
    p_esquece: float = 0.06       # supply não digita o pedido de reposição no dia
    p_despacho: float = 0.80      # chance diária de o CD despachar um pedido aberto
    p_travado: float = 0.02       # fração de pedidos que ficam travados no CD
    p_despacho_travado: float = 0.12
    p_transito_lento: float = 0.03
    p_compra: float = 0.06        # comprador esquece/atrasa o pedido ao fornecedor
    p_forn_atraso: float = 0.04   # fornecedor entrega com atraso
    mult_atraso: float = 2.0
    p_excesso: float = 0.20             # supply digita caixas a mais no pedido de reposição
    cd_cobertura: float = 4.0          # estoque inicial do CD = 4x o ideal somado das lojas
    frac_excesso_inicial: float = 0.30  # fração de séries que começa com estoque bem acima do ideal
    ciclo_compra_dias: int = 10         # dias de venda acima do ponto de pedido ao comprar
    # entrega direta na loja (DSD)
    frac_dsd: float = 0.20              # fração dos produtos de FOODS entregues direto na loja
    p_compra_dsd: float = 0.06          # comprador atrasa o pedido da loja ao fornecedor (por dia)
    p_forn_atraso_dsd: float = 0.04     # fornecedor atrasa a entrega na loja
    # cadastro comercial
    prazos_pagamento: tuple = (28, 45, 60, 90)
    margem: dict = field(default_factory=lambda: {"FOODS": 0.25, "HOUSEHOLD": 0.35, "HOBBIES": 0.40})
    compradores: dict = field(default_factory=lambda: {
        "FOODS_3": 1, "FOODS_1": 2, "FOODS_2": 2, "HOUSEHOLD_1": 3, "HOUSEHOLD_2": 3,
        "HOBBIES_1": 4, "HOBBIES_2": 4})
    # ruptura de venda: dias seguidos com estoque e sem venda, por curva da loja
    dias_sem_venda: dict = field(default_factory=lambda: {"A": 3, "B": 7, "C": 14})
    min_un_esperadas: float = 3.0
