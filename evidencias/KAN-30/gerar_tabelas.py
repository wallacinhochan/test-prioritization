from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


SCENARIOS = ("T0", "T1", "T2", "T3")
BUDGETS = ("25", "50", "75")


def number(value):
    return "—" if value is None else str(value)


def fraction(value):
    return "indefinida" if value is None else f"{value:.2%}"


def render(data, digest):
    lines = [
        "# Tabelas do pacote KAN-29",
        "",
        f"SHA-256 do JSON de entrada `{digest}`.",
        "",
        f"Tipo de dados `{data['data_kind']}`. "
        f"Campanha integral oficial `{str(data['official_full_100_campaign']).lower()}`.",
        "",
        "O símbolo — indica valor ausente ou inaplicável. Proporções com denominador zero",
        "são indefinidas. T0 usa tempo de parede, e T1–T3 usam estimativa serial neste pacote.",
    ]
    for title, rows in (
        ("Janela consecutiva", data["main_consecutive_results"]),
        ("Validação técnica", data["technical_validation_results"]),
    ):
        lines += ["", f"## {title}", "", f"Revisões neste bloco: {len(rows)}.", ""]
        lines += [
            "| Posição e SHA | Cenário | Seleção elegível / T0 | Redução | Tempo total (ms) e modalidade | Preparo (ms) | Seleção (ms) | Features (ms) | Inferência (ms) | Treino (ms) | Detectadas / T0 | Proporção |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in rows:
            for metric in row["rq1"]:
                overhead = metric["overhead"]
                selection = f"{number(metric['testes_selecionados'])}/{number(metric['testes_t0'])}"
                detection = f"{number(metric['detectadas'])}/{number(metric['falhas_t0'])}"
                costs = [
                    number(overhead[phase]["duration_ms"])
                    if overhead[phase]["status"] != "not_applicable" else "—"
                    for phase in ("selection", "features", "inference")
                ]
                values = [
                    f"{row['position']} · `{row['commit_sha']}`",
                    metric["cenario"], selection, fraction(metric["reducao"]),
                    f"{number(metric['tempo_total_ms'])} · {number(metric['tipo_tempo_total'])}",
                    number(metric["preparo_ms"]),
                    *costs, number(metric["treinamento_ms"]), detection,
                    fraction(metric["proporcao"]) if metric["falhas_t0"] is not None
                    else "—",
                ]
                lines.append("| " + " | ".join(values) + " |")
        lines += [
            "",
            "Cada célula de cenário contém métodos concluídos / falhas detectadas / proporção / estado da primeira falha.",
            "",
            "| Posição (T0 de referência) | Corte | T0 | T1 | T2 | T3 |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for budget in BUDGETS:
            common = 0
            for row in rows:
                cut = row["rq2_by_budget"][budget]
                outcomes = [cut["scenarios"][scenario] for scenario in SCENARIOS]
                common += all(x["status"] == "available" for x in outcomes)
                cells = []
                for outcome in outcomes:
                    if outcome["status"] != "available":
                        cells.append(f"indisponível (`{outcome.get('gap') or outcome['status']}`)")
                        continue
                    proportion = outcome["proportion"]
                    cells.append(
                        f"{number(outcome['completed_methods'])} / "
                        f"{number(outcome['detected_failures'])} / "
                        f"{fraction(proportion) if outcome['detected_failures'] is not None else '—'} / "
                        f"{outcome['first_failure_state']}"
                    )
                cells = " | ".join(cells)
                lines.append(
                    f"| {row['position']} ({number(row['reference_t0_position'])}) | "
                    f"{budget}% · {number(cut['budget_ms'])} ms | {cells} |"
                )
            lines.append(f"| **Cobertura comum** | **{budget}%** | **{common}/{len(rows)} SHAs** | — | — | — |")
        lines += [
            "",
            "| Posição | APFDc T1–T3 ou motivo | Falhas selecionadas | Falhas excluídas |",
            "| --- | --- | --- | --- |",
        ]
        for row in rows:
            apfdc = row["apfdc"]
            score = apfdc["apfdc"]
            result = f"`{apfdc['motivo']}`" if score is None else ", ".join(
                f"{scenario} {score[scenario]:.6f}" for scenario in SCENARIOS[1:]
            )
            lines.append(
                f"| {row['position']} | {result} | {number(apfdc['falhas_selecionadas'])} | "
                f"{number(apfdc['falhas_excluidas'])} |"
            )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Renderiza tabelas a partir de um consolidado KAN-29.")
    parser.add_argument("consolidado", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    raw = args.consolidado.read_bytes()
    data = json.loads(raw)
    if data["ticket"] != "KAN-29" or data["contract_version"] != "0.1.0":
        parser.error("Esperado pacote KAN-29 no contrato 0.1.0")
    args.saida.write_bytes(render(data, hashlib.sha256(raw).hexdigest()).encode("utf-8"))


if __name__ == "__main__":
    main()
