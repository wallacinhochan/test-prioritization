"""Consolida dados T0-T3 da KAN-29 no contrato KAN-15 0.1.0 e calcula RQ1/RQ2/APFDc."""
import argparse
import csv
import gzip
import hashlib
import inspect
import json
import platform
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path.insert(0, str(ROOT / "evidencias" / "KAN-22"))
sys.path.insert(0, str(ROOT / "evidencias" / "KAN-23"))
sys.path.insert(0, str(ROOT / "src"))

import replay as kan22_replay
import simular as kan23_simular
from test_prioritization.metrics.cli import avaliar as avaliar_metricas

BASE_LOTS = {
    "congelado-expansao-v1": ("ef577158bc012d87784bbfab1b9ccb4ee80cf812", "38156c385b0ee24915b230ffdb4439acb660467f147238492651c23b683456d1"),
    "congelado-expansao-lote-02": ("41a22e394de36512921bad82a4a28d029d8bb55f", "b82944a76add5bfcfa148d00f8af5ed0bf0a0b00a23e72b4fdf70865da9ed702"),
    "congelado-expansao-lote-03": ("ba7f204693007f18db648fdf16e34f52c62397f7", "b886dd2e473b96aa3a35df166affb26a48de3860622bdd8778b3ff975ea8ae67"),
    "congelado-expansao-lote-04": ("767f08b6dc2fe203d925bd9f97883028c3af551d", "0dffd291d16d20966f7cce60c87eea621c6d9cfe94757daf017d1fc346da19b8"),
}
LOTS = BASE_LOTS
EXTRA_LOTS = {
    "05": (
        "congelado-expansao-lote-05",
        "9b309af2cd45780637db33f46e4859a2c7da7f16",
        "0dc5c26025f4a07fe593779f8a0cfffc109b8b3f35941be241c4009166bdf451",
    ),
    "06": ("congelado-expansao-lote-06", "24df14fd8007f030bdcaaba18198030243e7af45", "12ea60e4226b457a2f985438f527a864dd76c76682802dcc4e8e275407d664c0"),
    "07": ("congelado-expansao-lote-07", "f1e6ccea4ce714084860438dfb24450475899957", "04c632571ebaf22c4045438db2d65ffeb17f94eb88349af35d377762aa34ce2b"),
    "08": ("congelado-expansao-lote-08", "bd22a9735ea5f424bec047d86cf602236507ba3b", "04e2f60e1ccb1aafe20f6566f05398d110b48d0c9a3fc1ea5fac8b0fb255f8d7"),
    "09": ("congelado-expansao-lote-09", "d75541d3dd14d47225465ab3fa063156c3fdbe15", "b83cd6945d1ba706df249470970a70cc565ed59aa19fa3639ebad3bd57c3bb93"),
    "10": ("congelado-expansao-lote-10", "0d09cf52f02a116dca7c37eb9bb9625b351c23ae", "b98a94fec3ddcf34c961326c44fb7d428493820a6aac8cf1a1da6dd31c78bbbb"),
}
FREEZE_50 = "a06d381c7a9e0fc896e7c5ae84d94a452eedc56a"
AUX_EVAL_50 = "d2c0e7ad276dd567d8e063306ebbf23662d51866"
FROZEN_50_DIR = "evidencias/KAN-19/expansao50-experimental-v1"
FEATURE_FIELDS = ("comprimento_nome", "quantidade_parametros", "classe_aninhada")
HOLDOUT = 96
PRIMARY = tuple(p for p in range(51, 101) if p != HOLDOUT)
VALIDATION = tuple(range(46, 51))
T0_PACKAGES = ("46-56", "57-60", "61-63", "64-70", "71-80", "81-90", "91-100-sem96")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_show(commit: str, path: str, expected_sha256: str | None = None) -> bytes:
    data = subprocess.check_output(
        ["git", "-c", "safe.directory=*", "-C", str(ROOT), "show", f"{commit}:{path}"]
    )
    if expected_sha256 is not None and digest(data) != expected_sha256:
        raise ValueError(f"Hash divergente em {commit}:{path}")
    return data


def signature(test_id: str):
    match = re.fullmatch(r"([^#]+)#([^()]+)\(([^()]*)\)", test_id)
    if not match:
        raise ValueError(f"Identidade JUnit invalida: {test_id}")
    binary_class, name, parameters = match.groups()
    return len(name), parameters.count(",") + 1 if parameters else 0, int("$" in binary_class)


