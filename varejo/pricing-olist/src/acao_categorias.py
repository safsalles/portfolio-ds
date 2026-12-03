"""Grupo de ação por categoria e lista de produtos prioritários (páginas 2 e 4 do painel).

Cruza receita da categoria com elasticidade. Regra (a mesma da coluna "Grupo de ação" do Power BI):
- receita da categoria < 3% da receita total: "Receita menor"
- elasticidade não significativa (IC inclui zero): "Sem evidência de sensibilidade"
- elasticidade <= -1: "Vigiar concorrência"
- senão: "Promoção rende menos"
Resultado é associação em dados observacionais, não efeito causal.
"""
import pandas as pd

CORTE_RECEITA = 0.03


def grupo_de_acao(receita_categoria, elasticidades, corte=CORTE_RECEITA):
    """receita_categoria: Series receita por categoria (índice = categoria, soma = receita total).
    elasticidades: DataFrame com categoria, elasticidade, significativa. Só categorias estimadas entram."""
    part = receita_categoria / receita_categoria.sum()
    e = elasticidades.set_index("categoria").copy()
    e["receita"] = receita_categoria.reindex(e.index)
    e["participacao"] = part.reindex(e.index)

    def regra(r):
        if r.participacao < corte:
            return "Receita menor"
        if not r.significativa:
            return "Sem evidência de sensibilidade"
        return "Vigiar concorrência" if r.elasticidade <= -1 else "Promoção rende menos"

    e["grupo"] = e.apply(regra, axis=1)
    return e.sort_values("receita", ascending=False)


def top_produtos(classificacao, sensibilidade, n=10, classe="A-alta", recorte="Geral"):
    """Top n produtos da classe por receita, em categorias com a sensibilidade pedida ('elástica'/'inelástica')."""
    d = classificacao[(classificacao.recorte == recorte) & (classificacao.classe_6 == classe)
                      & (classificacao.sensibilidade_categoria == sensibilidade)]
    return d.sort_values("receita", ascending=False).head(n)


if __name__ == "__main__":
    c = pd.read_csv("data/classificacao_produtos.csv")
    e = pd.read_csv("data/elasticidades.csv")
    rec = c[c.recorte == "Geral"].groupby("categoria").receita.sum()
    g = grupo_de_acao(rec, e)
    print(g[g.grupo != "Receita menor"][["receita", "participacao", "elasticidade", "grupo"]].round(3))
    print("receita das categorias >= 3%:", round(g[g.grupo != "Receita menor"].receita.sum() / rec.sum(), 3))
    for s in ("elástica", "inelástica"):
        print(s)
        print(top_produtos(c, s)[["product_id", "categoria", "receita", "pedidos", "meses_venda"]].round(2).to_string(index=False))
