"""Verify the complete T1 freeze from tracked Git artifacts, without Docker or an oracle."""
import json
import subprocess
import sys
from collections import Counter
from importlib import import_module
from pathlib import Path

check = import_module("verificar-lote10")
BASE = "959c7b20f655241e07fdb625633d8c38955e841e"
NEW = tuple(f"congelado-expansao-lote-{number}" for number in range(11, 18))
WINDOWS = ((1, 3), (5, 10), (12, 14), (16, 25), (27, 38), (40, 41), (43, 45))
CONTROLS = {"pai_isolado", "dirts_pai_isolado", "controle_sem_diff", "dirts_alvo_isolado", "validacao_isolada"}


def main(root):
    git_root = root.parents[1]
    pinned_paths = [(root / name).relative_to(git_root).as_posix() for name in check.PUBLICATIONS]
    subprocess.run(["git", "-C", str(git_root), "diff", "--exit-code", BASE, "--", *pinned_paths], check=True)
    baseline = check.table(root / check.PUBLICATIONS[-1] / "disponibilidade.csv")[1]
    expected_positions = {int(row["posicao"]) for row in baseline if row["estado_selecao"] == "indisponivel"}
    assert len(expected_positions) == 39
    check.main(root, publications=(*check.PUBLICATIONS, *NEW), expected=100, positions=(43, 44, 45))
    final = check.table(root / NEW[-1] / "disponibilidade.csv")[1]
    for initial, closed in zip(baseline, final, strict=True):
        if initial["estado_selecao"] == "congelado":
            assert initial == closed, closed["sha"]

    positions = set()
    fallbacks = Counter()
    total_ms = 0
    folders = [root / item for item in check.PUBLICATIONS]
    details = []
    for name, (first, last) in zip(NEW, WINDOWS, strict=True):
        folder = root / name
        document = json.loads((folder / "manifesto.json").read_text(encoding="utf-8"))
        assert not document["indisponibilidades_da_coleta"]
        assert document["holdout"]["rotulos_lidos"] is False
        assert set(document["manifestos_lotes_anteriores_sha256"].values()) == {
            check.sha256(previous / "manifesto.json") for previous in folders[1:]
        }
        rows = list(document["revisoes"].values())
        sequence = list(range(first, last + 1))
        assert document["cobertura"]["posicoes_delta"] == sequence
        assert [row["posicao"] for row in rows] == sequence
        assert not positions.intersection(sequence)
        positions.update(sequence)
        assert document["cobertura"]["soma_com_base"] == 61 + len(positions)
        costs = {row["commit_sha"]: row for row in check.table(folder / "overhead.csv")[1]}
        reasons = Counter()
        for item in check.table(folder / "selection.csv")[1]:
            reasons[item["commit_sha"], item["selection_reason"]] += 1
        per_window = Counter()
        for row in rows:
            audit = final[row["posicao"] - 1]
            sha = row["sha"]
            assert (sha, row["pai"]) == (audit["sha"], audit["pai"])
            attempts = row["fases_ns_rc"]
            assert attempts[f'inventario_jdeps_{row["posicao"]}']["rc"] == 0
            raw = sum(stage["ns"] for phase, stage in attempts.items() if phase.rsplit("_", 1)[0] not in CONTROLS)
            assert raw == row["selection_ns"]
            cost = costs[sha]
            assert cost["measurement_status"] == "measured"
            ms = (raw + 500_000) // 1_000_000
            assert int(cost["duration_ms"]) == ms
            total_ms += ms
            if reason := row["fallback"]:
                assert audit["fallback"] == "true"
                assert row["selecionados"] == row["candidatos"] == reasons[sha, "fallback"]
                assert row["dirts_puro"] is None
                fallbacks[reason] += 1
                per_window[reason] += 1
            else:
                assert audit["fallback"] == "false" and reasons[sha, "fallback"] == 0
                assert reasons[sha, "dependency"] == row["selecionados"]
                pos = row["posicao"]
                assert all(attempts[f"{phase}_{pos}"]["rc"] == 0 for phase in ("dirts", "selo", "selecao", "expansao"))
                if row["continuidade"] == "incremental":
                    assert row is not rows[0]
                    parent = rows[pos - first - 1]
                    assert row["pai"] == parent["sha"]
                    assert row["selos_estado_sha256"]["pai"] == parent["selos_estado_sha256"]["alvo"]
                else:
                    assert row["continuidade"] == "reancorado_primeiro_pai"
                    assert attempts[f"reconstrucao_{pos}"]["rc"] == attempts[f"controle_sem_diff_{pos}"]["rc"] == 0
        details.append({"lote": document["lote"], "posicoes": sequence, "fallbacks": dict(per_window)})
        folders.append(folder)
    assert positions == expected_positions and 96 not in positions
    print(json.dumps({"novas_revisoes": len(positions), "novas_com_custo": len(positions),
                      "novos_fallbacks": dict(fallbacks), "custo_total_novo_ms": total_ms,
                      "custos_acumulados": dict(Counter(row["estado_custo_t1"] for row in final)),
                      "fallbacks_acumulados": sum(row["fallback"] == "true" for row in final),
                      "lotes": details}, indent=2))


if __name__ == "__main__":
    main(Path(__file__).resolve().parent if len(sys.argv) == 1 else Path(sys.argv[1]).resolve())
