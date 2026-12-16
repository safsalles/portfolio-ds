"""Monta pastas de trabalho do Tableau (.twb) no padrão visual A, sem abrir o Tableau.

Peças:
  Fonte    uma aba de um .xlsx (colunas, campos calculados e paleta de cores por valor)
  Campo    um campo usado numa planilha (dimensão, soma, média, mínimo, campo calculado)
  planilha gráfico de barras, linha, dispersão, tabela de texto ou número (KPI)
  painel   página 1400x800: imagem de fundo (vasco_fundo.py) + planilhas, filtros e botões por cima
  gerar    junta tudo e grava o .twb

O .twb guarda caminhos absolutos desta máquina; os projetos o deixam fora do git e o refazem por script.
Ao abrir pela primeira vez, o Tableau pede para recriar a extração de cada fonte ("Gerar novamente a extração").
"""
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

W, H = 1400, 800
PRETO, VERMELHO, CINZA_TXT, CINZA_MED, CINZA_CLARO = "#111111", "#D62828", "#4A4745", "#8A8683", "#C9C5C1"
EXTRACOES = Path.home() / "Documents" / "Meu Repositório do Tableau" / "Fontes de dados"


def uid():
    return "{" + str(uuid.uuid4()).upper() + "}"


# ---------------------------------------------------------------- fontes e campos
@dataclass
class Col:
    nome: str
    tipo: str                 # string | integer | real | date
    papel: str = "dimension"  # dimension | measure
    legenda: str = ""
    formato: str | None = None   # ex.: "n#,##0.00", "p0.0%"
    geo: str = ""                # papel geográfico: "[State].[Name]" ou "[Country].[ISO3166_2]"


@dataclass
class Calc:
    nome: str                 # nome interno, sem espaços (ex.: "calc_corr")
    legenda: str
    formula: str              # fórmula do Tableau, com [coluna]
    tipo: str = "real"
    papel: str = "measure"
    formato: str | None = None


@dataclass
class Fonte:
    nome: str                 # nome da aba no xlsx (e da fonte)
    xlsx: Path
    cols: list
    calcs: list = field(default_factory=list)
    paletas: dict = field(default_factory=dict)   # {coluna: {valor: cor}}
    prefixo: str = ""         # distingue extrações de projetos diferentes

    def __post_init__(self):
        # legenda repetida deixa o campo inválido no Tableau (pílula vermelha, tabela em branco)
        vistas = {}
        for c in self.cols + self.calcs:
            leg = (c.legenda or c.nome).lower()
            if leg in vistas:
                raise ValueError(f"{self.nome}: legenda '{c.legenda or c.nome}' repetida em {vistas[leg]} e {c.nome}")
            vistas[leg] = c.nome

    def copia(self, sufixo):
        """Mesma aba do xlsx como outra fonte. Um filtro com todas=True vale para todas as planilhas da fonte; com
        uma cópia por página, o filtro da página não mexe nas outras (filter-group sozinho não liga as planilhas)."""
        return replace(self, prefixo=self.prefixo + sufixo)

    @property
    def ds(self):
        return f"federated.{(self.prefixo + self.nome).replace('_', '')}"

    def col(self, nome):
        for c in self.cols + self.calcs:
            if c.nome == nome:
                return c
        raise KeyError(nome)

    # atalhos de campo
    def d(self, nome, ordinal=False):
        return Campo(self, nome, "None", "ordinal" if ordinal else "nominal")

    def soma(self, nome):
        return Campo(self, nome, "Sum", "quantitative")

    def media(self, nome):
        return Campo(self, nome, "Avg", "quantitative")

    def minimo(self, nome):
        return Campo(self, nome, "Min", "quantitative")

    def conta(self, nome):
        return Campo(self, nome, "Count", "quantitative")

    def calc(self, nome):
        c = self.col(nome)
        return Campo(self, nome, "User" if c.papel == "measure" else "None",
                     "quantitative" if c.papel == "measure" else "nominal")

    def texto(self, nome):
        """Campo calculado de texto sobre somas (ex.: título que acompanha o filtro): Calc(tipo="string", papel="measure")."""
        return Campo(self, nome, "User", "nominal")

    def continua(self, nome):
        """Dimensão contínua (ex.: ano num eixo de linha do tempo)."""
        return Campo(self, nome, "None", "quantitative")

    def dia(self, nome):
        """Data contínua por dia (eixo de datas numa linha do tempo)."""
        return Campo(self, nome, "Day-Trunc", "quantitative")


ALINHA = {"left": 0, "center": 1, "right": 2}
PREFIXO = {"None": "none", "Sum": "sum", "Avg": "avg", "Min": "min", "Max": "max", "Count": "cnt", "User": "usr",
           "Day-Trunc": "tdy"}
SUFIXO = {"nominal": "nk", "ordinal": "ok", "quantitative": "qk"}


@dataclass(frozen=True, eq=False)
class Campo:
    fonte: Fonte
    coluna: str
    derivacao: str
    tipo: str

    @property
    def inst(self):
        return f"{PREFIXO[self.derivacao]}:{self.coluna}:{SUFIXO[self.tipo]}"

    @property
    def ref(self):
        return f"[{self.fonte.ds}].[{self.inst}]"

    def instancia_xml(self):
        return (f"<column-instance column='[{self.coluna}]' derivation='{self.derivacao}' name='[{self.inst}]' "
                f"pivot='key' type='{self.tipo}' />")


