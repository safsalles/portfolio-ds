"""Arquivos JSON que sobrevivem a uma interrupção no meio da gravação."""
import json
import os
from pathlib import Path


def gravar_json(arquivo: Path, dados: object) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    provisorio = arquivo.with_suffix(".tmp")
    provisorio.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    os.replace(provisorio, arquivo)


def ler_json(arquivo: Path) -> object | None:
    """None se o arquivo não existe ou está corrompido (conta como fora do cache)."""
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None