def write_csv(path: Path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(fields)
        w.writerows(rows)


def round_ms(value) -> str:
    if value is None or value == "":
        return ""
    return str(round(float(value)))


def select_lots(ate_lote: str = "04"):
    lots = dict(BASE_LOTS)
    if ate_lote != "04" and ate_lote not in EXTRA_LOTS:
        raise ValueError(f"Lote final nao suportado: {ate_lote}")
    for number, (lot_name, commit, manifest_sha) in EXTRA_LOTS.items():
        if number <= ate_lote:
            lots[lot_name] = (commit, manifest_sha)
    return lots


def prepare_t1_t2_t3(work_dir: Path, ate_lote: str = "04", rf_strategy: str = "baseline"):
    rf_options = {}
    if rf_strategy != "baseline":
        if "rf_strategy" not in inspect.signature(kan22_replay.replay).parameters:
            raise ValueError("RF ponderada requer integração da implementação KAN-22")
        rf_options["rf_strategy"] = rf_strategy
    work_dir.mkdir(parents=True, exist_ok=True)
    tables = defaultdict(list)
    commits_raw = None
    commits = {}
    lot_sources = {}
    lot_by_pos = {}
    seen_pos = set()
    consolidado_doc = (
        "evidencias/KAN-29/consolidado-58-60.json"
        if ate_lote == "04"
        else "evidencias/KAN-29/consolidado-58-63.json" if ate_lote == "05"
        else "evidencias/KAN-29/README.md"
    )

    for lot, (commit, expected_manifest_sha) in select_lots(ate_lote).items():
        bundle = f"evidencias/KAN-18/{lot}"
        raw_manifest = git_show(commit, f"{bundle}/manifesto.json", expected_manifest_sha)
        manifest = json.loads(raw_manifest)
        if manifest["holdout"]["rotulos_lidos"]:
            raise ValueError(f"Holdout violado no lote {lot}")
        hashes = manifest["saidas_sha256"]
        if commits_raw is None:
            commits_raw = git_show(commit, f"{bundle}/commits.csv", hashes["commits.csv"])
            commits = {int(r["commit_order"]): r["commit_sha"]
                       for r in csv.DictReader(commits_raw.decode("utf-8-sig").splitlines())}
        pos_in_lot = {r["posicao"] for r in manifest["revisoes"].values()}
        if seen_pos & pos_in_lot:
            raise ValueError(f"Sobreposicao de posicoes no lote {lot}")
        seen_pos |= pos_in_lot
        for p in pos_in_lot:
            if p != HOLDOUT:
                lot_by_pos[p] = (lot, commit)
        lot_sources[lot] = {
            "commit": commit,
            "manifest_sha256": digest(raw_manifest),
            "positions": sorted(p for p in pos_in_lot if p != HOLDOUT),
        }
        for key, filename in (("selection", "selection.csv"), ("t1", "rankings.csv"), ("overhead", "overhead.csv")):
            data = git_show(commit, f"{bundle}/{filename}", hashes[filename])
            rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
            tables[key].extend(r for r in rows if r["commit_sha"] != commits[HOLDOUT])

    # Frozen training from FREEZE_50 (15, 26, 42; 524 known targets; no balancing)
    frozen_m = json.loads(git_show(FREEZE_50, f"{FROZEN_50_DIR}/manifesto.json"))
    train_raw = git_show(FREEZE_50, f"{FROZEN_50_DIR}/treino_sintetico.csv",
                         frozen_m["sha256_saida"]["treino_sintetico.csv"])
    training_rows = list(csv.DictReader(train_raw.decode("utf-8-sig").splitlines()))

    positions_by_sha = {sha: pos for pos, sha in commits.items()}
    t1_by_sha = defaultdict(list)
    for r in tables["t1"]:
        t1_by_sha[r["commit_sha"]].append(r)

    features_rows, feature_ns = [], {}
    for sha, rows in t1_by_sha.items():
        ordered = sorted(rows, key=lambda r: int(r["rank"]))
        t0 = perf_counter_ns()
        features_rows.extend((positions_by_sha[sha], sha, r["test_id"], *signature(r["test_id"])) for r in ordered)
        feature_ns[sha] = perf_counter_ns() - t0

    # Write inputs for KAN-22 replay
    inp = work_dir / "kan22_entradas"
    inp.mkdir(parents=True, exist_ok=True)
    # KAN-22 requires the complete audit chronology; holdout carries only its audit SHA.
    write_csv(inp / "commits.csv", ("position", "commit_sha"), sorted(commits.items()))
    write_csv(inp / "selection.csv", kan22_replay.SELECTION_FIELDS,
              [tuple(r[f] for f in kan22_replay.SELECTION_FIELDS) for r in tables["selection"]])
    write_csv(inp / "t1.csv", kan22_replay.RANK_FIELDS,
              [tuple(r[f] for f in kan22_replay.RANK_FIELDS) for r in tables["t1"]])
    write_csv(inp / "overhead.csv", kan22_replay.OVERHEAD_FIELDS,
              [tuple(r[f] for f in kan22_replay.OVERHEAD_FIELDS) for r in tables["overhead"]])
    train_fields = ("position", "commit_sha", "test_id", *FEATURE_FIELDS, "partition", "target_synthetic")
    write_csv(inp / "train.csv", train_fields,
              [tuple(r.get(f, "treino") for f in train_fields) for r in training_rows])
    write_csv(inp / "features.csv", ("position", "commit_sha", "test_id", *FEATURE_FIELDS), features_rows)
    rel_ref = f"{FROZEN_50_DIR}/manifesto.json@{FREEZE_50}#treino"
    write_csv(inp / "availability.csv", kan22_replay.AVAILABILITY_FIELDS,
              [(commits[p], 50, rel_ref) for p in (15, 26, 42)])

    paths = {k: inp / f"{k}.csv" for k in ("commits", "train", "availability", "features", "selection", "t1", "overhead")}
    c_map, labeled, avail, feats, costs, _ = kan22_replay.load_inputs(paths, FEATURE_FIELDS)
    hist = kan22_replay.replay(c_map, [], {}, feats, costs, consolidado_doc,
                               feature_fields=FEATURE_FIELDS)
    if hist[0] or hist[1] or hist[4]:
        raise RuntimeError("Replay historico sem disponibilidade deve permanecer vazio")

    t23_ranks, t23_ov, windows, cov, _ = kan22_replay.replay(
        c_map, labeled, avail, feats, costs, consolidado_doc,
        feature_fields=FEATURE_FIELDS,
        **rf_options,
    )

    # Also load frozen rankings/overhead for position 50 (technical validation block)
    r50_raw = git_show(FREEZE_50, f"{FROZEN_50_DIR}/rankings.csv", frozen_m["sha256_saida"]["rankings.csv"])
    r50_rows = [tuple(r[f] for f in kan22_replay.RANK_FIELDS)
                for r in csv.DictReader(r50_raw.decode("utf-8-sig").splitlines())]
    ov50_raw = git_show(FREEZE_50, f"{FROZEN_50_DIR}/overhead.csv", frozen_m["sha256_saida"]["overhead.csv"])
    ov50_parsed = {(r["scenario"], r["phase"]): r
                   for r in csv.DictReader(ov50_raw.decode("utf-8-sig").splitlines())}

    # Normalize overhead rows with integer ms for KAN-23/simular.py
    all_ov = []
    # T1 overhead from frozen lots
    for r in tables["overhead"]:
        all_ov.append((r["commit_sha"], r["scenario"], r["phase"], r["measurement_status"],
                       round_ms(r["duration_ms"]), r["source_ref"]))
    # T2/T3 overhead from KAN-22 replay
    for row in t23_ov:
        sha, sc, phase, status, dur, ref = row
        if phase == "features":
            all_ov.append((sha, sc, phase, "measured", round_ms(feature_ns[sha] / 1_000_000),
                           f"{consolidado_doc}#features"))
        else:
            all_ov.append((sha, sc, phase, status, round_ms(dur), ref))
    # T2/T3 overhead for position 50 (frozen experimental)
    sha50 = commits[50]
    for sc in ("T2", "T3"):
        for phase in ("selection", "features", "inference"):
            r = ov50_parsed[(sc, phase)]
            all_ov.append((sha50, sc, phase, r["measurement_status"], round_ms(r["duration_ms"]), r["source_ref"]))
        fit_ms = round(frozen_m["tempos"]["modelos"][sc]["fit_ns"] / 1_000_000)
        all_ov.append((sha50, sc, "training", "measured", str(fit_ms),
                       f"{FROZEN_50_DIR}/manifesto.json@{FREEZE_50}#{sc}-fit"))

    all_ranks = (
        [tuple(r[f] for f in kan22_replay.RANK_FIELDS) for r in tables["t1"]]
        + r50_rows
        + list(t23_ranks)
    )
    return {
        "commits_raw": commits_raw,
        "commits": commits,
        "lot_sources": lot_sources,
        "lot_by_pos": lot_by_pos,
        "consolidado_doc": consolidado_doc,
        "seen_t1_positions": sorted(seen_pos),
        "selection_rows": [tuple(r[f] for f in kan22_replay.SELECTION_FIELDS) for r in tables["selection"]],
        "ranking_rows": all_ranks,
        "overhead_rows": all_ov,
        "windows": windows,
        "kan22_coverage": cov,
        "feature_ns": feature_ns,
        "historical_ranking_rows": len(hist[0]),
        "rf_strategy": rf_strategy,
    }


def _open_text_maybe_gz(path: Path):
    if path.is_file():
        return path.open(encoding="utf-8", newline="")
    gz_path = Path(str(path) + ".gz")
    if gz_path.is_file():
        return gzip.open(gz_path, mode="rt", encoding="utf-8", newline="")
    raise FileNotFoundError(f"Arquivo nao encontrado: {path} (nem {gz_path})")


def verify_durable_manifest(folder: Path | None):
    if folder is None:
        return None
    manifest_path = folder / "manifesto-insumos.json"
    if not manifest_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for rel, expected in manifest["arquivos_duraveis_sha256"].items():
        actual = digest((folder / rel).read_bytes())
        if actual != expected:
            raise ValueError(f"SHA-256 divergente em insumo duravel {folder / rel}: esperado {expected}, obtido {actual}")
    return {
        "dir_name": folder.name,
        "manifest_sha256": digest(manifest_path.read_bytes()),
        "durable_files_verified": len(manifest["arquivos_duraveis_sha256"]),
        "raw_origin_files_recorded": len(manifest.get("arquivos_brutos_origem_sha256", {})),
    }


def load_t0_entries(t0_window_dir: Path, t0_49_50_dir: Path | None, extra_t0_dirs=None,
                    allow_mixed_configurations=False):
    entries = {}
    win_durable = verify_durable_manifest(t0_window_dir)
    ref_durable = verify_durable_manifest(t0_49_50_dir)
    win_manifest = json.loads((t0_window_dir / "coleta_t0_manifesto.json").read_text(encoding="utf-8"))
    for att in win_manifest["attempts"]:
        pos = att["position"]
        deriv = t0_window_dir / att["label"] / "derivados"
        resumo = json.loads((deriv / "resumo.json").read_text(encoding="utf-8"))
        entries[pos] = {
            "position": pos,
            "sha": att["sha"],
            "attempt_id": f"kan29-{att['label']}",
            "finish": att["finish"],
            "exit_code": att.get("exit_code"),
            "available_at": att.get("derived_available_locally_at"),
            "configuration": win_manifest.get("configuration"),
            "image_base_label": win_manifest.get("image_base_label"),
            "image": att["image"],
            "derivados": deriv,
            "resumo": resumo,
            "origin": "kan29_coleta_57_60",
        }
    durable_meta = {}
    if win_durable is not None:
        durable_meta["t0_window_57_60"] = win_durable
    if ref_durable is not None:
        durable_meta["t0_49_50"] = ref_durable
    for extra_dir in extra_t0_dirs or []:
        extra_durable = verify_durable_manifest(extra_dir)
        extra_manifest = json.loads((extra_dir / "coleta_t0_manifesto.json").read_text(encoding="utf-8"))
        if (not allow_mixed_configurations
                and extra_manifest["image_base_label"] != win_manifest["image_base_label"]):
            raise ValueError(
                f"image_base_label divergente em {extra_dir}: {extra_manifest['image_base_label']}"
            )
        for att in extra_manifest["attempts"]:
            pos = att["position"]
            if pos in entries:
                raise ValueError(f"Posicao T0 duplicada nas entradas: {pos}")
            deriv = extra_dir / att["label"] / "derivados"
            resumo = json.loads((deriv / "resumo.json").read_text(encoding="utf-8"))
            entries[pos] = {
                "position": pos,
                "sha": att["sha"],
                "attempt_id": f"kan29-{att['label']}",
                "finish": att["finish"],
                "exit_code": att.get("exit_code"),
                "available_at": att.get("derived_available_locally_at"),
                "configuration": extra_manifest.get("configuration"),
                "image_base_label": extra_manifest.get("image_base_label"),
                "image": att["image"],
                "derivados": deriv,
                "resumo": resumo,
                "origin": f"kan29_{extra_dir.name}",
            }
        if extra_durable is not None:
            if extra_manifest.get("incidents"):
                extra_durable["incidents"] = extra_manifest["incidents"]
            if extra_manifest.get("in_progress"):
                extra_durable["in_progress"] = extra_manifest["in_progress"]
            durable_meta[extra_dir.name] = extra_durable
    if t0_49_50_dir:
        if (t0_49_50_dir / "execucao_manifesto.json").is_file():
            m28 = json.loads((t0_49_50_dir / "execucao_manifesto.json").read_text(encoding="utf-8"))
            for label, pos in (("t0-49", 49), ("t0-50", 50)):
                att = m28["attempts"][label]
                deriv = t0_49_50_dir / label / "derivados"
                resumo = json.loads((deriv / "resumo.json").read_text(encoding="utf-8"))
                if pos in entries:
                    raise ValueError(f"Posicao T0 duplicada nas entradas: {pos}")
                entries[pos] = {
                    "position": pos,
                    "sha": att["sha"],
                    "attempt_id": f"kan28-{label}",
                    "finish": att["finish"],
                    "exit_code": att.get("exit_code"),
                    "available_at": att.get("derived_available_locally_at"),
                    # KAN-28/README.md documents the unfiltered Surefire setup.
                    "configuration": {
                        "platform": "linux/amd64", "timezone": "UTC", "maven_cache_initial": "cold",
                        "surefire_forks": 1, "junit_parallel": False,
                        "executor": "piloto-surefire.sh/full-suite",
                        "wall_interval": "prepare_start through reports_finish in container",
                    } if att.get("mode") == "surefire" and att.get("test_filter") is None else None,
                    "image_base_label": m28.get("image_base_label"),
                    "image": att["image"],
                    "derivados": deriv,
                    "resumo": resumo,
                    "origin": "kan28_rodada_v1_mesmo_host",
                }
        elif (t0_49_50_dir / "coleta_t0_manifesto.json").is_file():
            m49 = json.loads((t0_49_50_dir / "coleta_t0_manifesto.json").read_text(encoding="utf-8"))
            for att in m49["attempts"]:
                pos = att["position"]
                if pos in entries:
                    raise ValueError(f"Posicao T0 duplicada nas entradas: {pos}")
                deriv = t0_49_50_dir / att["label"] / "derivados"
                resumo = json.loads((deriv / "resumo.json").read_text(encoding="utf-8"))
                entries[pos] = {
                    "position": pos,
                    "sha": att["sha"],
                    "attempt_id": f"kan29-{att['label']}",
                    "finish": att["finish"],
                    "exit_code": att.get("exit_code"),
                    "available_at": att.get("derived_available_locally_at"),
                    "configuration": m49.get("configuration"),
                    "image_base_label": m49.get("image_base_label"),
                    "image": att["image"],
                    "derivados": deriv,
                    "resumo": resumo,
                    "origin": "kan29_coleta_49_50",
                }
        else:
            raise FileNotFoundError(
                f"Manifesto nao encontrado em --t0-49-50-dir ({t0_49_50_dir}): "
                "esperado execucao_manifesto.json (KAN-28) ou coleta_t0_manifesto.json (KAN-29)"
            )
    return entries, win_manifest, durable_meta


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError(f"Data sem fuso: {value}")
    return dt


def campaign_reference(entry, run):
    available = entry.get("available_at")
    if (not available or not entry.get("configuration") or not entry.get("image_base_label")
            or not campaign_complete(entry, run)
            or not run["suite_duration_ms"] or int(run["suite_duration_ms"]) <= 0):
        return None
    if instant(available) < instant(entry["finish"]):
        raise ValueError(f"Disponibilidade anterior ao encerramento: {entry['position']}")
    return {"attempt": entry["attempt_id"], "available_at": available,
            "configuration": campaign_config(entry)}


def campaign_complete(entry, run):
    resumo = entry["resumo"]
    code = entry["exit_code"]
    natural = (code == 1 and resumo.get("execution_classification") == "complete_natural_failure"
               and resumo.get("xml_outcomes", {}).get("fail", 0) > 0
               and resumo.get("surefire_final_summary") and resumo.get("surefire_failure_reported")
               and resumo.get("surefire_fork_dumps") == [])
    return ((code == 0 or natural) and run["run_status"] == "complete" and not resumo["gaps"]
            and resumo["xml_cases"] > 0 and resumo["matched_cases"] == resumo["xml_cases"])


def campaign_config(entry):
    return {"image": entry["image"], "base_image": entry["image_base_label"],
            "conditions": entry["configuration"]}


def load_t1_inventory_delta(ref, commits, baseline):
    if not re.fullmatch(r"[0-9a-f]{40}", ref):
        raise ValueError("Informe o SHA completo da publicação T1 para inventário")
    root = "evidencias/KAN-18"
    bundles = {f"{root}/congelado-expansao-lote-{n}" for n in range(11, 18)}
    present = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-tree", "--name-only", ref, "--", *sorted(bundles)],
        text=True).splitlines()
    if not present:
        raise ValueError("Publicação sem deltas T1 11–17")
    sources, by_pos = {}, {}
    for bundle in present:
        raw = git_show(ref, f"{bundle}/manifesto.json")
        manifest = json.loads(raw)
        if manifest["holdout"] != {"posicao": HOLDOUT, "rotulos_lidos": False}:
            raise ValueError(f"Holdout não preservado: {bundle}")
        revisions = manifest["revisoes"].values()
        positions = {}
        for row in revisions:
            p, sha = row["posicao"], row["sha"]
            if p == HOLDOUT or p in positions or p in baseline or p in by_pos or commits.get(p) != sha:
                raise ValueError(f"Revisão T1 delta fora da auditoria ou duplicada: {bundle} posição {p}")
            positions[p] = sha
        expected = {r["sha"]: r["selecionados"] for r in revisions}
        ranks = defaultdict(list)
        hashes = manifest["saidas_sha256"]
        ranking = git_show(ref, f"{bundle}/rankings.csv", hashes["rankings.csv"])
        for row in csv.DictReader(ranking.decode("utf-8-sig").splitlines()):
            sha = row["commit_sha"]
            if row["scenario"] != "T1" or sha not in expected:
                raise ValueError(f"Ranking T1 incompatível com o manifesto: {bundle}")
            ranks[sha].append((int(row["rank"]), row["test_id"]))
        for sha, count in expected.items():
            rows = ranks[sha]
            if (sorted(p for p, _ in rows) != list(range(1, count + 1))
                    or len({t for _, t in rows}) != count):
                raise ValueError(f"Ranking T1 incompleto ou duplicado: {bundle} {sha}")
        overhead = git_show(ref, f"{bundle}/overhead.csv", hashes["overhead.csv"])
        costs = {}
        for row in csv.DictReader(overhead.decode("utf-8-sig").splitlines()):
            sha = row["commit_sha"]
            if (row["scenario"] != "T1" or row["phase"] != "selection"
                    or sha not in expected or sha in costs):
                raise ValueError(f"Custo T1 incompatível com o manifesto: {bundle}")
            costs[sha] = {"status": row["measurement_status"],
                          "duration_ms": kan23_simular.ms(row["duration_ms"]),
                          "source_ref": row["source_ref"]}
        name = bundle.rsplit("/", 1)[-1]
        sources[name] = {"commit": ref, "source_ref": f"{bundle}/manifesto.json",
                         "manifest_sha256": digest(raw), "ranking_sha256": hashes["rankings.csv"],
                         "overhead_sha256": hashes["overhead.csv"], "selection_costs": costs,
                         "positions": sorted(positions)}
        by_pos.update(dict.fromkeys(positions, name))
    return sources, by_pos


