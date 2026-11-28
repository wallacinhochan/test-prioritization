import json
import unittest
from pathlib import Path

import consolidar as c


class ConsolidarKan29Test(unittest.TestCase):
    def test_signature_and_rounding(self):
        self.assertEqual(c.signature("org.a.B#foo()"), (3, 0, 0))
        self.assertEqual(c.signature("org.a.B$Inner#bar(int,java.lang.String)"), (3, 2, 1))
        self.assertEqual(c.round_ms("1.8575"), "2")
        self.assertEqual(c.round_ms(""), "")

    def test_versioned_consolidated_report_invariants(self):
        report_path = c.BASE / "consolidado-58-60.json"
        data = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(data["ticket"], "KAN-29")
        self.assertEqual(data["contract_version"], "0.1.0")
        self.assertFalse(data["official_full_100_campaign"])
        self.assertEqual(data["holdout"], {"position": 96, "labels_read": False, "excluded_from_pack": True})
        self.assertEqual(data["sources"]["kan22_historical_ranking_rows"], 0)

        cov = data["coverage_100_commits"]
        self.assertEqual(sum(cov["counts"].values()), 100)
        self.assertEqual(cov["evaluated_main_consecutive_positions"], [58, 59, 60])
        self.assertEqual(len(data["main_consecutive_results"]), 3)

        # Strict chronological reference: 57->58, 58->59, 59->60
        expected_refs = {58: 57, 59: 58, 60: 59}
        for item in data["main_consecutive_results"]:
            pos = item["position"]
            self.assertEqual(item["reference_t0_position"], expected_refs[pos])
            self.assertEqual(len(item["rq1"]), 4)
            self.assertEqual({r["cenario"] for r in item["rq1"]}, {"T0", "T1", "T2", "T3"})
            # Zero natural failures -> APFDc explicitly unavailable with reason
            self.assertEqual(item["apfdc"]["motivo"], "sem_falhas_na_populacao")
            # Every budget 25/50/75 available across all 4 scenarios
            for p in ("25", "50", "75"):
                for sc in ("T0", "T1", "T2", "T3"):
                    self.assertEqual(item["rq2_by_budget"][p]["scenarios"][sc]["status"], "available")

        # Training attributed once per scenario at position 58 (first served by janela-50)
        pos58_rq1 = {r["cenario"]: r for r in data["main_consecutive_results"][0]["rq1"]}
        self.assertEqual(pos58_rq1["T2"]["estado_treinamento"], "measured")
        self.assertEqual(pos58_rq1["T3"]["estado_treinamento"], "measured")
        for item in data["main_consecutive_results"][1:]:
            rq1 = {r["cenario"]: r for r in item["rq1"]}
            self.assertEqual(rq1["T2"]["estado_treinamento"], "sem_evento_registrado")
            self.assertEqual(rq1["T3"]["estado_treinamento"], "sem_evento_registrado")

        # Auxiliary synthetic evidence kept strictly separate
        aux = data["auxiliary_synthetic_evidence_separate"]
        self.assertEqual(aux["position"], 50)
        self.assertEqual(aux["mutants_total"], 4)
        self.assertIn("durable_inputs", data)
        self.assertIn("t0_window_57_60", data["durable_inputs"])
        self.assertIn("t0_49_50", data["durable_inputs"])

    def test_regenerates_consolidated_from_durable_inputs(self):
        import tempfile
        durable_57_60 = c.BASE / "insumos-t0-57-60"
        self.assertTrue((durable_57_60 / "manifesto-insumos.json").is_file())
        durable_49_50 = c.ROOT / "evidencias" / "KAN-28" / "insumos-rodada-v1"
        has_49_50 = (durable_49_50 / "manifesto-insumos.json").is_file()
        published = json.loads((c.BASE / "consolidado-58-60.json").read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory(prefix="kan29-regen-") as tmp:
            regen = c.consolidate(
                durable_57_60,
                Path(tmp),
                t0_49_50_dir=durable_49_50 if has_49_50 else None,
            )

        self.assertEqual(regen["holdout"], published["holdout"])
        self.assertEqual(regen["auxiliary_synthetic_evidence_separate"], published["auxiliary_synthetic_evidence_separate"])
        self.assertEqual(regen["durable_inputs"]["t0_window_57_60"], published["durable_inputs"]["t0_window_57_60"])

        def deterministic_projection(items):
            proj = []
            for item in items:
                rq1_det = [
                    {
                        "cenario": r["cenario"],
                        "testes_t0": r["testes_t0"],
                        "testes_selecionados": r["testes_selecionados"],
                        "reducao": r["reducao"],
                        "execucao_metodos_ms": r["execucao_metodos_ms"],
                        "preparo_ms": r["preparo_ms"],
                        "selection_overhead": r["overhead"]["selection"],
                        "estado_treinamento": r["estado_treinamento"],
                        "falhas_t0": r["falhas_t0"],
                        "detectadas": r["detectadas"],
                    }
                    for r in item["rq1"]
                ]
                proj.append({
                    "position": item["position"],
                    "commit_sha": item["commit_sha"],
                    "reference_t0_position": item["reference_t0_position"],
                    "rq1": rq1_det,
                    "rq2_by_budget": item["rq2_by_budget"],
                    "apfdc": item["apfdc"],
                })
            return proj

        self.assertEqual(
            deterministic_projection(regen["main_consecutive_results"]),
            deterministic_projection(published["main_consecutive_results"]),
        )
        if has_49_50:
            self.assertEqual(regen["durable_inputs"]["t0_49_50"], published["durable_inputs"]["t0_49_50"])
            self.assertEqual(regen["coverage_100_commits"], published["coverage_100_commits"])
            # Compare the exact JSON representation: JSON object keys are strings,
            # while the in-memory metric result uses integer budget keys.
            regenerated_rq2 = json.loads(json.dumps(regen["cobertura_rq2"], sort_keys=True))
            self.assertEqual(regenerated_rq2, published["cobertura_rq2"])
            self.assertEqual(
                deterministic_projection(regen["technical_validation_results"]),
                deterministic_projection(published["technical_validation_results"]),
            )


if __name__ == "__main__":
    unittest.main()
