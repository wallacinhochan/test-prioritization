"""Exporta os Lotes 08 (86..95), 09 (51..57) e 10 (97..99) preservando todos os lotes anteriores intactos."""
import argparse
import csv
import json
import re
import subprocess
import sys
import tarfile
from collections import defaultdict
from importlib import import_module
from pathlib import Path

common = import_module("congelar-expansao")
baseline = import_module("validar-expansao")
HERE = Path(__file__).resolve().parent
OLD = HERE / "congelado-expansao-v1"
PREVIOUS = "ef577158bc012d87784bbfab1b9ccb4ee80cf812"

BASE_PRIOR_LOTS = (
    ("02", HERE / "congelado-expansao-lote-02", "41a22e394de36512921bad82a4a28d029d8bb55f"),
    ("03", HERE / "congelado-expansao-lote-03", "ba7f204693007f18db648fdf16e34f52c62397f7"),
    ("04", HERE / "congelado-expansao-lote-04", "767f08b6dc2fe203d925bd9f97883028c3af551d"),
    ("05", HERE / "congelado-expansao-lote-05", "9b309af2cd45780637db33f46e4859a2c7da7f16"),
    ("06", HERE / "congelado-expansao-lote-06", "24df14fd8007f030bdcaaba18198030243e7af45"),
    ("07", HERE / "congelado-expansao-lote-07", "f1e6ccea4ce714084860438dfb24450475899957"),
)

LOT_CONFIG = {
    "08": (tuple(range(86, 96)), 51),
    "09": (tuple(range(51, 58)), 58),
    "10": (tuple(range(97, 100)), 61),
}