def inventory_details(sha, scope, t0, ranks, rank_coverage, costs, delta_source, incidents, cuts):
    scenarios = {}
    for sc in ("T0", "T1", "T2", "T3"):
        if scope == "reserved":
            scenarios[sc] = dict.fromkeys(("ranking", "cost", "execution"), "reserved_current_round")
            continue
        if sc == "T0":
            reasons = {"complete": "observed_complete",
                       "incomplete": incidents[-1].get("kind", "interrupted") if incidents else "reconciliation_incomplete",
                       "missing": "no_t0_attempt"}
            scenarios[sc] = {"ranking": "observed_t0_order" if t0 == "complete" else "t0_order_unavailable",
                             "cost": "wall_time_measured" if t0 == "complete" else "t0_wall_unavailable",
                             "execution": reasons[t0]}
            continue
        rank_gap = rank_coverage.get("scenario_gaps", {}).get(sc)
        ranking = ("present" if (sha, sc) in ranks or sc == "T1" and delta_source else
                   rank_gap or ("outside_model_evaluation_scope" if scope == "inventory_only" and sc != "T1"
                                else "no_frozen_t1_ranking" if sc == "T1"
                                else rank_coverage.get("status") or "model_ranking_unavailable"))
        required = ("selection",) if sc == "T1" else ("selection", "features", "inference")
        phases = {}
        for phase in required:
            cost = costs.get((sha, sc, phase), {})
            if delta_source and sc == "T1":
                cost = delta_source.get("selection_costs", {}).get(sha, {})
            phases[phase] = cost or {"status": "outside_model_evaluation_scope"
                                     if scope == "inventory_only" and sc != "T1" else "missing_measurement"}
        execution = ("outside_primary_and_validation" if scope == "inventory_only" else
                     "current_t0_unavailable" if t0 != "complete" else
                     "ranking_unavailable" if ranking != "present" else
                     "cost_unavailable" if any(c["status"] != "measured" for c in phases.values()) else
                     "replay_input_available")
        budgets = {str(c["percent"]): c["status"] if not c["gap"] else c["gap"]["reason"]
                   for c in cuts if c["scenario"] == sc}
        scenarios[sc] = {"ranking": ranking, "cost": phases, "execution": execution,
                         "budget_status": budgets}
    return scenarios