def col_xml(c):
    t = "quantitative" if c.papel == "measure" else ("ordinal" if c.tipo in ("date", "integer") else "nominal")
    if isinstance(c, Calc) and c.papel == "measure" and c.tipo == "string":
        t = "nominal"
    fmt = f" default-format={quoteattr(c.formato)}" if c.formato else ""
    cap = quoteattr(c.legenda or c.nome)
    if getattr(c, "geo", ""):
        fmt += f" semantic-role='{c.geo}'"
    if isinstance(c, Calc):
        return (f"<column caption={cap} datatype='{c.tipo}'{fmt} name='[{c.nome}]' role='{c.papel}' type='{t}'>"
                f"<calculation class='tableau' formula={quoteattr(c.formula)} /></column>")
    return f"<column caption={cap} datatype='{c.tipo}'{fmt} name='[{c.nome}]' role='{c.papel}' type='{t}' />"


def fonte_xml(f: Fonte):
    rel_cols = "\n".join(f"            <column datatype='{c.tipo}' name='{c.nome}' ordinal='{i}' />"
                         for i, c in enumerate(f.cols))
    insts, regras = [], []
    for campo, mapa in f.paletas.items():
        c = f.col(campo)
        inst = f.texto(campo) if isinstance(c, Calc) and c.papel == "measure" else f.d(campo)
        insts.append(inst.instancia_xml())
        maps = "".join(f"<map to='{cor.lower()}'><bucket>&quot;{escape(v)}&quot;</bucket></map>" for v, cor in mapa.items())
        regras.append(f"<encoding attr='color' field='[{inst.inst}]' type='palette'>{maps}</encoding>")
    estilo = (f"      <style><style-rule element='mark'>{''.join(regras)}</style-rule></style>\n" if regras else "")
    nome_ext = f.prefixo + f.nome
    hyper = EXTRACOES / f"{nome_ext}.hyper"
    # reaproveita a extração gravada pelo Tableau se for mais nova que a planilha; senão ele pede para recriar
    if hyper.exists() and hyper.stat().st_mtime > Path(f.xlsx).stat().st_mtime:
        dbname = hyper.as_posix()
    else:
        # extração velha: apaga (com o Tableau fechado) para o Tableau gravar a nova sem perguntar se substitui
        hyper.unlink(missing_ok=True)
        dbname = f"C:/extracao-a-recriar/{nome_ext}.hyper"
    con = f"excel-direct.{nome_ext.replace('_', '')}"
    cols = "\n".join("      " + col_xml(c) for c in f.cols + f.calcs)
    return f"""    <datasource caption='{nome_ext}' inline='true' name='{f.ds}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='planilha' name='{con}'>
            <connection class='excel-direct' cleaning='no' compat='no' dataRefreshTime='' filename={quoteattr(Path(f.xlsx).as_posix())} interpretationMode='0' password='' server='' validate='no' />
          </named-connection>
        </named-connections>
        <relation connection='{con}' name='{f.nome}' table='[{f.nome}$]' type='table'>
          <columns header='yes' outcome='6'>
{rel_cols}
          </columns>
        </relation>
      </connection>
      <aliases enabled='yes' />
{cols}
      {''.join(insts)}
      <extract count='-1' enabled='true' object-id='' units='records' user-specific='false'>
        <connection access_mode='readonly' author-locale='pt_BR' class='hyper' dbname={quoteattr(dbname)} default-settings='hyper' schema='Extract' sslmode='' tablename='Extract' update-time='12/05/2026 01:00:00 PM' username='tableau_internal_user'>
          <relation name='Extract' table='[Extract].[Extract]' type='table' />
        </connection>
      </extract>
      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
{estilo}    </datasource>"""


@dataclass
class Parametro:
    """Parâmetro do painel: texto com lista de valores, ou número inteiro numa faixa (opcoes=None e
    faixa=(mín, máx, passo)). Um Calc usa `ref` na fórmula; o painel mostra o controle (Painel.parametro) e um
    clique numa planilha pode trocar o valor (Painel.acao). Vários parâmetros: dê um `numero` a cada um."""
    legenda: str
    opcoes: list | None
    valor: str
    numero: int = 1
    faixa: tuple | None = None

    @property
    def nome(self):
        return f"Parameter {self.numero}"

    @property
    def ref(self):
        return f"[Parameters].[{self.nome}]"

    def coluna(self):
        if self.opcoes is None:
            mn, mx, passo = self.faixa
            return (f"<column caption={quoteattr(self.legenda)} datatype='integer' name='[{self.nome}]' "
                    f"param-domain-type='range' role='measure' type='quantitative' value='{self.valor}'>"
                    f"<calculation class='tableau' formula='{self.valor}' />"
                    f"<range granularity='{passo}' max='{mx}' min='{mn}' /></column>")
        v = quoteattr(f'"{self.valor}"')
        membros = "".join(f"<member value={quoteattr(chr(34) + o + chr(34))} />" for o in self.opcoes)
        return (f"<column caption={quoteattr(self.legenda)} datatype='string' name='[{self.nome}]' "
                f"param-domain-type='list' role='measure' type='nominal' value={v}>"
                f"<calculation class='tableau' formula={v} /><members>{membros}</members></column>")


def _parametros_xml(params):
    return ("    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>"
            "<aliases enabled='yes' />" + "".join(p.coluna() for p in params) + "</datasource>")


