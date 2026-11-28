"""Exporta a campanha KAN-29 por SHA, cenário e corte, com o insumo verificado."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path


def export_campaign(data, evidence, digest):
    for mode in ("technical", "historical"):
        for group in ("primary", "validation_reference"):
            block = data[mode][group]
            revisions = block["revisions"]
            if [r["position"] for r in revisions] != block["universe"]:
                raise ValueError(f"Revisões e universo divergentes: {mode}/{group}")
            if data["holdout"]["position"] in block["universe"]:
                raise ValueError("Holdout presente no universo")
            published = evidence[mode][group]["common_positions_by_percent"]
            if published != block["common_positions_by_percent"]:
                raise ValueError(f"Cobertura divergente do manifesto: {mode}/{group}")
            for revision in revisions:
                position = revision["position"]
                metrics = revision["metrics"] or {}
                rq1 = {m["cenario"]: m for m in metrics.get("rq1", [])}
                rq2 = {(m["scenario"], m["percent"]): m for m in metrics.get("rq2", [])}
                cuts = {(c["scenario"], c["percent"]): c for c in revision["cuts"] or []}
                apfdc = metrics.get("apfdc", {})
                scores = apfdc.get("apfdc") or {}
                for scenario in ("T0", "T1", "T2", "T3"):
                    m = rq1.get(scenario, {})
                    overhead = m.get("overhead", {})
                    for percent in (25, 50, 75):
                        cut = cuts.get((scenario, percent), {})
                        detection = rq2.get((scenario, percent), {})
                        ref = cut.get("reference") or {}
                        gap = cut.get("gap") or {}
                        yield {
                            "bloco": mode, "recorte": group, "posicao": position,
                            "sha": revision["commit_sha"], "cenario": scenario, "percentual": percent,
                            "janela_modelo": revision["model_window"],
                            "lacuna_ranking": json.dumps(revision["ranking_gaps"], sort_keys=True),
                            "estado": cut.get("status", "unavailable"),
                            "motivo_corte": gap.get("reason") or revision["reason"],
                            "motivo_deteccao": detection.get("motivo"),
                            "orcamento_ms": cut.get("budget_ms"),
                            "referencia_posicao": ref.get("commit_order"),
                            "referencia_sha": ref.get("commit_sha"),
                            "referencia_tentativa": ref.get("attempt"),
                            "referencia_disponivel_em": ref.get("available_at"),
                            "referencia_fonte": ref.get("source_ref"),
                            "concluidos": cut.get("completed_methods") if cut.get("status") == "available" else None,
                            "t0_elegiveis": m.get("testes_t0"),
                            "selecionados": m.get("testes_selecionados"), "reducao": m.get("reducao"),
                            "tempo_total_ms": m.get("tempo_total_ms"), "tipo_tempo": m.get("tipo_tempo_total"),
                            "motivo_tempo": m.get("motivo_tempo"), "preparo_ms": m.get("preparo_ms"),
                            **{f"{phase}_ms": overhead.get(phase, {}).get("duration_ms")
                               for phase in ("selection", "features", "inference")},
                            "treino_ms": m.get("treinamento_ms"), "estado_treino": m.get("estado_treinamento"),
                            "falhas_t0": m.get("falhas_t0"),
                            "falhas_detectadas_integral": m.get("detectadas"),
                            "proporcao_integral": m.get("proporcao"),
                            "falhas_detectadas_no_corte": detection.get("detectadas"),
                            "proporcao_no_corte": detection.get("proporcao"),
                            "primeira_falha_ms": detection.get("primeira_falha_ms"),
                            "estado_primeira_falha": detection.get("estado_primeira_falha", "indisponivel"),
                            "curva_json": json.dumps(detection.get("curva"), separators=(",", ":")),
                            "apfdc": scores.get(scenario),
                            "motivo_apfdc": apfdc.get("motivo") if scenario != "T0" else "inaplicavel",
                            "falhas_retidas": apfdc.get("falhas_selecionadas"),
                            "falhas_excluidas": apfdc.get("falhas_excluidas"),
                            "sha256_consolidado": digest,
                        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("consolidado", type=Path, help="JSON original ou snapshot .json.gz")
    parser.add_argument("manifesto", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    raw = (gzip.decompress(args.consolidado.read_bytes())
           if args.consolidado.suffix == ".gz" else args.consolidado.read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    evidence = json.loads(args.manifesto.read_bytes())
    if digest != evidence["run_artifact_sha256"]["consolidado.json"]:
        parser.error("SHA-256 do consolidado diverge do manifesto")
    data = json.loads(raw)
    if data["data_kind"] != "kan29_campaign" or data["technical_cutoff"] != evidence["technical_cutoff"]:
        parser.error("Formato ou corte técnico incompatível com o manifesto")
    rows = list(export_campaign(data, evidence, digest))
    with args.saida.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
