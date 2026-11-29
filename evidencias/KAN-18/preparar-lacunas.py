"""Prepare one unchecked gap window from the validated coverage at origin/main."""
import argparse
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
common = import_module("congelar-expansao")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("upstream", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    parser.add_argument("--serie", action="store_true")
    args = parser.parse_args()
    positions = tuple(range(args.start, args.end + 1))
    audit = common.rows(HERE / "congelado-expansao-lote-10/disponibilidade.csv")
    assert positions and all(1 <= pos <= 100 and audit[pos - 1]["holdout"] == "false" and
                             audit[pos - 1]["estado_selecao"] == "indisponivel" for pos in positions)
    import_module("preparar-incremento").main(args.upstream.resolve(), args.output.resolve(),
                                             targets=positions, adaptar=True, executar=False)
    if args.serie:
        runner = args.output / "rodar.sh"
        helpers, _ = runner.read_text(encoding="utf-8").split("printf 'fase,ns,rc", 1)
        collector = (HERE / "coletar-lacunas.sh").read_text(encoding="utf-8-sig")
        runner.write_text(helpers + collector, encoding="utf-8", newline="\n")
        (args.output / "targets.txt").write_text("".join(f"{pos}\n" for pos in positions),
                                                  encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
