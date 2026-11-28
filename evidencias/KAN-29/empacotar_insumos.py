"""Empacota os insumos T0 auditaveis da janela 57-60 (KAN-29) em formato duravel com SHA-256."""
import argparse
import gzip
import hashlib
import json
import shutil
from pathlib import Path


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


def package_t0_window(t0_dir: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=False)

    raw_hashes = {}

    def record_raw(rel: str) -> Path:
        src = t0_dir / rel
        raw_hashes[rel] = sha256_file(src)
        return src

    manifest_src = record_raw("coleta_t0_manifesto.json")
    shutil.copy2(manifest_src, out_dir / "coleta_t0_manifesto.json")
    win_manifest = json.loads(manifest_src.read_text(encoding="utf-8"))

    for incident in win_manifest.get("incidents", []):
        if ("detail" in incident or incident.get("source_ref") !=
                f"evidencias/KAN-29/local/{t0_dir.name}/{incident['label']}/"):
            raise ValueError("Incidente sem referência relativa ou com conteúdo bruto")
        label = incident["label"]
        for name, expected in incident.get("artifact_sha256", {}).items():
            if sha256_file(record_raw(f"{label}/{name}")) != expected:
                raise ValueError(f"Hash de incidente divergente: {label}/{name}")

    for att in win_manifest["attempts"]:
        label = att["label"]
        for name, expected in att.get("derived_sha256", {}).items():
            if sha256_file(record_raw(f"{label}/derivados/{name}")) != expected:
                raise ValueError(f"Hash de derivado divergente: {label}/{name}")
        (out_dir / label / "derivados").mkdir(parents=True, exist_ok=True)
        shutil.copy2(record_raw(f"{label}/derivados/resumo.json"), out_dir / label / "derivados" / "resumo.json")
        shutil.copy2(record_raw(f"{label}/derivados/t0_runs.csv"), out_dir / label / "derivados" / "t0_runs.csv")
        res_csv = record_raw(f"{label}/derivados/t0_results.csv")
        write_gz_deterministic(out_dir / label / "derivados" / "t0_results.csv.gz", res_csv.read_bytes())

    durable_hashes = {}
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.name != "manifesto-insumos.json":
            rel = path.relative_to(out_dir).as_posix()
            durable_hashes[rel] = sha256_file(path)

    (out_dir / ".gitattributes").write_bytes(
        b"*.json -text whitespace=cr-at-eol\n*.csv -text whitespace=cr-at-eol\n*.gz binary\n"
    )

    manifest = {
        "ticket": "KAN-29",
        "kind": "durable_t0_window_inputs",
        "source_dir_name": t0_dir.name,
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
    parser.add_argument("t0_dir", type=Path)
    parser.add_argument("out_dir", type=Path)
    args = parser.parse_args()
    manifest_path = package_t0_window(args.t0_dir, args.out_dir)
    print(f"Wrote {manifest_path}")


if __name__ == "__main__":
    main()
