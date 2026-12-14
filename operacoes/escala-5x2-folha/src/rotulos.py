"""Rótulos das categorias da PNAD Contínua usadas no projeto.
Fonte: dicionário oficial do IBGE (dicionario_PNADC_microdados_trimestral.xls);
tests/test_rotulos.py confere este arquivo contra o dicionário.
"""

# VD4010: grupamento de atividade principal do empreendimento (trabalho principal)
SETORES = {
    "01": "Agricultura, pecuária, produção florestal, pesca e aquicultura",
    "02": "Indústria geral",
    "03": "Construção",
    "04": "Comércio, reparação de veículos automotores e motocicletas",
    "05": "Transporte, armazenagem e correio",
    "06": "Alojamento e alimentação",
    "07": "Informação, comunicação e atividades financeiras, imobiliárias, profissionais e administrativas",
    "08": "Administração pública, defesa e seguridade social",
    "09": "Educação, saúde humana e serviços sociais",
    "10": "Outros Serviços",
    "11": "Serviços domésticos",
    "12": "Atividades mal definidas",
}

# VD4009: posição na ocupação e categoria do emprego no trabalho principal
POSICOES = {
    "01": "Empregado no setor privado com carteira de trabalho assinada",
    "02": "Empregado no setor privado sem carteira de trabalho assinada",
    "03": "Trabalhador doméstico com carteira de trabalho assinada",
    "04": "Trabalhador doméstico sem carteira de trabalho assinada",
    "05": "Empregado no setor público com carteira de trabalho assinada",
    "06": "Empregado no setor público sem carteira de trabalho assinada",
    "07": "Militar e servidor estatutário",
    "08": "Empregador",
    "09": "Conta-própria",
    "10": "Trabalhador familiar auxiliar",
}