def main(lote, run, upstream, out, *, commit_lote08=None, commit_lote09=None, custom_targets=None, custom_prior=()):
    custom = custom_targets is not None
    targets, expected_total = (custom_targets, None) if custom else LOT_CONFIG[lote]
    destination = f"evidencias/KAN-18/congelado-expansao-lote-{lote}"

    prior_lots = list(BASE_PRIOR_LOTS)
    if lote in ("09", "10"):
        assert commit_lote08, "--commit-lote08 obrigatorio para exportar lote 09/10"
        prior_lots.append(("08", HERE / "congelado-expansao-lote-08", commit_lote08))
    if lote == "10":
        assert commit_lote09, "--commit-lote09 obrigatorio para exportar lote 10"
        prior_lots.append(("09", HERE / "congelado-expansao-lote-09", commit_lote09))

    prior_lots.extend(custom_prior)
    previous = common.manifest_data(OLD / "manifesto.json")
    for name, expected in previous["saidas_sha256"].items():
        assert common.hash_file(OLD / name) == expected, name

    prior_hashes = {}
    occupied = set()
    for _, prior, commit_sha in prior_lots:
        prior_manifest = common.manifest_data(prior / "manifesto.json")
        for name, expected in prior_manifest["saidas_sha256"].items():
            assert common.hash_file(prior / name) == expected, name
        prior_hashes[commit_sha] = common.hash_file(prior / "manifesto.json")
        occupied.update(row["sha"] for row in common.rows(prior / "cobertura.csv"))

    audit = common.rows(OLD / "cobertura.csv")
    assert len(audit) == 100 and [int(row["posicao"]) for row in audit if row["holdout"] == "true"] == [96]

    times = common.rows(run / "tempos.csv")
    measured = {row["fase"]: (int(row["ns"]), int(row["rc"])) for row in times}
    assert len(measured) == len(times) and all(ns >= 0 for ns, _ in measured.values())

    output = defaultdict(list)
    entries = {}
    unavailable = {}
    git = ["git", "-c", "safe.directory=*", f"--git-dir={upstream.resolve()}"]

    for pos in targets:
        row = audit[pos - 1]
        assert row["estado_selecao"] == "indisponivel" and row["holdout"] == "false"
        sha, parent = row["sha"], row["pai"]
        assert (pos == 1 or parent == audit[pos - 2]["sha"]) and sha not in occupied
        assert subprocess.check_output([*git, "rev-parse", f"{sha}^1"], text=True).strip() == parent

        folder = run / str(pos)
        assert common.lines(folder / "sha") == [sha] and common.lines(run / f"{pos}.parent") == [parent]
        for archive, expected in ((f"{pos}.tar", sha), (f"{parent}.tar", parent)):
            with (run / archive).open("rb") as stream:
                identity = subprocess.check_output([*git, "get-tar-commit-id"], stdin=stream).decode().strip()
            assert identity == expected, archive

        diff = subprocess.check_output([*git, "diff", "--no-renames", "--name-status", parent, sha],
                                       text=True).splitlines()
        assert common.lines(folder / "diff.txt") == diff

        control_path = folder / "controle.status"
        if custom and (not control_path.exists() or common.lines(control_path) == ["coleta_incompleta"]):
            phases = {phase: {"ns": ns, "rc": rc} for phase, (ns, rc) in measured.items()
                      if phase.endswith(f"_{pos}") or (pos == targets[0] and phase == "inicializacao")}
            logs = {path.name: common.hash_file(path) for path in sorted(folder.glob("*.log"))}
            unavailable[f"posicao-{pos:03}"] = {"sha": sha, "pai": parent, "fases_ns_rc": phases,
                                              "motivo": "coleta_incompleta", "logs_sha256": logs}
            continue
        fallback = (folder / "fallback").read_text(encoding="utf-8").strip()
        continuity = common.lines(folder / "continuidade")[0]
        candidates = common.inventory(folder / "metodos.tsv")
        assert candidates and measured[f"inventario_jdeps_{pos}"][1] == 0
        expected_roots = set(common.lines(folder / "expanded-roots.txt"))

        if fallback:
            assert continuity == "fallback"
            assert common.lines(folder / "controle.status") == ["fallback_integral"]
            assert expected_roots == set(common.lines(folder / "classes.txt"))
            pure = None
            pure_roots = set()
        else:
            control_method = common.lines(folder / "controle.status")
            assert control_method == ["equivalente"] or (custom and control_method == ["selo_e_saida_validados"])
            assert all(measured[f"{phase}_{pos}"][1] == 0 for phase in
                       ("dirts", "selo", "selecao", "expansao"))
            pure_roots = set(common.lines(folder / "dirts-roots.txt"))
            prev_seal = (run / "inicializacao.hashes" if pos == targets[0] else run / str(pos - 1) / "continuo.hashes")
            if continuity == "incremental":
                assert common.hash_file(prev_seal) == common.hash_file(folder / "estado-pai.hashes")
            elif continuity == "reconstruido" or (custom and continuity == "reancorado_primeiro_pai"):
                assert measured[f"reconstrucao_{pos}"][1] == 0
            else:
                raise AssertionError(f"Continuidade desconhecida na posição {pos}: {continuity}")
            for filename in ("estado-pai.hashes", "continuo.hashes"):
                seal_names = {line.split("  ", 1)[1] for line in common.lines(folder / filename)}
                assert all(any(name.startswith(f".dirts/{prefix}_") for name in seal_names)
                           for prefix in ("graph", "checksums", "cuMapping")), (pos, filename)
            if control_method == ["equivalente"]:
                assert "DIRTS included: []" in common.lines(folder / "isolado/controle.log")
                assert measured[f"validacao_isolada_{pos}"][1] == 0
                assert pure_roots == set(common.lines(folder / "isolado/dirts-roots.txt"))
            elif continuity == "reancorado_primeiro_pai":
                assert measured[f"controle_sem_diff_{pos}"][1] == 0
                assert "DIRTS included: []" in common.lines(folder / "controle-pai.log")
            pure = {test for test, root in candidates.items() if root in pure_roots}

        included = {test for test, root in candidates.items() if root in expected_roots}
        changed = {match.group(1).replace("/", ".") for line in diff
                   if (match := re.fullmatch(r"[AM]\tsrc/main/java/([A-Za-z0-9_$/]+)\.java", line))}
        assert changed == set(common.lines(folder / "changed-prod.txt"))

        graph = folder / "jdeps.txt"
        graph_hash = common.hash_file(graph)
        edges = defaultdict(set)
        if fallback:
            assert included == candidates.keys()
        else:
            graph_text = graph.read_text(encoding="utf-8")
            assert baseline.expand(pure, set(candidates), graph_text, changed) == included
            for line in graph_text.splitlines():
                matched = common.EDGE.fullmatch(line)
                if matched:
                    src, dst = (name.split("$", 1)[0] for name in matched.groups())
                    if dst in changed:
                        edges[src].add(dst)

        ref = f"{destination}/manifesto.json#posicao-{pos:03}"
        for test in sorted(candidates):
            selected = test in included
            reason = "fallback" if fallback else "dependency" if selected else "no_dependency"
            output["selection"].append((sha, "T1", test, str(selected).lower(), reason, ref))
        for rank, test in enumerate(sorted(included), 1):
            output["rankings"].append((sha, "T1", test, rank, "", ref))

        selected_roots = {candidates[test] for test in included}
        for root in sorted(selected_roots):
            evidence = edges[root]
            state = "fallback" if fallback else "direta_jdeps" if evidence else "sem_evidencia_rota"
            output["rotas"].append((sha, root, "" if pure is None else str(root in pure_roots).lower(), "true",
                                    str(bool(fallback)).lower(), "|".join(sorted(evidence)),
                                    graph_hash if evidence else "", state))

        stages = {phase: {"ns": ns, "rc": rc} for phase, (ns, rc) in measured.items()
                  if re.search(fr"_{pos}$", phase) or (pos == targets[0] and phase == "inicializacao")}
        controls = {"pai_isolado", "dirts_pai_isolado", "controle_sem_diff", "dirts_alvo_isolado", "validacao_isolada"}
        production = sum(value["ns"] for phase, value in stages.items() if phase.rsplit("_", 1)[0] not in controls)
        cost = (production + 500000) // 1000000
        output["overhead"].append((sha, "T1", "selection", "measured", cost, ref))
        output["cobertura"].append((pos, sha, parent, row["particao"], "false", "congelado",
                                    continuity, len(candidates), "" if pure is None else len(pure),
                                    len(included), str(bool(fallback)).lower()))

        hashes = {}
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                hashes[path.relative_to(run).as_posix()] = common.hash_file(path)
        entries[f"posicao-{pos:03}"] = {
            "posicao": pos, "sha": sha, "pai": parent, "diff_nome_status": diff,
            "continuidade": continuity, "fallback": fallback or None,
            "controle": common.lines(folder / "controle.status")[0],
            "selos_estado_sha256": {role: common.hash_file(folder / name) if (folder / name).is_file() else None
                                    for role, name in (("pai", "estado-pai.hashes"), ("alvo", "continuo.hashes"))},
            "classes_raiz": {"dirts": None if pure is None else len(pure_roots), "t1": len(selected_roots)},
            "candidatos": len(candidates), "dirts_puro": None if pure is None else len(pure),
            "selecionados": len(included),
            "sha256_conjuntos": {"t0": common.hash_set(candidates), "t1": common.hash_set(included),
                                 "dirts": None if pure is None else common.hash_set(pure)},
            "selection_ns": production, "tentativa_selection_ns": production,
            "fases_ns_rc": stages, "entradas_sha256": hashes,
        }

    out.mkdir(parents=True)
    (out / ".gitattributes").write_bytes(b"*.csv -text\n*.json -text\n")
    for name in ("selection", "rankings", "overhead", "rotas", "cobertura"):
        common.write_csv(out / f"{name}.csv", output[name], name)

    publications = (("base", OLD), *((lbl, p) for lbl, p, _ in prior_lots), (lote, out))
    availability = {}
    for label, publication in publications:
        costs = {row["commit_sha"]: row for row in common.rows(publication / "overhead.csv")}
        for row in common.rows(publication / "cobertura.csv"):
            if row["estado_selecao"] != "congelado":
                continue
            sha = row["sha"]
            assert sha not in availability and sha in costs
            cost = costs[sha]
            availability[sha] = (label, row["continuidade"], row["candidatos"], row["selecionados"],
                                 row["fallback"], cost["measurement_status"], cost["duration_ms"])
    if custom:
        expected_total = sum(row["estado_selecao"] == "congelado" for row in audit) + len(occupied) + len(entries)
    assert len(availability) == expected_total
    with (out / "disponibilidade.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("posicao", "sha", "pai", "particao", "holdout", "estado_selecao", "lote",
                         "continuidade", "candidatos", "selecionados", "fallback", "estado_custo_t1",
                         "custo_selecao_ms"))
        for row in audit:
            details = availability.get(row["sha"])
            writer.writerow((*[row[key] for key in ("posicao", "sha", "pai", "particao", "holdout")],
                             "congelado" if details else "indisponivel", *(details or ("",) * 7)))

    image_id = (run / "image-id.txt").read_text(encoding="utf-8").strip() if (run / "image-id.txt").is_file() else None
    env_info = dict(previous["ambiente_reuso"])
    if image_id:
        env_info["imagem_dirts_local"] = image_id

    m = {
        "contrato": "0.1.0",
        "seletor": common.VERSION,
        "lote": lote,
        "publicacao_base": PREVIOUS,
        "manifesto_base_sha256": common.hash_file(OLD / "manifesto.json"),
        "manifestos_lotes_anteriores_sha256": prior_hashes,
        "ordem": previous["ordem"],
        "politica": previous["politica"],
        "fallback": previous["fallback"],
        "ambiente": env_info,
        "holdout": previous["holdout"],
        "cobertura": {"posicoes_delta": [item["posicao"] for item in entries.values()], "soma_com_base": expected_total, "lacunas": 100 - expected_total},
        "execucao_fisica_de_testes": False,
        "custo": "inicializacao atribuida ao primeiro alvo; selecao ate lista pronta; controles isolados fora do overhead",
        "entradas_comuns_sha256": {p.name: common.hash_file(p) for p in sorted(run.iterdir()) if p.is_file()},
        "codigo_exportador_sha256_lf": common.digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
        "revisoes": entries,
        "saidas_sha256": {p.name: common.hash_file(p) for p in sorted(out.glob("*.csv"))},
    }
    if custom:
        m["indisponibilidades_da_coleta"] = unavailable
        m["validacao"] = "reproducao isolada no piloto; controle sem diff por ancora e selo por alvo na serie"
    final = targets[-1]
    checkpoint = run / f"estado-{final}.tar"
    if checkpoint.exists():
        seal_path = run / f"estado-{final}.hashes"
        sha_path = run / f"estado-{final}.sha"
        seal = dict((name, checksum) for checksum, name in
                    (line.split("  ", 1) for line in common.lines(seal_path)))
        assert common.hash_file(seal_path) == common.hash_file(run / str(final) / "continuo.hashes")
        assert common.lines(sha_path) == [entries[f"posicao-{final:03}"]["sha"]]
        exported = {}
        with tarfile.open(checkpoint) as archive:
            for member in archive:
                assert member.isdir() or member.isfile(), member.name
                if member.isfile():
                    assert member.name.startswith(".dirts/") and member.name not in exported
                    exported[member.name] = common.digest(archive.extractfile(member).read())
        assert exported == seal
        m["checkpoint_local"] = {
            "sha": common.lines(sha_path)[0],
            "arquivo": checkpoint.name,
            "sha256": common.hash_file(checkpoint),
            "selo_sha256": common.hash_file(seal_path),
        }
    (out / "manifesto.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n",
                                        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lote", choices=sorted(LOT_CONFIG))
    parser.add_argument("run", type=Path)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--commit-lote08", default=None)
    parser.add_argument("--commit-lote09", default=None)
    args = parser.parse_args()
    main(
        args.lote,
        args.run.resolve(),
        args.upstream.resolve(),
        args.out.resolve(),
        commit_lote08=args.commit_lote08,
        commit_lote09=args.commit_lote09,
    )
