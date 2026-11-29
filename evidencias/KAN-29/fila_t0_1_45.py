"""Planeja um único lote T0 da fila 1–45. Docker só é usado com --executar."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from coletar_t0_janela import BASE, load_positions, sha256_file


def ler_fila(local):
    auditados = load_positions()
    completos = set()
    incidentes = []
    for pasta in sorted(local.glob("t0-fila-*")):
        manifesto = pasta / "coleta_t0_manifesto.json"
        if not manifesto.is_file():
            continue
        dados = json.loads(manifesto.read_text(encoding="utf-8"))
        for tentativa in dados["attempts"]:
            pos = tentativa["position"]
            derivados = pasta / tentativa["label"] / "derivados"
            hashes = tentativa["derived_sha256"]
            if (pos not in range(1, 46) or tentativa["sha"] != auditados[pos]
                    or (tentativa["exit_code"] and tentativa.get("execution_classification") != "complete_natural_failure")
                    or tentativa["reconciliation_summary"]["gaps"]
                    or not {"t0_runs.csv", "t0_results.csv", "resumo.json"} <= hashes.keys()
                    or any(sha256_file(derivados / nome) != h for nome, h in hashes.items())):
                raise ValueError(f"Checkpoint inválido: {manifesto} posição {pos}")
            completos.add(pos)
        erros = dados.get("incidents", [])
        if dados.get("in_progress"):
            erros = [*erros, {**dados["in_progress"], "status": "interrupted",
                             "kind": "checkpoint_without_completion"}]
        for erro in erros:
            pos = erro["position"]
            if pos not in range(1, 46) or erro["sha"] != auditados[pos]:
                raise ValueError(f"Incidente inválido: {manifesto} posição {pos}")
            incidentes.append({**erro, "manifest": str(manifesto)})
    return completos, incidentes


def planejar(local, tamanho, retry=()):
    feitos, incidentes = ler_fila(local)
    erros = {e["position"] for e in incidentes} - feitos
    pendentes = sorted(set(range(1, 46)) - feitos - erros)
    if retry and (len(retry) > tamanho or len(set(retry)) != len(retry) or set(retry) - erros):
        raise ValueError("Retry exige posições únicas com incidente e dentro do tamanho do lote")
    return {"completed": sorted(feitos), "pending": pendentes, "retry_required": sorted(erros),
            "incidents": incidentes, "next_batch": list(retry) if retry else pendentes[:tamanho]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tamanho", type=int, default=3, choices=range(1, 11))
    parser.add_argument("--junit-dir", type=Path)
    parser.add_argument("--retry", type=int, nargs="+", default=[])
    parser.add_argument("--executar", action="store_true",
                        help="Use somente após a coordenação liberar a janela T1")
    args = parser.parse_args()
    plano = planejar(BASE / "local", args.tamanho, args.retry)
    lote = plano["next_batch"]
    if not lote:
        print(json.dumps(plano, indent=2))
        return
    run_id = f"t0-fila-{lote[0]:03d}-{lote[-1]:03d}"
    prefixo = run_id
    numero = 1
    while (BASE / "local" / run_id).exists():
        numero += 1
        run_id = f"{prefixo}-r{numero}"
    comando = [sys.executable, "-B", str(BASE / "coletar_t0_janela.py"),
               run_id, "--posicoes", *map(str, lote)]
    if args.junit_dir:
        comando.extend(("--junit-dir", str(args.junit_dir)))
    print(json.dumps({**plano, "command": comando}, indent=2), flush=True)
    if args.executar:
        if subprocess.check_output(["docker", "ps", "-q"], text=True).strip():
            raise RuntimeError("Há contêineres ativos. Aguarde a janela exclusiva de medição.")
        subprocess.run(comando, check=True)


if __name__ == "__main__":
    main()
