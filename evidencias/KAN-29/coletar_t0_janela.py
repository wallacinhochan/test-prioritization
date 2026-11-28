"""Coleta em serie T0 instrumentado (piloto-surefire.sh + RastroJUnit) para posicoes KAN-10."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
KAN23_COLETA = ROOT / "evidencias" / "KAN-23" / "coleta"
COMMITS_CSV = ROOT / "evidencias" / "KAN-10" / "commits.csv"
IMAGE = "test-prioritization/commons-lang:kan13"


class RevisionFailure(RuntimeError):
    def __init__(self, kind, detail, exit_code):
        super().__init__(detail)
        self.kind = kind
        self.exit_code = exit_code


def git_env():
    env = os.environ.copy()
    env.setdefault("GIT_CONFIG_COUNT", "1")
    env.setdefault("GIT_CONFIG_KEY_0", "safe.directory")
    env.setdefault("GIT_CONFIG_VALUE_0", "*")
    return env


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_image():
    raw = subprocess.check_output(["docker", "image", "inspect", IMAGE], text=True)
    info = json.loads(raw)[0]
    base_label = info["Config"]["Labels"].get("org.opencontainers.image.base.name", "")
    if info["Os"] != "linux" or info["Architecture"] != "amd64" or "@sha256:" not in base_label:
        raise RuntimeError(f"Imagem {IMAGE} incompativel: {info['Os']}/{info['Architecture']} {base_label}")
    return info["Id"], base_label


def load_positions():
    by_pos = {}
    with COMMITS_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            by_pos[int(row["position"])] = row["commit_sha"]
    return by_pos


def compile_collector(image_id: str, junit_dir: Path, out_dir: Path):
    needed = [
        junit_dir / "junit-platform-commons" / "1.13.4" / "junit-platform-commons-1.13.4.jar",
        junit_dir / "junit-platform-engine" / "1.13.4" / "junit-platform-engine-1.13.4.jar",
        junit_dir / "junit-platform-launcher" / "1.13.4" / "junit-platform-launcher-1.13.4.jar",
    ]
    for p in needed:
        if not p.is_file():
            raise FileNotFoundError(f"JAR JUnit ausente: {p}")
    jars_dir = out_dir / "launcher-jars"
    jars_dir.mkdir(parents=True, exist_ok=True)
    for jar in needed:
        shutil.copy2(jar, jars_dir / jar.name)

    collector = out_dir / "coletor-classes"
    collector.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "docker", "run", "--rm", "--platform", "linux/amd64",
        "--mount", f"type=bind,source={KAN23_COLETA.resolve()},target=/src,readonly",
        "--mount", f"type=bind,source={jars_dir.resolve()},target=/jars,readonly",
        "--mount", f"type=bind,source={collector.resolve()},target=/out",
        image_id,
        "sh", "-c",
        "javac -cp '/jars/*' -d /out /src/RastroJUnit.java && cp -R /src/META-INF /out/",
    ], check=True)
    return collector


def collect_one(pos: int, sha: str, image_id: str, source_repo: Path, collector: Path, out_root: Path):
    if pos == 96:
        raise ValueError("Holdout 96 proibido nesta coleta")
    label = f"pos-{pos:03d}"
    attempt_dir = out_root / label
    evidencia = attempt_dir / "evidencia"
    evidencia.mkdir(parents=True, exist_ok=False)
    tar_path = attempt_dir / "fonte.tar"
    subprocess.run(
        ["git", "-C", str(source_repo), "archive", "--format=tar", f"--output={tar_path}", sha],
        check=True, env=git_env(),
    )
    archive_sha = sha256_file(tar_path)

    cmd = [
        "docker", "run", "--rm", "--platform", "linux/amd64",
        "--mount", f"type=bind,source={tar_path.resolve()},target=/fonte.tar,readonly",
        "--mount", f"type=bind,source={collector.resolve()},target=/coletor,readonly",
        "--mount", f"type=bind,source={evidencia.resolve()},target=/evidencia",
        "--mount", f"type=bind,source={KAN23_COLETA.resolve()},target=/roteiros,readonly",
        image_id,
        "sh", "/roteiros/piloto-surefire.sh",
    ]
    start = datetime.now(timezone.utc)
    log_path = attempt_dir / "maven.log"
    with log_path.open("wb") as fh:
        proc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
    finish = datetime.now(timezone.utc)

    meta = {
        "label": label,
        "position": pos,
        "sha": sha,
        "image": image_id,
        "archive_sha256": archive_sha,
        "start": start.isoformat(),
        "finish": finish.isoformat(),
        "exit_code": proc.returncode,
    }
    (attempt_dir / "tentativa.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[{label} {sha[:7]}] exit={proc.returncode} wall_host={(finish - start).total_seconds():.2f}s", flush=True)
    if proc.returncode in (125, 126, 127) or proc.returncode < 0:
        raise RuntimeError(f"Docker/executor interrompido, código {proc.returncode}")
    if not (evidencia / "surefire-exit.tsv").is_file():
        log = log_path.read_text(encoding="utf-8", errors="replace")
        if re.search(r"No space left on device|Temporary failure in name resolution", log, re.I):
            raise RuntimeError("Infraestrutura indisponível; consulte maven.log")
        raise RevisionFailure("build_or_run_incomplete", "Executor não fechou a suíte Surefire",
                              proc.returncode)
    missing = [name for name in ("eventos.tsv", "eventos.tsv.clock.tsv", "marcos.tsv")
               if not (evidencia / name).is_file()]
    if missing:
        raise RevisionFailure("missing_evidence", f"Evidência ausente: {', '.join(missing)}",
                              proc.returncode)
    derived = attempt_dir / "derivados"
    source_ref = f"evidencias/KAN-29/local/{out_root.name}/{label}/derivados/resumo.json"
    with (attempt_dir / "reconciliacao.log").open("wb") as log:
        reconciled = subprocess.run([
            sys.executable, "-B", str(KAN23_COLETA / "reconciliar_t0.py"),
            str(evidencia), str(derived), "--kan15-source-ref", source_ref, "--revision-error-exit",
        ], stdout=log, stderr=subprocess.STDOUT)
    if reconciled.returncode == 20:
        raise RevisionFailure("reconciliation_incomplete", "Rastro, relógio ou relatórios não conciliados",
                              proc.returncode)
    reconciled.check_returncode()
    resumo = json.loads((derived / "resumo.json").read_text(encoding="utf-8"))
    meta["execution_classification"] = resumo["execution_classification"]
    meta["derived_available_locally_at"] = datetime.now(timezone.utc).isoformat()
    meta["reconciliation_summary"] = {
        "xml_cases": resumo["xml_cases"],
        "matched_cases": resumo["matched_cases"],
        "methods_with_start": resumo["methods_with_start"],
        "methods_with_duration": resumo["methods_with_duration"],
        "gaps": resumo["gaps"],
        "maven_totals": resumo.get("maven_totals"),
        "clock": resumo["clock"],
    }
    meta["derived_sha256"] = {
        p.name: sha256_file(p) for p in sorted(derived.iterdir()) if p.is_file()
    }
    return meta


def save_checkpoint(out_root, manifest):
    checkpoint = out_root / "coleta_t0_manifesto.tmp"
    checkpoint.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    checkpoint.replace(out_root / "coleta_t0_manifesto.json")


def collect_window(manifest, by_pos, image_id, fonte, collector, out_root):
    manifest["incidents"] = []
    save_checkpoint(out_root, manifest)
    for pos in manifest["positions"]:
        sha = by_pos[pos]
        attempt = {"position": pos, "sha": sha, "label": f"pos-{pos:03d}",
                   "source_ref": f"evidencias/KAN-29/local/{out_root.name}/pos-{pos:03d}/",
                   "started_at": datetime.now(timezone.utc).isoformat()}
        manifest["in_progress"] = attempt
        save_checkpoint(out_root, manifest)
        try:
            manifest["attempts"].append(collect_one(pos, sha, image_id, fonte, collector, out_root))
        except BaseException as error:
            revision = isinstance(error, RevisionFailure)
            manifest["incidents"].append({
                **attempt, "status": "failed_revision" if revision else "blocked_system",
                "kind": error.kind if revision else type(error).__name__,
                "exit_code": error.exit_code if revision else None,
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "artifact_sha256": {name: sha256_file(out_root / attempt["label"] / name)
                                    for name in ("tentativa.json", "maven.log", "reconciliacao.log")
                                    if (out_root / attempt["label"] / name).is_file()},
            })
            print(f"[{attempt['label']}] {error}", file=sys.stderr, flush=True)
            if not revision:
                raise
        finally:
            manifest.pop("in_progress")
            save_checkpoint(out_root, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", help="Novo diretorio sob evidencias/KAN-29/local/")
    parser.add_argument("--posicoes", type=int, nargs="+", default=[57, 58, 59, 60])
    parser.add_argument("--fonte", type=Path, default=ROOT.parent / "KAN-10-upstream.git")
    parser.add_argument(
        "--junit-dir", type=Path,
        default=Path.home() / ".m2" / "repository" / "org" / "junit" / "platform",
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.run_id):
        parser.error("run_id invalido")
    if 96 in args.posicoes:
        parser.error("Holdout 96 nao permitido")
    by_pos = load_positions()
    if len(set(args.posicoes)) != len(args.posicoes) or any(p not in by_pos for p in args.posicoes):
        parser.error("Posições inválidas ou repetidas")

    out_root = BASE / "local" / args.run_id
    out_root.mkdir(parents=True, exist_ok=False)
    image_id, base_label = inspect_image()
    collector = compile_collector(image_id, args.junit_dir, out_root)

    manifest = {
        "ticket": "KAN-29",
        "data_kind": "instrumented_technical_t0_window",
        "run_id": args.run_id,
        "image_id": image_id,
        "image_base_label": base_label,
        "configuration": {
            "platform": "linux/amd64",
            "timezone": "UTC",
            "maven_cache_initial": "cold",
            "surefire_forks": 1,
            "junit_parallel": False,
            "executor": "piloto-surefire.sh/full-suite",
            "wall_interval": "prepare_start through reports_finish in container",
        },
        "positions": args.posicoes,
        "attempts": [],
    }
    collect_window(manifest, by_pos, image_id, args.fonte, collector, out_root)
    print(f"T0 WINDOW DONE: {out_root}")


if __name__ == "__main__":
    main()