def consolidate_campaign(pack, out_dir, t123, entries, runs, durable, cutoff, historical,
                         inventory_t1_ref=None):
    instant(cutoff)
    universe = VALIDATION + PRIMARY
    commits = t123["commits"]
    delta_sources, delta_positions = (load_t1_inventory_delta(inventory_t1_ref, commits, t123["lot_by_pos"])
                                      if inventory_t1_ref else ({}, {}))
    historical_dates = historical.get("cutoffs", {})
    historical_publications = historical.get("t0_publications", {})
    if (set(historical) - {"cutoffs", "t0_publications"}
            or set(historical_dates) - {str(pos) for pos in universe}
            or set(historical_publications) - {str(pos) for pos in entries if pos in universe}):
        raise ValueError("Cortes históricos fora do recorte")
    references = {}
    historical_references = {}
    for pos, entry in entries.items():
        if pos not in universe:
            continue
        reference = campaign_reference(entry, runs[pos])
        if reference:
            references[commits[pos]] = reference
        publication = historical_publications.get(str(pos))
        if publication:
            if not publication.get("source_ref"):
                raise ValueError(f"Publicação histórica sem evidência: {pos}")
            historical_reference = campaign_reference(
                {**entry, "available_at": publication["available_at"]}, runs[pos])
            if historical_reference:
                historical_references[commits[pos]] = {
                    **historical_reference, "publication_source_ref": publication["source_ref"]}

    scenarios = ("T0", "T1", "T2", "T3")
    ranks = {(sha, sc) for sha, sc, *_ in t123["ranking_rows"]}
    ranking_coverage = {r["position"]: r for r in t123["kan22_coverage"]}
    blocks = {}
    for mode, dates in (("technical", {str(p): {"cutoff": cutoff} for p in universe}),
                        ("historical", historical_dates)):
        targets = {}
        missing = {}
        for pos in universe:
            sha = commits[pos]
            entry = entries.get(pos)
            date = dates.get(str(pos), {})
            if not date.get("cutoff") or (mode == "historical" and not date.get("source_ref")):
                missing[pos] = "historical_cutoff_unproven"
                continue
            instant(date["cutoff"])
            if (not entry or not campaign_complete(entry, runs[pos])
                    or not entry["configuration"] or not entry["image_base_label"]):
                missing[pos] = "current_t0_unavailable"
                continue
            clk = entry["resumo"]["clock"]
            startup = round((clk["plan_origin_lower_ns"] + clk["plan_origin_upper_ns"]) / 2_000_000)
            lot = t123["lot_by_pos"].get(pos) if mode == "technical" else None
            selection_ref = (f"evidencias/KAN-18/{lot[0]}/manifesto.json@{lot[1]}#posicao-{pos:03d}"
                             if lot else None)
            rank_refs = {sc: (selection_ref if sc == "T1" else
                             f"{FROZEN_50_DIR}/rankings.csv@{FREEZE_50}#{sc}" if pos == 50 else
                             f"{t123['consolidado_doc']}#janela-50-{sc}")
                         for sc in scenarios[1:] if lot and (sha, sc) in ranks}
            startup_scenarios = ("T0", *rank_refs)
            targets[sha] = {"cutoff": date["cutoff"], "cutoff_source_ref": date.get("source_ref"),
                            "configuration": campaign_config(entry), "selection_ref": selection_ref,
                            "ranking_refs": rank_refs,
                            "startup": {sc: {"duration_ms": startup,
                                             "source_ref": f"{entry['attempt_id']}#plan_origin_mid_ms"}
                                        for sc in startup_scenarios}}
        manifest = {"contract_version": "0.1.0", "data_kind": f"kan29_{mode}_campaign",
                    "references": references if mode == "technical" else historical_references,
                    "targets": targets}
        path = pack / "manifesto.json"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (out_dir / f"manifesto_{mode}.json").write_bytes(path.read_bytes())
        replay = (kan23_simular.simular(pack) if targets else
                  {"contract_version": manifest["contract_version"],
                   "data_kind": manifest["data_kind"], "cuts": []})
        metrics = avaliar_metricas(pack, replay) if targets else {"revisoes": []}
        (out_dir / f"replay_{mode}.json").write_text(json.dumps(replay) + "\n", encoding="utf-8")
        by_pos = defaultdict(list)
        for c in replay["cuts"]:
            by_pos[c["commit_order"]].append({
                "scenario": c["scenario"], "percent": c["percent"], "budget_ms": c["budget_ms"],
                "reference": c["reference"], "status": c["status"], "gap": c["gap"],
                "completed_methods": None if c["prefix"] is None else len(c["prefix"]),
            })
        del replay
        metrics_by_pos = {
            r["commit_order"]: {"rq1": r["rq1"], "apfdc": r["apfdc"],
                                "rq2": [{k: c[k] for k in
                                         ("scenario", "percent", "falhas_t0", "detectadas",
                                          "proporcao", "primeira_falha_ms",
                                          "estado_primeira_falha", "curva", "motivo")}
                                        for c in r["rq2"]]}
            for r in metrics["revisoes"]
        }
        blocks[mode] = {}
        for group, positions in (("primary", PRIMARY), ("validation_reference", VALIDATION)):
            rows = []
            for pos in positions:
                coverage = ranking_coverage.get(pos, {}) if mode == "technical" else {}
                rows.append({"position": pos, "commit_sha": commits[pos],
                             "status": "evaluated" if pos in by_pos else "unavailable",
                             "reason": missing.get(pos),
                             "cutoff": dates.get(str(pos), {}).get("cutoff"),
                             "ranking_status": coverage.get("status"),
                             "model_window": coverage.get("model_window"),
                             "ranking_gaps": coverage.get("scenario_gaps", {}),
                             "cuts": by_pos.get(pos), "metrics": metrics_by_pos.get(pos)})
            blocks[mode][group] = {"universe": list(positions), "revisions": rows,
                                   "common_positions_by_percent": {
                                       str(p): [pos for pos in positions
                                                if sum(c["percent"] == p and c["status"] == "available"
                                                       for c in by_pos.get(pos, ())) == len(scenarios)]
                                       for p in (25, 50, 75)}}
    (pack / "manifesto.json").write_bytes((out_dir / "manifesto_technical.json").read_bytes())
    incidents_by_pos = defaultdict(list)
    for package, metadata in durable.items():
        for incident in metadata.get("incidents", []):
            pos = incident["position"]
            if pos == HOLDOUT or commits.get(pos) != incident["sha"]:
                raise ValueError(f"Incidente T0 incompatível com auditoria: {package} posição {pos}")
            incidents_by_pos[pos].append({"package": package, **incident})
        if active := metadata.get("in_progress"):
            pos = active["position"]
            if pos == HOLDOUT or commits.get(pos) != active["sha"]:
                raise ValueError(f"Checkpoint T0 incompatível com auditoria: {package} posição {pos}")
            incidents_by_pos[pos].append({"package": package, **active, "status": "interrupted"})
    inventory = []
    technical_cuts = {r["position"]: r["cuts"] or ()
                      for block in blocks["technical"].values() for r in block["revisions"]}
    costs = {(sha, sc, phase): {"status": status, "duration_ms": kan23_simular.ms(value),
                               "source_ref": source}
             for sha, sc, phase, status, value, source in t123.get("overhead_rows", ())}
    for pos, sha in sorted(commits.items()):
        if pos == HOLDOUT:
            inventory.append({"position": pos, "commit_sha": sha, "scope": "reserved",
                              "scenarios": dict.fromkeys(scenarios, "excluded_current_round"),
                              "scenario_details": inventory_details(sha, "reserved", "missing",
                                                                     ranks, {}, costs, None, [], ())})
            continue
        t0 = ("complete" if pos in entries and campaign_complete(entries[pos], runs[pos]) else
              "incomplete" if pos in entries or incidents_by_pos[pos] else "missing")
        scope = "primary" if pos in PRIMARY else "validation_reference" if pos in VALIDATION else "inventory_only"
        inventory.append({"position": pos, "commit_sha": sha, "scope": scope,
                          "scenarios": {"T0": t0, **{sc: "ranking_present" if ((sha, sc) in ranks or
                                                                            sc == "T1" and pos in delta_positions)
                                                     else "ranking_missing" for sc in scenarios[1:]}},
                          "t1_inventory_delta": delta_positions.get(pos),
                          "scenario_details": inventory_details(
                              sha, scope, t0, ranks, ranking_coverage.get(pos, {}), costs,
                              delta_sources.get(delta_positions.get(pos)), incidents_by_pos[pos],
                              technical_cuts.get(pos, ())),
                          "t0_incidents": incidents_by_pos[pos]})
    return {"ticket": "KAN-29", "data_kind": "kan29_campaign", "inventory_100": inventory,
            "technical_cutoff": cutoff, "holdout": {"position": 96, "labels_read": False},
            "coverage": {"primary_size": len(PRIMARY), "validation_reference_size": len(VALIDATION),
                         "t0_positions": sorted(entries),
                         "t1_positions": sorted(set(t123["lot_by_pos"]) | delta_positions.keys()),
                         "missing_t0_primary": sorted(set(PRIMARY) - entries.keys()),
                         "missing_t0_validation_reference": sorted(set(VALIDATION) - entries.keys())},
            "sources": {"t0_packages": durable, "t1_lots": t123["lot_sources"],
                        "t1_inventory_deltas": delta_sources,
                        "technical_training_freeze": FREEZE_50,
                        "technical_rf_strategy": t123["rf_strategy"],
                        "technical_model_windows": t123["windows"],
                        "validation_50_rf_strategy": "frozen_baseline",
                        "historical_ranking_rows": t123["historical_ranking_rows"],
                        "t0_attempts": {str(p): {"attempt": e["attempt_id"], "finish": e["finish"],
                                                 "availability": e["available_at"],
                                                 "reference_usable": commits[p] in references}
                                        for p, e in sorted(entries.items())}},
            **blocks}


