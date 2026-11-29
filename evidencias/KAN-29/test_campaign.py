from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import consolidar
from simular import referencia


class CampaignTest(unittest.TestCase):
    def test_early_t0_is_inventory_only_and_reservation_stays_closed(self):
        commits = {p: f"{p:040x}" for p in range(1, 101)}
        t123 = {"commits": commits, "ranking_rows": [(commits[1], "T1")], "kan22_coverage": [],
                "lot_by_pos": {}, "lot_sources": {}, "rf_strategy": "baseline",
                "historical_ranking_rows": 0, "windows": []}
        entrada = {"attempt_id": "t0-1", "finish": "2026-11-28T10:00:00Z",
                   "available_at": "2026-11-28T10:05:00Z", "exit_code": 0,
                   "resumo": {"gaps": {}, "xml_cases": 1, "matched_cases": 1}}
        pacote = {"fila": {"incidents": [{"position": 2, "sha": commits[2], "status": "failed_revision"}]}}
        with TemporaryDirectory() as temp, patch.object(
                consolidar, "load_t1_inventory_delta", return_value=({"lote-11": {}}, {2: "lote-11"})):
            path = Path(temp)
            result = consolidar.consolidate_campaign(path, path, t123, {1: entrada},
                                                     {1: {"run_status": "complete"}}, pacote,
                                                     "2026-11-28T11:00:00Z", {}, "a" * 40)
            manifest = (path / "manifesto_technical.json").read_text()
        self.assertEqual(len(result["inventory_100"]), 100)
        self.assertEqual(result["inventory_100"][0]["scope"], "inventory_only")
        self.assertEqual(result["inventory_100"][0]["scenarios"]["T0"], "complete")
        self.assertEqual(result["inventory_100"][0]["scenarios"]["T1"], "ranking_present")
        self.assertEqual(result["inventory_100"][1]["scenarios"]["T0"], "incomplete")
        self.assertEqual(result["inventory_100"][1]["scenarios"]["T1"], "ranking_present")
        self.assertEqual(result["inventory_100"][1]["scenarios"]["T2"], "ranking_missing")
        self.assertEqual(result["inventory_100"][1]["scenario_details"]["T2"]["execution"],
                         "outside_primary_and_validation")
        self.assertEqual(result["inventory_100"][95]["scope"], "reserved")
        self.assertEqual(result["inventory_100"][95]["commit_sha"], commits[96])
        self.assertNotIn(commits[96], manifest)
        self.assertNotIn(commits[1], manifest)

    def test_delta_inventory_is_pinned_and_does_not_mutate_baseline(self):
        ref, sha = "a" * 40, "b" * 40
        bundle = "evidencias/KAN-18/congelado-expansao-lote-11"
        ranking = f"commit_sha,scenario,test_id,rank\n{sha},T1,p.T#test(),1\n".encode()
        overhead = ("commit_sha,scenario,phase,measurement_status,duration_ms,source_ref\n"
                    f"{sha},T1,selection,measured,7,fixture\n").encode()
        raw = json.dumps({"holdout": {"posicao": 96, "rotulos_lidos": False},
                          "revisoes": {"2": {"posicao": 2, "sha": sha, "selecionados": 1}},
                          "saidas_sha256": {"rankings.csv": consolidar.digest(ranking),
                                           "overhead.csv": consolidar.digest(overhead)}}).encode()
        baseline = {1: ("lote-10", "base")}
        with patch.object(consolidar.subprocess, "check_output", return_value=bundle + "\n"), \
                patch.object(consolidar, "git_show", side_effect=[raw, ranking, overhead]) as read:
            sources, positions = consolidar.load_t1_inventory_delta(ref, {2: sha}, baseline)
        self.assertEqual(positions, {2: "congelado-expansao-lote-11"})
        self.assertEqual(sources["congelado-expansao-lote-11"]["manifest_sha256"], consolidar.digest(raw))
        read.assert_any_call(ref, f"{bundle}/rankings.csv", consolidar.digest(ranking))
        read.assert_called_with(ref, f"{bundle}/overhead.csv", consolidar.digest(overhead))
        self.assertEqual(sources["congelado-expansao-lote-11"]["selection_costs"][sha]["duration_ms"], 7)
        self.assertEqual(baseline, {1: ("lote-10", "base")})

    def test_select_lots_and_exclude_current_holdout(self):
        self.assertEqual([len(consolidar.select_lots(n)) for n in ("04", "05", "10")],
                         [4, 5, 10])
        self.assertEqual(len(consolidar.PRIMARY), 49)
        self.assertNotIn(96, consolidar.PRIMARY)
        self.assertEqual(consolidar.VALIDATION, (46, 47, 48, 49, 50))

    def test_reference_skips_later_unavailable_and_incomparable_attempts(self):
        cutoff = "2026-11-28T20:00:00-03:00"
        commits = {(str(p),): {"commit_order": p} for p in range(1, 6)}
        run = {"run_status": "complete", "suite_duration_ms": "345", "source_ref": "raw"}
        runs = {(str(p),): run for p in range(1, 6)}
        older = {"attempt": "run", "configuration": {"image": "a"},
                 "available_at": "2026-11-28T22:00:00Z"}
        refs = {"1": older, "2": {**older, "configuration": {"image": "b"}},
                "3": {**older, "available_at": "2026-11-28T23:30:00Z"},
                "4": {**older, "available_at": cutoff}, "5": older}
        selected = referencia(commits, runs, refs, "5",
                             {"cutoff": cutoff, "configuration": {"image": "a"}})
        self.assertEqual(selected["commit_order"], 1)

    def test_finished_attempt_requires_availability_and_reconciliation(self):
        start = "2026-11-28T18:00:00Z"
        entry = {"position": 50, "image": "a", "image_base_label": "base",
                 "configuration": {"wall_interval": "executor"}, "finish": start,
                 "attempt_id": "t0-50", "exit_code": 0,
                 "resumo": {"gaps": {}, "xml_cases": 1, "matched_cases": 1}}
        run = {"run_status": "complete", "suite_duration_ms": "345"}
        self.assertIsNone(consolidar.campaign_reference(entry, run))
        entry["available_at"] = start
        self.assertEqual(consolidar.campaign_reference(entry, run)["available_at"], start)
        self.assertIsNone(consolidar.campaign_reference(entry, {**run, "run_status": "incomplete"}))
        with self.assertRaisesRegex(ValueError, "anterior"):
            consolidar.campaign_reference(
                {**entry, "available_at": "2026-11-28T17:59:00Z"}, run)

    def test_naive_cutoff_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "sem fuso"):
            consolidar.instant(datetime(2026, 11, 28, 18).isoformat())

    def test_natural_failure_remains_eligible_and_infra_does_not(self):
        run = {"run_status": "complete"}
        summary = {"gaps": {}, "xml_cases": 1, "matched_cases": 1,
                   "xml_outcomes": {"fail": 1}, "execution_classification": "complete_natural_failure",
                   "surefire_final_summary": True, "surefire_failure_reported": True,
                   "surefire_fork_dumps": []}
        self.assertTrue(consolidar.campaign_complete({"exit_code": 1, "resumo": summary}, run))
        self.assertFalse(consolidar.campaign_complete({"exit_code": 125, "resumo": summary}, run))
        self.assertFalse(consolidar.campaign_complete(
            {"exit_code": 1, "resumo": {**summary, "matched_cases": 0}}, run))

    def test_technical_availability_does_not_create_historical_reference(self):
        data = "2026-11-28T10:00:00Z"
        corte = "2026-11-28T11:00:00Z"
        commits = {1: "a" * 40, 2: "b" * 40}
        t123 = {"commits": commits, "ranking_rows": [], "kan22_coverage": [],
                "lot_by_pos": {}, "lot_sources": {}, "rf_strategy": "ponderacao",
                "historical_ranking_rows": 0, "windows": []}
        run = {"run_status": "complete", "suite_duration_ms": "100"}
        entries = {p: {"position": p, "attempt_id": str(p), "available_at": data, "finish": data, "exit_code": 0,
                       "image": "image", "image_base_label": "base", "configuration": {"scope": "T0"},
                       "resumo": {"gaps": {}, "xml_cases": 1, "matched_cases": 1, "clock": {
                           "plan_origin_lower_ns": 40_000_000, "plan_origin_upper_ns": 40_000_000}}}
                   for p in commits}
        historical = {"cutoffs": {"2": {"cutoff": corte, "source_ref": "registro"}}}
        with TemporaryDirectory() as temp, patch.multiple(consolidar, PRIMARY=(2,), VALIDATION=(1,)):
            pack = Path(temp)
            tables = {
                "commits": (("commit_sha", "commit_order", "eligibility_status"),
                            [(sha, p, "eligible") for p, sha in commits.items()]),
                "t0_runs": (("commit_sha", "scenario", "run_status", "suite_duration_ms", "source_ref"),
                            [(sha, "T0", "complete", "100", "raw") for sha in commits.values()]),
                "t0_results": (("commit_sha", "scenario", "test_id", "outcome",
                                "duration_ms", "execution_order", "source_ref"),
                               [(sha, "T0", "p.Test#x()", "pass", 1, 1, "raw") for sha in commits.values()]),
                "selection": (consolidar.kan22_replay.SELECTION_FIELDS, []),
                "rankings": (consolidar.kan22_replay.RANK_FIELDS, []),
                "overhead": (consolidar.kan22_replay.OVERHEAD_FIELDS, []),
            }
            for name, (fields, rows) in tables.items():
                consolidar.write_csv(pack / f"{name}.csv", fields, rows)
            result = consolidar.consolidate_campaign(pack, pack, t123, entries, {1: run, 2: run},
                                                     {}, corte, historical)
        technical = result["technical"]["primary"]["revisions"][0]
        historical = result["historical"]["primary"]["revisions"][0]
        self.assertEqual(technical["cuts"][0]["completed_methods"], 0)
        self.assertEqual(technical["cuts"][0]["reference"]["commit_order"], 1)
        self.assertTrue(all(c["completed_methods"] is None for c in historical["cuts"]))
        self.assertTrue(all(c["reference"] is None for c in historical["cuts"]))
        self.assertIsNone(technical["metrics"]["rq2"][0]["proporcao"])
