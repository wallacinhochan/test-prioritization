"""Planeja um único lote T0 da fila 1–45. Docker só é usado com --executar."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from coletar_t0_janela import BASE, load_positions, sha256_file


def comprovados():
    auditados = load_positions()
    completos = set()
    for pasta in sorted((BASE / "local").glob("t0-fila-*")):
        manifesto = pasta / "coleta_t0_manifesto.json"
        if not manifesto.is_file():
            continue
        for tentativa in json.loads(manifesto.read_text(encoding="utf-8"))["attempts"]:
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
    return completos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tamanho", type=int, default=3, choices=range(1, 11))
    parser.add_argument("--junit-dir", type=Path)
    parser.add_argument("--executar", action="store_true",
                        help="Use somente após a coordenação liberar a janela T1")
    args = parser.parse_args()
    feitos = comprovados()
    pendentes = [p for p in range(1, 46) if p not in feitos]
    lote = pendentes[:args.tamanho]
    if not lote:
        print("Fila T0 1–45 concluída.")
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
    print(json.dumps({"completed": sorted(feitos), "pending": pendentes,
                      "next_batch": lote, "command": comando}, indent=2), flush=True)
    if args.executar:
        if subprocess.check_output(["docker", "ps", "-q"], text=True).strip():
            raise RuntimeError("Há contêineres ativos. Aguarde a janela exclusiva de medição.")
        subprocess.run(comando, check=True)


if __name__ == "__main__":
    main()