# ---------------------------------------------------------------- filtros
@dataclass
class Filtro:
    campo: Campo
    valores: list | None = None   # None = todos; lista = só esses valores
    grupo: int | None = None      # mesmo número em várias planilhas = um filtro só (controlado no painel)
    contexto: bool = False        # filtro de contexto: aplicado antes do "top N" das outras planilhas
    todas: bool = False           # vale para todas as planilhas da fonte (<shared-views>); filter-group sozinho não liga

    def xml(self):
        lvl = f"[{self.campo.inst}]"
        if self.valores is None:
            gf = (f"<groupfilter function='level-members' level='{lvl}' user:ui-enumeration='all' "
                  f"user:ui-marker='enumerate' />")
        elif len(self.valores) == 1:
            gf = (f"<groupfilter function='member' level='{lvl}' member={quoteattr(_membro(self.valores[0]))} "
                  f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />")
        else:
            filhos = "".join(f"<groupfilter function='member' level='{lvl}' member={quoteattr(_membro(v))} />"
                             for v in self.valores)
            gf = (f"<groupfilter function='union' user:ui-domain='database' user:ui-enumeration='inclusive' "
                  f"user:ui-marker='enumerate'>{filhos}</groupfilter>")
        g = f" filter-group='{self.grupo}'" if self.grupo else ""
        g += " context='true'" if self.contexto else ""
        return f"          <filter class='categorical' column='{self.campo.ref}'{g}>{gf}</filter>\n"


@dataclass
class NaoNulo:
    """Tira as linhas com o campo vazio (ex.: jogador sem valor de mercado)."""
    campo: Campo
    grupo: None = None

    def xml(self):
        return f"          <filter class='quantitative' column='{self.campo.ref}' included-values='non-null' />\n"


@dataclass
class Topo:
    """Só os n primeiros valores do campo pela expressão (ex.: 10 categorias com mais receita)."""
    campo: Campo
    n: int
    expressao: str                # fórmula do Tableau, ex.: "SUM([receita])"
    grupo: None = None

    def xml(self):
        lvl = f"[{self.campo.inst}]"
        return (f"          <filter class='categorical' column='{self.campo.ref}'><groupfilter count='{self.n}' "
                f"end='top' function='end' units='records' user:ui-marker='end' user:ui-top-by-field='true'>"
                f"<groupfilter direction='DESC' expression={quoteattr(self.expressao)} function='order' "
                f"user:ui-marker='order'><groupfilter function='level-members' level='{lvl}' "
                f"user:ui-enumeration='all' user:ui-marker='enumerate' /></groupfilter></groupfilter></filter>\n")


def _membro(v):
    return f'"{v}"' if isinstance(v, str) else str(v)


# ---------------------------------------------------------------- planilhas
@dataclass
class Eixo:
    campo: Campo
    escopo: str = "cols"          # cols | rows
    mostrar: bool = True
    titulo: str = ""              # "" = sem título
    minimo: float | None = None
    maximo: float | None = None
    log: bool = False

    def xml(self):
        out = []
        if not self.mostrar:
            out.append(f"<format attr='display' class='0' field='{self.campo.ref}' scope='{self.escopo}' value='false' />")
        else:
            out.append(f"<format attr='title' class='0' field='{self.campo.ref}' scope='{self.escopo}' "
                       f"value={quoteattr(self.titulo)} />")
        if self.minimo is not None or self.maximo is not None or self.log:
            # só um dos lados fixo: fixedmin / fixedmax ('fixed' sem o outro lado deixa o eixo quebrado)
            tem_min, tem_max = self.minimo is not None, self.maximo is not None
            tipo = "fixed" if tem_min and tem_max else "fixedmin" if tem_min else "fixedmax" if tem_max else ""
            a = f" range-type='{tipo}'" if tipo else ""
            a += f" min='{self.minimo}'" if self.minimo is not None else ""
            a += f" max='{self.maximo}'" if self.maximo is not None else ""
            a += " scale='log'" if self.log else ""
            out.append(f"<encoding attr='space' class='0' field='{self.campo.ref}' field-type='quantitative'{a} "
                       f"scope='{self.escopo}' type='space' />")
        return "".join(out)


@dataclass
class Planilha:
    nome: str
    fonte: Fonte
    linhas: list = field(default_factory=list)    # campos nas linhas (aninhados)
    colunas: list = field(default_factory=list)   # campos nas colunas
    marca: str = "Bar"                            # Bar | Line | Circle | Text | Square | Automatic
    cor: str | None = None                        # cor fixa
    cor_campo: Campo | None = None                # cor por valor (usa a paleta da fonte)
    texto: Campo | None = None                    # rótulo / texto da marca
    rotulos: bool = False
    detalhe: list = field(default_factory=list)
    dica: list = field(default_factory=list)      # campos na dica de ferramenta
    tamanho: str | None = None
    filtros: list = field(default_factory=list)
    ordem: tuple | None = None                    # (dimensão, medida, "ASC"|"DESC")
    eixos: list = field(default_factory=list)
    kpi: dict | None = None                       # {"tam": 28, "cor": "#ffffff", "fundo": "#111111"}
    tabela: dict | None = None                    # {"tam": 11} tabela de texto: cabeçalhos com nome
    linha_ref: tuple | None = None                # (campo do eixo, valor, rótulo)
    fundo: str = "#ffffff"
    fonte_rot: int = 10
    todos_rotulos: bool = False                   # True: não esconde rótulos que se sobrepõem
    ajuste: str = "entire-view"                   # entire-view | fit-width (listas longas rolam na vertical)
    camada2: dict | None = None                   # eixo duplo: {"campo", "marca", "tamanho" (campo), "cor_campo",
                                                  #  "cor", "espessura"}; o eixo do campo fica sincronizado e oculto.
                                                  #  "escopo": "rows" = linha sobre colunas; "texto" = rótulo da camada
    tamanho_campo: Campo | None = None            # tamanho pela medida (ex.: altura da barra de Gantt na cascata)
    cor_rot: str = "#111111"                      # cor dos rótulos (branco dentro de barras empilhadas escuras)
    larg_cab: list | None = None                  # largura (px) do cabeçalho de cada campo das linhas, fora de tabelas
    mapa: list | None = None                      # mapa preenchido: campos geográficos, do país ao estado
    cor_medida: Campo | None = None               # cor por medida, no degradê (cor clara, cor escura)
    gradiente: tuple = ("#f2a5a2", "#9e1c1c")
    cabecalho: bool = True                        # False: esconde os rótulos das linhas (planilha ao lado de outra)
    alinha: str = "center"                        # left | center | right: texto de número (KPI) e de planilha de texto
    fonte_cab: int | None = None                  # tamanho da letra dos rótulos de linhas e colunas

    @property
    def ordens(self):
        """ordem aceita uma tupla ou uma lista de tuplas (ex.: ordem das barras e ordem das cores empilhadas)."""
        if not self.ordem:
            return []
        return list(self.ordem) if isinstance(self.ordem, list) else [self.ordem]

    def campos(self):
        cs = list(self.linhas) + list(self.colunas) + list(self.detalhe) + list(self.dica)
        cs += [c for c in (self.cor_campo, self.cor_medida, self.texto, self.tamanho_campo) if c is not None]
        cs += self.mapa or []
        cs += [f.campo for f in self.filtros]
        for o in self.ordens:
            cs += [o[0], o[1]]
        if self.linha_ref:
            cs.append(self.linha_ref[0])
        if self.camada2:
            cs += [c for c in (self.camada2["campo"], self.camada2.get("tamanho"), self.camada2.get("cor_campo"),
                               self.camada2.get("texto"))
                   if c is not None]
        vistos, out = set(), []
        for c in cs:
            if c.inst not in vistos:
                vistos.add(c.inst)
                out.append(c)
        return out

    def xml(self, parametros=()):
        f = self.fonte
        cs = self.campos()
        outras = {c.fonte.ds for c in cs} - {f.ds}
        if outras:   # campo de outra fonte (ex.: de uma cópia) fica indefinido no Tableau
            raise ValueError(f"{self.nome}: campos de {outras}, mas a planilha é da fonte {f.ds}")
        formulas = " ".join(getattr(f.col(c.coluna), "formula", "") for c in cs if not c.coluna.endswith("(generated)"))
        usa = [p for p in parametros if p.ref in formulas]
        fonte_param = "\n            <datasource name='Parameters' />" if usa else ""
        dep_param = ("          <datasource-dependencies datasource='Parameters'>" + "".join(p.coluna() for p in usa)
                     + "</datasource-dependencies>\n") if usa else ""
        usados = []
        for c in cs:
            if c.coluna not in usados:
                usados.append(c.coluna)
        dep = "\n".join("            " + col_xml(f.col(u)) for u in usados)
        dep += "\n" + "\n".join("            " + c.instancia_xml() for c in cs)
        vista = "".join(fl.xml() for fl in self.filtros if not getattr(fl, "todas", False))
        for dim, med, dire in self.ordens:   # ordem exigida pelo Tableau: filter, shelf-sorts, slices, aggregation
            vista += f"          <sort class='computed' column='{dim.ref}' direction='{dire}' using='{med.ref}' />\n"
        fatias = [fl.campo for fl in self.filtros if fl.grupo and not getattr(fl, "todas", False)]
        if fatias:
            vista += "          <slices>" + "".join(f"<column>{c.ref}</column>" for c in fatias) + "</slices>\n"
        estilo = [f"<style-rule element='worksheet'><format attr='display-field-labels' scope='rows' "
                  f"value='{'true' if self.tabela else 'false'}' /><format attr='display-field-labels' scope='cols' "
                  f"value='false' /><format attr='background-color' value='{self.fundo}' /></style-rule>",
                  "<style-rule element='gridline'><format attr='line-visibility' scope='cols' value='off' />"
                  "<format attr='line-visibility' scope='rows' value='off' /></style-rule>",
                  f"<style-rule element='table'><format attr='background-color' value='{self.fundo}' /></style-rule>",
                  f"<style-rule element='pane'><format attr='background-color' value='{self.fundo}' />"
                  + ("<format attr='band-size' scope='rows' value='0' />" if self.tabela or not self.cabecalho else "") + "</style-rule>"]
        if self.cor_medida:
            estilo.append(f"<style-rule element='mark'><encoding attr='color' field='{self.cor_medida.ref}' "
                          f"type='custom-interpolated'><color-palette custom='true' name='' type='ordered-sequential'>"
                          + "".join(f"<color>{c}</color>" for c in self.gradiente)
                          + "</color-palette></encoding></style-rule>")
        eixos = "".join(e.xml() for e in self.eixos)
        if self.camada2:
            c2, esc = self.camada2["campo"].ref, self.camada2.get("escopo", "cols")
            eixos += (f"<format attr='display' class='0' field='{c2}' scope='{esc}' value='false' />"
                      f"<encoding attr='space' class='0' field='{c2}' field-type='quantitative' fold='true' scope='{esc}' "
                      f"synchronized='true' type='space' />")
        if eixos:
            estilo.append("<style-rule element='axis'>" + eixos + "</style-rule>")
        if self.linha_ref:
            estilo.append("<style-rule element='refline'><format attr='stroke-color' id='refline0' value='#d62828' />"
                          "<format attr='line-pattern-only' id='refline0' value='dashed' />"
                          "<format attr='color' id='refline0' value='#d62828' />"
                          "<format attr='font-size' id='refline0' value='9' /></style-rule>")
        tam_tab = (self.tabela or {}).get("tam", 11)
        if self.tabela:
            larg = "".join(f"<format attr='width' field='{c.ref}' value='{w}' />"
                           for c, w in zip(self.linhas, self.tabela.get("larg", [])))
            estilo.append(f"<style-rule element='header'><format attr='font-size' value='{tam_tab}' />"
                          f"<format attr='color' value='#111111' /><format attr='band-size' value='0' />{larg}"
                          f"</style-rule>")
            estilo.append(f"<style-rule element='field-labels'><format attr='font-size' value='{tam_tab}' />"
                          f"<format attr='font-weight' value='bold' /><format attr='color' value='#4a4745' /></style-rule>")
        elif not self.kpi:   # rótulos em cinza-texto do padrão (sem isso o Tableau colore alguns)
            tam_cab = f"<format attr='font-size' value='{self.fonte_cab}' />" if self.fonte_cab else ""
            estilo.append(f"<style-rule element='header'>{tam_cab}<format attr='color' value='#4a4745' />" + "".join(
                f"<format attr='width' field='{c.ref}' value='{w}' />" for c, w in zip(self.linhas, self.larg_cab or []))
                + "</style-rule>")
        if self.kpi:
            k = self.kpi
            cor_k = "" if self.cor_campo else f"<format attr='color' value='{k.get('cor', '#ffffff')}' />"
            estilo.append(f"<style-rule element='cell'><format attr='text-align' value='{self.alinha}' />"
                          f"<format attr='font-size' value='{k.get('tam', 28)}' /><format attr='font-family' "
                          f"value='{k.get('fonte', 'Trebuchet MS')}' />{cor_k}</style-rule>")
        elif self.tabela and self.tabela.get("ocultar_medida"):
            estilo.append(f"<style-rule element='cell'><format attr='color' value='{self.fundo}' /></style-rule>")
        elif self.marca == "Text":
            letra = "" if self.cabecalho else (f"<format attr='font-size' value='{self.fonte_rot}' />"
                                               "<format attr='font-family' value='Trebuchet MS' />")
            estilo.append(f"<style-rule element='cell'><format attr='text-align' value='{self.alinha}' />{letra}</style-rule>")
        if self.kpi or not self.cabecalho:
            estilo.append("<style-rule element='header'><format attr='display' value='false' /></style-rule>")
        if not self.cabecalho:   # quem esconde de fato é "label", campo a campo; sem cabeçalho também não há moldura
            dims = [c for c in self.linhas + self.colunas if not c.ref.endswith(":qk]")]
            estilo.append("<style-rule element='label'>" + "".join(
                f"<format attr='display' field='{c.ref}' value='false' />" for c in dims) + "</style-rule>")
            sem = "".join(f"<format attr='stroke-size' scope='{s}' value='0' /><format attr='line-visibility' scope='{s}' value='off' />"
                          for s in ("rows", "cols"))
            estilo += [f"<style-rule element='{e}'>{sem}</style-rule>" for e in ("table-div", "header-div")]
        pane = self._pane()
        linhas = " / ".join(c.ref for c in self.linhas)
        colunas = " / ".join(c.ref for c in self.colunas)
        if len(self.linhas) > 1:
            linhas = f"({linhas})"
        if len(self.colunas) > 1:
            colunas = f"({colunas})"
        if self.camada2:
            if self.camada2.get("escopo") == "rows":
                linhas = f"({self.linhas[0].ref} + {self.camada2['campo'].ref})"
            else:
                colunas = f"({self.colunas[0].ref} + {self.camada2['campo'].ref})"
        ref = ""
        fontes_mapa = ""
        if self.mapa:
            linhas, colunas = f"[{f.ds}].[Latitude (generated)]", f"[{f.ds}].[Longitude (generated)]"
            fontes_mapa = "\n          <mapsources><mapsource name='Tableau' /></mapsources>"
        return f"""    <worksheet name={quoteattr(self.nome)}>
      <table>
        <view>
          <datasources>
            <datasource caption='{f.prefixo + f.nome}' name='{f.ds}' />{fonte_param}
          </datasources>{fontes_mapa}
{dep_param}          <datasource-dependencies datasource='{f.ds}'>
{dep}
          </datasource-dependencies>
{vista}{ref}          <aggregation value='true' />
        </view>
        <style>
          {''.join(estilo)}
        </style>
        <panes>
{pane}
        </panes>
        <rows>{linhas}</rows>
        <cols>{colunas}</cols>
      </table>
      <simple-id uuid='{uid()}' />
    </worksheet>"""

    def _pane(self):
        enc = []
        if self.cor_campo:
            enc.append(f"<color column='{self.cor_campo.ref}' />")
        if self.cor_medida:
            enc.append(f"<color column='{self.cor_medida.ref}' />")
        if self.mapa:
            enc += [f"<lod column='{c.ref}' />" for c in self.mapa]
            enc.append(f"<geometry column='[{self.fonte.ds}].[Geometry (generated)]' />")
        for d in self.detalhe:
            enc.append(f"<lod column='{d.ref}' />")
        for d in self.dica:
            enc.append(f"<tooltip column='{d.ref}' />")
        if self.tamanho_campo:
            enc.append(f"<size column='{self.tamanho_campo.ref}' />")
        if self.texto:
            enc.append(f"<text column='{self.texto.ref}' />")
        fmt = []
        if self.cor:
            fmt.append(f"<format attr='mark-color' value='{self.cor.lower()}' />")
        if self.tamanho:
            fmt.append(f"<format attr='size' value='{self.tamanho}' />")
        if self.rotulos and self.marca != "Text":
            fmt.append("<format attr='mark-labels-show' value='true' />")
            fmt.append(f"<format attr='mark-labels-cull' value='{'false' if self.todos_rotulos else 'true'}' />")
        lab = ""
        if self.kpi and self.texto:
            k = self.kpi
            cor_k = "" if self.cor_campo else f"fontcolor='{k.get('cor', '#ffffff')}' "
            lab = (f"<customized-label><formatted-text><run fontalignment='{ALINHA[self.alinha]}' {cor_k}"
                   f"fontname='{k.get('fonte', 'Trebuchet MS')}' fontsize='{k.get('tam', 28)}'>&lt;{self.texto.ref}&gt;</run>"
                   f"</formatted-text></customized-label>")
        elif self.texto and (self.rotulos or self.marca == "Text"):
            tam = (self.tabela or {}).get("tam", self.fonte_rot)
            al = "" if self.alinha == "center" else f"fontalignment='{ALINHA[self.alinha]}' "
            cor_r = f"fontcolor='{self.cor_rot}' " if self.cor_rot else ""   # None: a cor vem de cor_campo
            lab = (f"<customized-label><formatted-text><run {al}{cor_r}fontname='Trebuchet MS' "
                   f"fontsize='{tam}'>&lt;{self.texto.ref}&gt;</run></formatted-text></customized-label>")
        enc_xml = f"<encodings>{''.join(enc)}</encodings>" if enc else ""
        est = f"<style><style-rule element='mark'>{''.join(fmt)}</style-rule></style>" if fmt else ""
        ref = ""
        if self.linha_ref:
            campo, valor, rotulo = self.linha_ref
            ref = (f"<reference-line axis-column='{campo.ref}' enable-instant-analytics='false' formula='constant' "
                   f"id='refline0' label={quoteattr(rotulo)} label-type='{'custom' if rotulo else 'none'}' "
                   f"scope='per-table' value='{valor}' value-column='{campo.ref}' z-order='1' />")
        vista = "<view><breakdown value='auto' /></view>"
        if not self.camada2:
            return (f"          <pane selection-relaxation-option='selection-relaxation-allow'>{vista}"
                    f"<mark class='{self.marca}' />{enc_xml}{ref}{lab}{est}</pane>")
        c2 = self.camada2
        enc2 = []
        if c2.get("cor_campo"):
            enc2.append(f"<color column='{c2['cor_campo'].ref}' />")
        if c2.get("tamanho"):
            enc2.append(f"<size column='{c2['tamanho'].ref}' />")
        fmt2 = []
        if c2.get("cor"):
            fmt2.append(f"<format attr='mark-color' value='{c2['cor'].lower()}' />")
        if c2.get("espessura"):
            fmt2.append(f"<format attr='size' value='{c2['espessura']}' />")
        lab2 = ""
        if c2.get("texto"):
            enc2.append(f"<text column='{c2['texto'].ref}' />")
            fmt2 += ["<format attr='mark-labels-show' value='true' />", "<format attr='mark-labels-cull' value='false' />"]
            lab2 = (f"<customized-label><formatted-text><run fontcolor='#111111' fontname='Trebuchet MS' "
                    f"fontsize='{self.fonte_rot}'>&lt;{c2['texto'].ref}&gt;</run></formatted-text></customized-label>")
        eixo, um = ("y", self.linhas) if c2.get("escopo") == "rows" else ("x", self.colunas)
        enc2_xml = f"<encodings>{''.join(enc2)}</encodings>" if enc2 else ""
        est2 = f"<style><style-rule element='mark'>{''.join(fmt2)}</style-rule></style>" if fmt2 else ""
        sel = "selection-relaxation-option='selection-relaxation-allow'"
        return (f"          <pane {sel}>{vista}<mark class='Automatic' /></pane>\n"
                f"          <pane id='1' {sel} {eixo}-axis-name='{um[0].ref}'>{vista}"
                f"<mark class='{self.marca}' />{enc_xml}{ref}{lab}{est}</pane>\n"
                f"          <pane id='2' {sel} {eixo}-axis-name='{c2['campo'].ref}'>{vista}"
                f"<mark class='{c2.get('marca', 'GanttBar')}' />{enc2_xml}{lab2}{est2}</pane>")


def kpi(nome, fonte, campo, tam=28, cor="#ffffff", fundo="#111111", filtros=(), letra="Trebuchet MS", **kw):
    """Número grande ou frase sozinha (o rótulo fica no fundo da página). letra: "Georgia" nos títulos."""
    k = {"tam": tam, "cor": cor} | ({} if letra == "Trebuchet MS" else {"fonte": letra})
    return Planilha(nome, fonte, marca="Text", texto=campo, kpi=k, fundo=fundo, filtros=list(filtros), **kw)


# ---------------------------------------------------------------- painéis
SEM_BORDA = ("<zone-style><format attr='border-color' value='#000000' /><format attr='border-style' value='none' />"
             "<format attr='border-width' value='0' /><format attr='margin' value='0' /></zone-style>")


def _u(v, total):
    return round(v * 100000 / total)


def _ret(x0, y0, x1, y1):
    return f"h='{_u(y1 - y0, H)}' w='{_u(x1 - x0, W)}' x='{_u(x0, W)}' y='{_u(y0, H)}'"


@dataclass
class Painel:
    chave: str
    titulo: str              # nome da aba no Tableau
    fundo: Path              # PNG do fundo
    zonas: list = field(default_factory=list)
    acoes: list = field(default_factory=list)

    def planilha(self, p: Planilha, ret):
        self.zonas.append(("planilha", p, ret))

    def filtro(self, p: Planilha, campo: Campo, ret, modo="dropdown", tudo=True):
        """Controle de filtro do campo (a planilha p tem que ter o filtro)."""
        self.zonas.append(("filtro", (p, campo, modo, tudo), ret))

    def botao(self, destino: str, ret):
        self.zonas.append(("botao", destino, ret))

    def parametro(self, p: Parametro, ret):
        self.zonas.append(("parametro", p, ret))

    def acao(self, origem: Planilha, campo: Campo, p: Parametro):
        """Clicar numa marca da planilha grava o valor do campo no parâmetro."""
        self.acoes.append((origem, campo, p))

    def link(self, origem: Planilha, campo: Campo, rotulo: str):
        """Clicar numa marca da planilha abre o endereço do campo (texto com a URL) no navegador."""
        self.acoes.append((origem, campo, rotulo))


def _painel_xml(pn: Painel, janelas):
    ids = iter(range(3, 400))
    soltas = []
    for tipo, obj, ret in pn.zonas:
        if tipo == "planilha":
            soltas.append(f"<zone {_ret(*ret)} id='{next(ids)}' name={quoteattr(obj.nome)} show-title='false'>"
                          f"{SEM_BORDA}</zone>")
        elif tipo == "filtro":
            p, campo, modo, tudo = obj
            sem_tudo = "" if tudo else " show-all='false'"
            soltas.append(f"<zone {_ret(*ret)} id='{next(ids)}' mode='{modo}' name={quoteattr(p.nome)} "
                          f"param='{campo.ref}'{sem_tudo} show-title='false' type-v2='filter' values='database'>{SEM_BORDA}</zone>")
        elif tipo == "parametro":
            modo = "compact" if obj.opcoes is not None else "type_in"
            soltas.append(f"<zone {_ret(*ret)} id='{next(ids)}' mode='{modo}' param='{obj.ref}' "
                          f"type-v2='paramctrl'>{SEM_BORDA}</zone>")
        elif tipo == "botao":
            # o Tableau ignora a transparência da fonte: o texto (1 pt) leva a cor do fundo para não virar um ponto
            cor_txt = "#111111" if ret[1] < 72 else "#e3dfdb"
            soltas.append(f"<zone {_ret(*ret)} id='{next(ids)}' type-v2='dashboard-object'>"
                          f"<button action='tabdoc:goto-sheet window-id=&quot;{janelas[obj]}&quot;' button-type='text'>"
                          f"<button-visual-state><caption> </caption><button-caption-font-style fontcolor='{cor_txt}' fontname='Tableau Bold' "
                          f"fontsize='1' /><format attr='background-color' value='#ffffff00' /></button-visual-state>"
                          f"</button></zone>")
    corpo = "\n        ".join(soltas)
    return f"""    <dashboard name={quoteattr(pn.titulo)}>
      <style />
      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          <zone h='100000' id='2' is-scaled='1' param={quoteattr(Path(pn.fundo).as_posix())} type-v2='bitmap' w='100000' x='0' y='0'>{SEM_BORDA}</zone>
        </zone>
        {corpo}
      </zones>
      <simple-id uuid='{uid()}' />
    </dashboard>"""


MANIFESTO = "".join(f"<{t} />" for t in [
    "AccessibleZoneTabOrder", "AnimationOnByDefault", "AutoCreateAndUpdateDSDPhoneLayouts", "BasicButtonObject",
    "BasicButtonObjectTextSupport", "IntuitiveSorting", "IntuitiveSorting_SP2", "MarkAnimation",
    "ObjectModelEncapsulateLegacy", "ObjectModelExtractV2", "ObjectModelTableType", "SchemaViewerObjectModel",
    "SetMembershipControl", "SheetIdentifierTracking", "VConnDownstreamExtractsWithWarnings",
    "WindowsPersistSimpleIdentifiers"])

CARTOES = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' />"
           "<card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' />"
           "</strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' />"
           "</strip></edge></cards>")


