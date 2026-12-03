from verificador.sync import pull, push_files

CLOUD = ["data/history.csv", "data/snapshots/a.json", "data/seen_promos.json", "data/cloud_state.json"]
LOCAL = ["config.toml", "data/milhas_programas.csv", "data/milhas_historico.csv", "data/outras_fontes.csv"]


def fill(root, text):
    for name in CLOUD + LOCAL:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def read(root, names):
    return {(root / n).read_text(encoding="utf-8") for n in names}


def test_pull_copies_only_what_the_cloud_owns(tmp_path):
    private, project = tmp_path / "private", tmp_path / "project"
    fill(private, "nuvem")
    fill(project, "local")

    copied = pull(str(private), str(project))

    assert sorted(copied) == sorted(CLOUD)
    assert read(project, CLOUD) == {"nuvem"} and read(project, LOCAL) == {"local"}


def test_push_copies_only_what_the_computer_owns(tmp_path):
    private, project = tmp_path / "private", tmp_path / "project"
    fill(private, "nuvem")
    fill(project, "local")

    copied = push_files(str(project), str(private))

    assert sorted(copied) == sorted(LOCAL)
    assert read(private, LOCAL) == {"local"} and read(private, CLOUD) == {"nuvem"}


def test_a_missing_source_file_does_not_erase_the_destination(tmp_path):
    private, project = tmp_path / "private", tmp_path / "project"
    private.mkdir()
    fill(project, "local")

    assert pull(str(private), str(project)) == []
    assert read(project, CLOUD) == {"local"}
