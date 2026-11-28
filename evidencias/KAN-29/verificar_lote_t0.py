"""Verifica a integridade e a cobertura de um lote T0 concluído ou parcial."""

import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from coletar_t0_janela import load_positions, sha256_file


def conferir_hash(caminho, esperado):
    if sha256_file(caminho) != esperado:
        raise ValueError(f"hash divergente: {caminho}")


def validar(pasta):
    manifesto = json.loads((pasta / "coleta_t0_manifesto.json").read_text(encoding="utf-8"))
    auditados = load_positions()
    planejados = manifesto["positions"]
    tentativas = manifesto["attempts"]
    incidentes = manifesto.get("incidents", [])
    interrompido = manifesto.get("in_progress")
    registrados = [t["position"] for t in tentativas + incidentes]
    if interrompido:
        registrados.append(interrompido["position"])
    if (96 in planejados or len(set(planejados)) != len(planejados)
            or not set(planejados) <= auditados.keys()):
        raise ValueError("posições inválidas para a campanha")
    if len(set(registrados)) != len(registrados) or set(registrados) != set(planejados[:len(registrados)]):
        raise ValueError("checkpoint incompatível com o plano")
    for incidente in incidentes:
        pos = incidente["position"]
        rotulo = f"pos-{pos:03d}"
        if (incidente["sha"] != auditados[pos] or incidente["label"] != rotulo
                or incidente["source_ref"] != f"evidencias/KAN-29/local/{pasta.name}/{rotulo}/"
                or incidente["status"] not in {"failed_revision", "blocked_system"}):
            raise ValueError(f"{rotulo}: incidente incompatível")
        for nome, esperado in incidente["artifact_sha256"].items():
            conferir_hash(pasta / rotulo / nome, esperado)
    resultados = []
    for tentativa in tentativas:
        posicao = tentativa["position"]
        sha = auditados[posicao]
        rotulo = f"pos-{posicao:03d}"
        natural = (tentativa["exit_code"] == 1
                   and tentativa.get("execution_classification") == "complete_natural_failure")
        if (tentativa["sha"] != sha or tentativa["label"] != rotulo
                or tentativa["image"] != manifesto["image_id"] or (tentativa["exit_code"] != 0 and not natural)):
            raise ValueError(f"{rotulo}: tentativa incompatível com o manifesto")
        marco = [datetime.fromisoformat(tentativa[k])
                 for k in ("start", "finish", "derived_available_locally_at")]
        if not marco[0] < marco[1] <= marco[2]:
            raise ValueError(f"{rotulo}: disponibilidade inválida")
        base = pasta / rotulo
        derivados = base / "derivados"
        conferir_hash(base / "fonte.tar", tentativa["archive_sha256"])
        for nome, esperado in tentativa["derived_sha256"].items():
            conferir_hash(derivados / nome, esperado)
        resumo = json.loads((derivados / "resumo.json").read_text(encoding="utf-8"))
        for nome, esperado in resumo["sha256"].items():
            conferir_hash(base / "evidencia" / nome, esperado)
        conferir_hash(base / "maven.log", resumo["maven_log_sha256"])
        maven, xml, relogio = resumo["maven_totals"], resumo["xml_outcomes"], resumo["clock"]
        if (resumo["gaps"] or resumo["xml_cases"] != resumo["matched_cases"]
                or maven["tests"] != resumo["matched_cases"] or maven["skipped"] != xml.get("skip", 0)
                or maven["failures"] + maven["errors"] != xml.get("fail", 0)
                or xml != resumo["matched_outcomes"]):
            raise ValueError(f"{rotulo}: cobertura ou totais divergentes")
        if natural and not (
                xml.get("fail", 0) > 0 and resumo.get("execution_classification") == "complete_natural_failure"
                and resumo.get("surefire_final_summary") and resumo.get("surefire_failure_reported")
                and resumo.get("surefire_fork_dumps") == []):
            raise ValueError(f"{rotulo}: a falha natural não foi confirmada")
        fases = ("prepare_ms", "runner_ms", "reports_ms")
        if (sum(relogio[k] for k in fases) != relogio["wall_ms"]
                or relogio["plan_origin_interval_width_ns"] <= 0):
            raise ValueError(f"{rotulo}: fases ou relógio inválidos")
        with (derivados / "t0_results.csv").open(encoding="utf-8", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo))
        with (derivados / "t0_runs.csv").open(encoding="utf-8", newline="") as arquivo:
            runs = list(csv.DictReader(arquivo))
        ordens = [int(r["execution_order"]) for r in linhas if r["execution_order"]]
        sem_duracao = [r for r in linhas if not r["duration_ms"]]
        if (len(runs) != 1 or runs[0]["run_status"] != "complete"
                or runs[0]["commit_sha"] != sha or runs[0]["scenario"] != "T0"
                or int(runs[0]["suite_duration_ms"]) != relogio["wall_ms"]
                or len({r["test_id"] for r in linhas}) != len(linhas)
                or any(r["commit_sha"] != sha or r["scenario"] != "T0" for r in linhas)
                or len(ordens) != resumo["methods_with_start"]
                or ordens != list(range(1, len(ordens) + 1))
                or len(linhas) - len(sem_duracao) != resumo["methods_with_duration"]
                or any(r["outcome"] != "skip" for r in sem_duracao)):
            raise ValueError(f"{rotulo}: exportação KAN-15 inconsistente")
        resultados.append({
            "position": posicao, "sha": sha, "available_at": marco[2].isoformat(),
            "xml_cases": resumo["matched_cases"], "xml_outcomes": xml,
            "methods": len(linhas), "method_outcomes": Counter(r["outcome"] for r in linhas),
            "methods_with_order": len(ordens), "methods_without_duration": len(sem_duracao),
            "raw_files_verified": len(resumo["sha256"]), "clock": relogio,
        })
    return {"planned": planejados, "pending": planejados[len(registrados):], "attempts": resultados,
            "incidents": incidentes, "interrupted": interrompido}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    args = parser.parse_args()
    print(json.dumps(validar(args.pasta), indent=2))