def consolidate(
    t0_window_dir: Path,
    out_dir: Path,
    t0_49_50_dir: Path | None = None,
    extra_t0_dirs=None,
    ate_lote: str = "04",
    technical_cutoff: str | None = None,
    historical_cutoffs=None,
    rf_strategy: str = "baseline",
    inventory_t1_ref: str | None = None,
):
    out_dir.mkdir(parents=True, exist_ok=True)
    if rf_strategy != "baseline" and technical_cutoff is None:
        raise ValueError("RF ponderada é uma opção explícita da campanha técnica")
    campaign = technical_cutoff is not None
    if inventory_t1_ref and not campaign:
        raise ValueError("Deltas de inventário exigem um corte técnico")
    if ate_lote > "05" and not campaign:
        raise ValueError("A ampliação requer --corte-tecnico com fuso explícito")
    t123 = prepare_t1_t2_t3(out_dir / "intermediarios", ate_lote=ate_lote, rf_strategy=rf_strategy)
    t0_entries, win_manifest, durable_meta = load_t0_entries(
        t0_window_dir, t0_49_50_dir, extra_t0_dirs=extra_t0_dirs,
        allow_mixed_configurations=campaign,
    )

    if campaign and HOLDOUT in t0_entries:
        raise ValueError("Holdout presente nos insumos T0")
    images = {e["image"] for e in t0_entries.values()}
    if not campaign and len(images) != 1:
        raise ValueError(f"Imagens T0 divergentes entre tentativas: {images}")
    image_id = next(iter(images))
    config_id = f"kan13|{image_id}|linux/amd64|UTC|cold|1fork|serial"

    # Build unified KAN-15 CSV bundle in out_dir / "pacote-kan15"
    pack = out_dir / "pacote-kan15"
    pack.mkdir(parents=True, exist_ok=True)

    commits_rows = list(csv.DictReader(t123["commits_raw"].decode("utf-8-sig").splitlines()))
    if campaign:
        commits_rows = [r for r in commits_rows if int(r["commit_order"]) != HOLDOUT]
    t0_shas = {e["sha"] for e in t0_entries.values()}
    for row in commits_rows:
        if row["commit_sha"] in t0_shas:
            row["eligibility_status"] = "eligible"
    write_csv(pack / "commits.csv", list(commits_rows[0].keys()),
              [[r[k] for k in commits_rows[0].keys()] for r in commits_rows])

    t0_runs_rows, t0_results_rows = [], []
    campaign_runs = {}
    for pos in sorted(t0_entries):
        deriv = t0_entries[pos]["derivados"]
        with _open_text_maybe_gz(deriv / "t0_runs.csv") as fh:
            runs = list(csv.DictReader(fh))
            if campaign and (len(runs) != 1 or runs[0]["commit_sha"] != t123["commits"][pos]
                             or t0_entries[pos]["sha"] != t123["commits"][pos]
                             or runs[0]["scenario"] != "T0"):
                raise ValueError(f"Tentativa T0 incompatível com auditoria: {pos}")
            for r in runs:
                t0_runs_rows.append((r["commit_sha"], r["scenario"], r["run_status"],
                                     r["suite_duration_ms"], r["source_ref"]))
                campaign_runs[pos] = r
        with _open_text_maybe_gz(deriv / "t0_results.csv") as fh:
            for r in csv.DictReader(fh):
                if campaign and (r["commit_sha"] != t123["commits"][pos] or r["scenario"] != "T0"):
                    raise ValueError(f"Resultado T0 incompatível com auditoria: {pos}")
                t0_results_rows.append((r["commit_sha"], r["scenario"], r["test_id"], r["outcome"],
                                        r["duration_ms"], r["execution_order"], r["source_ref"]))

    write_csv(pack / "t0_runs.csv", ("commit_sha", "scenario", "run_status", "suite_duration_ms", "source_ref"),
              t0_runs_rows)
    write_csv(pack / "t0_results.csv",
              ("commit_sha", "scenario", "test_id", "outcome", "duration_ms", "execution_order", "source_ref"),
              t0_results_rows)
    write_csv(pack / "selection.csv", kan22_replay.SELECTION_FIELDS, t123["selection_rows"])
    write_csv(pack / "rankings.csv", kan22_replay.RANK_FIELDS, t123["ranking_rows"])
    write_csv(pack / "overhead.csv", kan22_replay.OVERHEAD_FIELDS, t123["overhead_rows"])

    if campaign:
        return consolidate_campaign(pack, out_dir, t123, t0_entries, campaign_runs,
                                    durable_meta, technical_cutoff, historical_cutoffs or {},
                                    inventory_t1_ref)

    # Build KAN-23 manifesto using Model B startup (plan_origin_mid_ms, approved in KAN-28)
    # Chronological technical availability: each prior T0 available 1s before target cutoff
    references = {}
    for pos, e in sorted(t0_entries.items()):
        references[e["sha"]] = {
            "attempt": e["attempt_id"],
            "available_at": e["finish"],
            "configuration": config_id,
        }

    # Evaluate main consecutive targets (e.g. 58..60 or 58..63) and technical validation target (50 if present)
    t1_non_holdout = {p for p in t123["seen_t1_positions"] if p != HOLDOUT}
    main_eval = [p for p in sorted(t0_entries) if p != 50 and p in t1_non_holdout and (p - 1) in t0_entries]
    eval_positions = ([50] if (50 in t0_entries and 49 in t0_entries) else []) + main_eval

    targets = {}
    for pos in eval_positions:
        e = t0_entries[pos]
        prev = t0_entries[pos - 1]
        clk = e["resumo"]["clock"]
        # Model B startup (prepare + runner init until JUnit plan start) from measured T0 on same commit/image
        startup_b_ms = round((clk["plan_origin_lower_ns"] + clk["plan_origin_upper_ns"]) / 2_000_000)
        cutoff = (datetime.fromisoformat(prev["finish"]) + timedelta(seconds=1)).isoformat()
        lot_name, lot_commit = t123["lot_by_pos"][pos]
        sel_ref = f"evidencias/KAN-18/{lot_name}/manifesto.json@{lot_commit}#posicao-{pos:03d}"
        rank_refs = {
            "T1": sel_ref,
            "T2": f"{FROZEN_50_DIR}/rankings.csv@{FREEZE_50}#T2" if pos == 50 else f"{t123['consolidado_doc']}#janela-50-T2",
            "T3": f"{FROZEN_50_DIR}/rankings.csv@{FREEZE_50}#T3" if pos == 50 else f"{t123['consolidado_doc']}#janela-50-T3",
        }
        targets[e["sha"]] = {
            "cutoff": cutoff,
            "configuration": config_id,
            "selection_ref": sel_ref,
            "ranking_refs": rank_refs,
            "startup": {
                sc: {"duration_ms": str(startup_b_ms), "source_ref": f"{e['attempt_id']}#plan_origin_mid_ms"}
                for sc in ("T0", "T1", "T2", "T3")
            },
        }

    manifesto_kan23 = {
        "contract_version": "0.1.0",
        "data_kind": "technical_consolidated_kan29_window",
        "references": references,
        "targets": targets,
    }
    (pack / "manifesto.json").write_text(json.dumps(manifesto_kan23, indent=2) + "\n", encoding="utf-8")

    replay_out = kan23_simular.simular(pack)
    (out_dir / "replay_kan23.json").write_text(json.dumps(replay_out, indent=2) + "\n", encoding="utf-8")
    metricas_out = avaliar_metricas(pack, replay_out)
    (out_dir / "metricas_kan25_27.json").write_text(json.dumps(metricas_out, indent=2) + "\n", encoding="utf-8")

    # Separate main consecutive window [58, 59, 60] from technical validation [50] and synthetic auxiliary [50 mutantes]
    cuts_by_key = {(c["commit_order"], c["scenario"], c["percent"]): c for c in replay_out["cuts"]}
    rev_by_pos = {r["commit_order"]: r for r in metricas_out["revisoes"]}

    def summarize_position(pos):
        rev = rev_by_pos[pos]
        t0_e = t0_entries[pos]
        ref_cut = cuts_by_key[(pos, "T0", 25)]
        return {
            "position": pos,
            "commit_sha": rev["commit_sha"],
            "reference_t0_position": ref_cut["reference"]["commit_order"],
            "reference_t0_sha": ref_cut["reference"]["commit_sha"],
            "reference_t0_wall_ms": ref_cut["reference"]["suite_duration_ms"],
            "t0_current_clock": t0_e["resumo"]["clock"],
            "t0_current_maven_totals": t0_e["resumo"].get("maven_totals"),
            "rq1": rev["rq1"],
            "rq2_by_budget": {
                str(p): {
                    "budget_ms": cuts_by_key[(pos, "T0", p)]["budget_ms"],
                    "scenarios": {
                        c["scenario"]: {
                            "status": cuts_by_key[(pos, c["scenario"], p)]["status"],
                            "completed_methods": len(cuts_by_key[(pos, c["scenario"], p)]["prefix"] or []),
                            "detected_failures": c["detectadas"],
                            "proportion": c["proporcao"],
                            "first_failure_state": c["estado_primeira_falha"],
                        }
                        for c in rev["rq2"] if c["percent"] == p
                    },
                }
                for p in (25, 50, 75)
            },
            "apfdc": rev["apfdc"],
        }

    # Auxiliary synthetic evidence (kept strictly separate)
    aux_raw = git_show(AUX_EVAL_50, "evidencias/KAN-19/avaliacao-expansao50.json")
    aux_data = json.loads(aux_raw)

    # Full 100-commit coverage audit
    t1_set = set(t123["seen_t1_positions"])
    t0_set = set(t0_entries.keys())
    eval_set = set(eval_positions)
    cov_counts = Counter()
    for p in range(1, 101):
        if p == HOLDOUT:
            cov_counts["excluded_holdout"] += 1
        elif p in eval_set:
            cov_counts["complete_t0_t3_evaluated"] += 1
        elif p in t0_set:
            cov_counts["t0_reference_only"] += 1
        elif p in t1_set:
            cov_counts["t1_frozen_missing_t0"] += 1
        else:
            cov_counts["missing_t0_and_t1"] += 1

    package_hashes = {p.name: digest(p.read_bytes()) for p in sorted(pack.iterdir()) if p.is_file()}

    consolidated = {
        "ticket": "KAN-29",
        "contract_version": "0.1.0",
        "data_kind": "technical_consolidated_kan29_window",
        "official_full_100_campaign": False,
        "holdout": {"position": HOLDOUT, "labels_read": False, "excluded_from_pack": True},
        "environment": {
            "image_id": image_id,
            "image_base_label": win_manifest["image_base_label"],
            "configuration_id": config_id,
            "python": platform.python_version(),
            "scikit_learn": version("scikit-learn"),
            "startup_model": "Modelo B (plan_origin_mid_ms = prepare_ms + runner_init, aprovado na KAN-28)",
        },
        "sources": {
            "t1_lots": t123["lot_sources"],
            "kan22_training_freeze": FREEZE_50,
            "kan22_cadence": 10,
            "kan22_historical_ranking_rows": t123["historical_ranking_rows"],
            "t0_window_positions": sorted(t0_entries.keys()),
            "t0_attempts": {
                str(pos): {
                    "sha": e["sha"],
                    "attempt_id": e["attempt_id"],
                    "origin": e["origin"],
                    "finish": e["finish"],
                    "wall_ms": e["resumo"]["clock"]["wall_ms"],
                    "matched_cases": e["resumo"]["matched_cases"],
                    "xml_cases": e["resumo"]["xml_cases"],
                    "gaps": e["resumo"]["gaps"],
                    "maven_totals": e["resumo"].get("maven_totals"),
                }
                for pos, e in sorted(t0_entries.items())
            },
        },
        "coverage_100_commits": {
            "counts": dict(cov_counts),
            "t1_frozen_positions": sorted(t1_set),
            "t0_instrumented_positions": sorted(t0_set),
            "evaluated_main_consecutive_positions": main_eval,
            "evaluated_technical_validation_positions": [50] if 50 in eval_set else [],
            "missing_t1_count": 100 - len(t1_set),
            "missing_t0_count": 100 - len(t0_set),
        },
        "main_consecutive_results": [summarize_position(p) for p in main_eval],
        "technical_validation_results": [summarize_position(50)] if 50 in eval_set else [],
        "auxiliary_synthetic_evidence_separate": {
            "source": f"{AUX_EVAL_50}:evidencias/KAN-19/avaliacao-expansao50.json",
            "source_sha256": digest(aux_raw),
            "position": 50,
            "note": "Evidencia auxiliar de 4 mutantes sinteticos na revisao 50; mantida separada do oraculo natural T0.",
            "mutants_total": aux_data["denominador_mutantes"],
            "detected_by_scenario": aux_data["detectados"],
        },
        "kan15_package_sha256": package_hashes,
        "cobertura_rq2": metricas_out["cobertura_rq2"],
    }
    if durable_meta:
        consolidated["durable_inputs"] = durable_meta
    return consolidated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("t0_window_dir", type=Path, nargs="?", help="Diretorio gerado por coletar_t0_janela.py")
    parser.add_argument("--extra-t0-dir", type=Path, action="append", default=[], help="Diretorio adicional com coleta T0 consecutiva")
    parser.add_argument("--t0-49-50-dir", type=Path, default=None, help="Opcional: rodada-v1 da KAN-28 com T0 49 e 50")
    parser.add_argument("--ate-lote", choices=("04", *EXTRA_LOTS), default="04", help="Ultimo lote congelado T1 a incluir")
    parser.add_argument("--corte-tecnico", help="Instante ISO 8601 com fuso")
    parser.add_argument("--cortes-historicos", type=Path,
                        help="JSON com cutoffs e publicações T0 históricas comprovados")
    parser.add_argument("--rf-strategy", choices=("baseline", "ponderacao"), default="baseline")
    parser.add_argument("--inventario-t1-ref", help="SHA Git completo dos deltas T1 11–17")
    parser.add_argument("--work-dir", type=Path, required=True, help="Diretorio local de saida do pacote KAN-15")
    parser.add_argument("--saida", type=Path, required=True, help="JSON consolidado versionavel")
    args = parser.parse_args()
    if args.t0_window_dir is None:
        if not args.corte_tecnico:
            parser.error("informe t0_window_dir ou --corte-tecnico")
        args.t0_window_dir = BASE / "insumos-t0-57-60"
        args.extra_t0_dir = [BASE / f"insumos-t0-{label}" for label in T0_PACKAGES if label != "57-60"] + args.extra_t0_dir
        args.extra_t0_dir.extend(sorted(BASE.glob("insumos-t0-fila-*")))
        args.extra_t0_dir = list(dict.fromkeys(p.resolve() for p in args.extra_t0_dir))
        args.t0_49_50_dir = args.t0_49_50_dir or BASE.parent / "KAN-28" / "insumos-rodada-v1"
    historical = (json.loads(args.cortes_historicos.read_text(encoding="utf-8"))
                  if args.cortes_historicos else None)
    if historical is not None and not args.corte_tecnico:
        parser.error("--cortes-historicos exige --corte-tecnico")
    result = consolidate(
        args.t0_window_dir,
        args.work_dir,
        args.t0_49_50_dir,
        extra_t0_dirs=args.extra_t0_dir,
        ate_lote=args.ate_lote,
        technical_cutoff=args.corte_tecnico,
        historical_cutoffs=historical,
        rf_strategy=args.rf_strategy,
        inventory_t1_ref=args.inventario_t1_ref,
    )
    args.saida.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.saida}")


if __name__ == "__main__":
    main()
