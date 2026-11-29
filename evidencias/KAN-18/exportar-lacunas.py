"""Freeze a completed gap window against the previous immutable publications."""
import argparse
import subprocess
from importlib import import_module
from pathlib import Path

exporter = import_module("exportar-lotes-08-10")
validator = import_module("verificar-lote10")
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
BASELINE = (
    ("01-03", 1, 3), ("5-10", 5, 10), ("12-14", 12, 14), ("16-25", 16, 25),
    ("27-38", 27, 38), ("40-41", 40, 41), ("43-45", 43, 45),
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("window", choices=[item[0] for item in BASELINE])
    parser.add_argument("root", type=Path)
    parser.add_argument("upstream", type=Path)
    args = parser.parse_args()
    index = next(i for i, item in enumerate(BASELINE) if item[0] == args.window)
    _, first, last = BASELINE[index]
    lot = str(11 + index)
    additions = []
    published = list(validator.PUBLICATIONS)
    for number in range(8, 11 + index):
        name = f"congelado-expansao-lote-{number:02}"
        folder = HERE / name
        if number >= 11 and not folder.is_dir():
            continue
        relative = folder.relative_to(BASE).as_posix()
        commit = subprocess.check_output(["git", "-C", str(BASE), "log", "-1", "--format=%H", "--", relative],
                                         text=True).strip()
        assert len(commit) == 40 and folder.is_dir(), name
        additions.append((f"{number:02}", folder, commit))
        if number >= 11:
            published.append(name)
    run = args.root.resolve() / f"lacunas-{args.window}"
    out = HERE / f"congelado-expansao-lote-{lot}"
    exporter.main(lot, run, args.upstream.resolve(), out, custom_targets=tuple(range(first, last + 1)),
                  custom_prior=additions)
    manifest = exporter.common.manifest_data(out / "manifesto.json")
    validator.main(HERE, publications=(*published, out.name), expected=manifest["cobertura"]["soma_com_base"],
                   positions=manifest["cobertura"]["posicoes_delta"])


if __name__ == "__main__":
    main()
