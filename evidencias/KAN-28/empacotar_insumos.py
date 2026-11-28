"""Empacota os insumos auditaveis da rodada fisica KAN-28 em formato duravel com SHA-256."""
import argparse
import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path.insert(0, str(ROOT / "evidencias" / "KAN-23" / "coleta"))

from validar import validar as validar_rastro

SUREFIRE_RUNS = ("t0-49", "t0-50", "t1-surefire-50")
ORDERED_RUNS = ("t1-ordenado-50", "t2-ordenado-50", "t3-ordenado-50")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_gz_deterministic(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as gz:
            gz.write(data)


def package_rodada(rodada_dir: Path, out_dir: Path) -> Path:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_hashes = {}

    def record_raw(rel: str) -> Path:
        src = rodada_dir / rel
        raw_hashes[rel] = sha256_file(src)
        return src

    # Top-level manifest
    src_exec = record_raw("execucao_manifesto.json")
    shutil.copy2(src_exec, out_dir / "execucao_manifesto.json")

    for run_name in SUREFIRE_RUNS:
        (out_dir / run_name / "derivados").mkdir(parents=True, exist_ok=True)
        shutil.copy2(record_raw(f"{run_name}/tentativa.json"), out_dir / run_name / "tentativa.json")
        shutil.copy2(record_raw(f"{run_name}/derivados/resumo.json"), out_dir / run_name / "derivados" / "resumo.json")

        metodos_src = record_raw(f"{run_name}/derivados/metodos.json")
        write_gz_deterministic(out_dir / run_name / "derivados" / "metodos.json.gz", metodos_src.read_bytes())

        inv_src = record_raw(f"{run_name}/derivados/invocacoes.json")
        invocacoes = json.loads(inv_src.read_text(encoding="utf-8"))
        by_method_end = {}
        for inv in invocacoes:
            if inv["outcome"] != "skip" and inv["end_ns"] is not None:
                m = inv["method"]
                by_method_end[m] = max(by_method_end.get(m, -1), int(inv["end_ns"]))
        ends_bytes = (json.dumps(by_method_end, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        write_gz_deterministic(out_dir / run_name / "derivados" / "ultimos_fins_ns.json.gz", ends_bytes)

        if run_name in ("t0-49", "t0-50"):
            shutil.copy2(record_raw(f"{run_name}/derivados/t0_runs.csv"), out_dir / run_name / "derivados" / "t0_runs.csv")
            res_csv = record_raw(f"{run_name}/derivados/t0_results.csv")
            write_gz_deterministic(out_dir / run_name / "derivados" / "t0_results.csv.gz", res_csv.read_bytes())

        (out_dir / run_name / "evidencia").mkdir(parents=True, exist_ok=True)
        ev_src = record_raw(f"{run_name}/evidencia/eventos.tsv")
        plano = validar_rastro(ev_src)
        (out_dir / run_name / "evidencia" / "plano_validado.json").write_text(
            json.dumps(plano, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    for run_name in ORDERED_RUNS:
        (out_dir / run_name / "evidencia").mkdir(parents=True, exist_ok=True)
        shutil.copy2(record_raw(f"{run_name}/tentativa.json"), out_dir / run_name / "tentativa.json")
        shutil.copy2(record_raw(f"{run_name}/evidencia/eventos.tsv.clock.tsv"), out_dir / run_name / "evidencia" / "eventos.tsv.clock.tsv")
        shutil.copy2(record_raw(f"{run_name}/evidencia/marcos.tsv"), out_dir / run_name / "evidencia" / "marcos.tsv")

        resumo_ord = record_raw(f"{run_name}/evidencia/resumo_ordenado.tsv")
        write_gz_deterministic(out_dir / run_name / "evidencia" / "resumo_ordenado.tsv.gz", resumo_ord.read_bytes())

        ev_src = record_raw(f"{run_name}/evidencia/eventos.tsv")
        plano = validar_rastro(ev_src)
        (out_dir / run_name / "evidencia" / "plano_validado.json").write_text(
            json.dumps(plano, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    durable_hashes = {}
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.name != "manifesto-insumos.json":
            rel = path.relative_to(out_dir).as_posix()
            durable_hashes[rel] = sha256_file(path)

    manifest = {
        "ticket": "KAN-28",
        "kind": "durable_physical_validation_inputs",
        "source_dir_name": rodada_dir.name,
        "arquivos_duraveis_sha256": durable_hashes,
        "arquivos_brutos_origem_sha256": raw_hashes,
    }
    manifest_path = out_dir / "manifesto-insumos.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rodada_dir", type=Path)
    parser.add_argument("out_dir", type=Path)
    args = parser.parse_args()
    manifest_path = package_rodada(args.rodada_dir, args.out_dir)
    print(f"Wrote {manifest_path}")


if __name__ == "__main__":
    main()
