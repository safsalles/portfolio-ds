"""Copia os dados entre o repositorio privado (nuvem) e este projeto. Cada arquivo tem um so dono.

Uso:  python -m verificador.sync <pasta do repositorio privado> <pasta do projeto>
"""
import shutil
import sys
from pathlib import Path

CLOUD_OWNED = ("data/history.csv", "data/snapshots", "data/seen_promos.json", "data/cloud_state.json")
LOCAL_OWNED = ("config.toml", "data/milhas_programas.csv", "data/milhas_historico.csv", "data/outras_fontes.csv")


def _copy(source: Path, destination: Path, names: tuple[str, ...]) -> list[str]:
    copied: list[str] = []
    for name in names:
        origin = source / name
        files = sorted(origin.glob("*")) if origin.is_dir() else [origin]
        for file in files:
            if not file.is_file():
                continue  # o que falta na origem nao apaga o destino
            relative = file.relative_to(source).as_posix()
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, target)
            copied.append(relative)
    return copied


def pull(private_dir: str, project_dir: str) -> list[str]:
    return _copy(Path(private_dir), Path(project_dir), CLOUD_OWNED)


def push_files(project_dir: str, private_dir: str) -> list[str]:
    return _copy(Path(project_dir), Path(private_dir), LOCAL_OWNED)


def main() -> int:
    private_dir, project_dir = sys.argv[1], sys.argv[2]
    print(f"Recebidos da nuvem: {len(pull(private_dir, project_dir))} arquivo(s).")
    print(f"Enviados para a nuvem: {len(push_files(project_dir, private_dir))} arquivo(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