def _compartilhados(planilhas):
    """Filtros com todas=True viram <shared-views>: valem para todas as planilhas da fonte."""
    por_fonte = {}
    for p in planilhas:
        for fl in p.filtros:
            if getattr(fl, "todas", False):
                por_fonte.setdefault(fl.campo.fonte.ds, {})[fl.campo.inst] = fl
    if not por_fonte:
        return ""
    vs = []
    for ds, fls in por_fonte.items():
        f = next(iter(fls.values())).campo.fonte
        usados = []
        for fl in fls.values():
            if fl.campo.coluna not in usados:
                usados.append(fl.campo.coluna)
        dep = "".join(col_xml(f.col(u)) for u in usados) + "".join(fl.campo.instancia_xml() for fl in fls.values())
        filtros = "".join(fl.xml().strip() for fl in fls.values())
        vs.append(f"    <shared-view name='{ds}'><datasources><datasource caption='{f.prefixo + f.nome}' name='{ds}' />"
                  f"</datasources><datasource-dependencies datasource='{ds}'>{dep}</datasource-dependencies>"
                  f"{filtros}</shared-view>")
    return "  <shared-views>\n" + "\n".join(vs) + "\n  </shared-views>\n"


def gerar(saida: Path, fontes, paineis, locale=None, parametro=None):
    """Grava o .twb com as fontes, todas as planilhas usadas nos painéis e os painéis (o primeiro abre).
    locale: formato dos números e datas da pasta (ex.: "en_US"); None = o do Windows."""
    janelas = {pn.chave: uid() for pn in paineis}
    planilhas, vistas = [], set()
    for pn in paineis:
        for tipo, obj, _ in pn.zonas:
            if tipo == "planilha" and obj.nome not in vistas:
                vistas.add(obj.nome)
                planilhas.append(obj)
    jan = [f"    <window class='worksheet' hidden='true' name={quoteattr(p.nome)}>{CARTOES}"
           f"<simple-id uuid='{uid()}' /></window>" for p in planilhas]
    for i, pn in enumerate(paineis):
        vps = "".join(f"<viewpoint name={quoteattr(obj.nome)}><zoom type='{obj.ajuste}' /></viewpoint>"
                      for tipo, obj, _ in pn.zonas if tipo == "planilha")
        maxi = " maximized='true'" if i == 0 else ""
        jan.append(f"    <window class='dashboard'{maxi} name={quoteattr(pn.titulo)}>"
                   f"<viewpoints>{vps}</viewpoints><active id='-1' /><simple-id uuid='{janelas[pn.chave]}' /></window>")
    params = [] if parametro is None else (parametro if isinstance(parametro, list) else [parametro])
    acoes = []
    for pn in paineis:
        for origem, campo, p in pn.acoes:
            if isinstance(p, str):
                acoes.append(f"    <action caption={quoteattr(p)} name='[Action{len(acoes) + 1}]'>"
                             f"<activation auto-clear='true' type='on-select' /><source dashboard={quoteattr(pn.titulo)} "
                             f"type='sheet' worksheet={quoteattr(origem.nome)} /><link caption={quoteattr(p)} "
                             f"delimiter=',' escape='\\' expression={quoteattr('<' + campo.ref + '>')} include-null='true' "
                             f"multi-select='false' url-escape='false' /></action>")
                continue
            acoes.append(f"    <edit-parameter-action caption='{escape(p.legenda)}' name='[Action{len(acoes) + 1}]'>"
                         f"<activation type='on-select' /><source dashboard={quoteattr(pn.titulo)} type='sheet' "
                         f"worksheet={quoteattr(origem.nome)} /><agg-type type='attr' /><clear-option type='do-nothing' value='s:LROOT:' />"
                         f"<params><param name='source-field' value='{campo.ref}' /><param name='target-parameter' "
                         f"value='{p.ref}' /></params></edit-parameter-action>")
    acoes.sort(key=lambda x: "<edit-parameter-action" in x)   # o esquema pede os links antes
    acoes_xml = "  <actions>\n" + "\n".join(acoes) + "\n  </actions>\n" if acoes else ""
    tem_param = any(not isinstance(a[2], str) for pn in paineis for a in pn.acoes)
    manifesto = MANIFESTO + ("<ParameterAction /><ParameterActionClearSelection />" if tem_param else "")
    xml = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook{f" locale='{locale}'" if locale else ""} original-version='18.1' source-build='2026.3.2 (20263.26.1120.1648)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>{manifesto}</document-format-change-manifest>
  <preferences />
  <style>
    <style-rule element='all'>
      <format attr='font-family' value='Trebuchet MS' />
    </style-rule>
  </style>
  <datasources>
{_parametros_xml(params) + chr(10) if params else ""}{chr(10).join(fonte_xml(f) for f in fontes)}
  </datasources>
{_compartilhados(planilhas)}{acoes_xml}  <worksheets>
{chr(10).join(p.xml(params) for p in planilhas)}
  </worksheets>
  <dashboards>
{chr(10).join(_painel_xml(pn, janelas) for pn in paineis)}
  </dashboards>
  <windows>
{chr(10).join(jan)}
  </windows>
</workbook>
"""
    saida.write_text(xml, encoding="utf-8")
    try:   # confere contra o esquema do Tableau (precisa de lxml e do Tableau Public instalado)
        from validar_twb import validar
        erros = validar(saida)
    except (ImportError, FileNotFoundError, StopIteration, ValueError) as ex:
        print("esquema do Tableau não conferido:", ex)
    else:
        for er in erros[:10]:
            print(f"  ERRO linha {er.line}: {er.message[:200]}")
        print(f"esquema do Tableau: {len(erros)} erro(s)")
    return saida
