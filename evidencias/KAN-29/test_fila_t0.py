import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from coletar_t0_janela import RevisionFailure, collect_window, load_positions, sha256_file
from empacotar_insumos import package_t0_window
from fila_t0_1_45 import planejar


class FilaT0Test(unittest.TestCase):
    def montar_tentativa(self, pos, sha, image, fonte, collector, root):
        label = f"pos-{pos:03d}"
        attempt = root / label
        attempt.mkdir()
        if pos == 2 and root.name.endswith("001-003"):
            (attempt / "maven.log").write_text("fixture: suíte incompleta", encoding="utf-8")
            raise RevisionFailure("build_or_run_incomplete", "fixture", 1)
        derived = attempt / "derivados"
        derived.mkdir()
        for name in ("resumo.json", "t0_results.csv", "t0_runs.csv"):
            (derived / name).write_text("fixture", encoding="utf-8")
        return {"position": pos, "sha": sha, "label": label, "exit_code": 0,
                "reconciliation_summary": {"gaps": {}},
                "derived_sha256": {p.name: sha256_file(p) for p in derived.iterdir()}}

    def test_falha_intermediaria_registra_incidente_e_retomada_exige_retry(self):
        with TemporaryDirectory() as temp, patch("coletar_t0_janela.collect_one", self.montar_tentativa):
            local = Path(temp)
            hashes = load_positions()
            lote = local / "t0-fila-001-003"
            lote.mkdir()
            collect_window({"positions": [1, 2, 3], "attempts": []},
                           hashes, "imagem", None, None, lote)
            plano = planejar(local, 3)
            self.assertEqual(plano["completed"], [1, 3])
            self.assertEqual(plano["next_batch"], [4, 5, 6])
            self.assertEqual(plano["retry_required"], [2])
            self.assertEqual(plano["incidents"][0]["sha"], hashes[2])
            self.assertEqual(plano["incidents"][0]["kind"], "build_or_run_incomplete")
            self.assertEqual(planejar(local, 3, [2])["next_batch"], [2])
            with self.assertRaises(ValueError):
                planejar(local, 3, [3])
            pacote = local / "insumos-t0-fila-001-003"
            package_t0_window(lote, pacote)
            pacote_dados = json.loads((pacote / "coleta_t0_manifesto.json").read_text())
            self.assertEqual([a["position"] for a in pacote_dados["attempts"]], [1, 3])
            self.assertEqual(pacote_dados["incidents"][0]["position"], 2)
            with self.assertRaises(FileExistsError):
                package_t0_window(lote, pacote)
            retry = local / "t0-fila-002-002"
            retry.mkdir()
            collect_window({"positions": [2], "attempts": []},
                           hashes, "imagem", None, None, retry)
            plano = planejar(local, 3)
            self.assertEqual(plano["completed"], [1, 2, 3])
            self.assertEqual(plano["retry_required"], [])
            self.assertEqual(len(plano["incidents"]), 1)
            self.assertTrue((lote / "pos-002/maven.log").is_file())

    def test_falha_sistemica_interrompe_com_checkpoint(self):
        with TemporaryDirectory() as temp, patch("coletar_t0_janela.collect_one",
                                                 side_effect=OSError("docker indisponível em C:/privado/docker")):
            local = Path(temp)
            lote = local / "t0-fila-001-003"
            lote.mkdir()
            with self.assertRaises(OSError):
                collect_window({"positions": [1, 2, 3], "attempts": []},
                               load_positions(), "imagem", None, None, lote)
            plano = planejar(local, 3)
            self.assertEqual(plano["retry_required"], [1])
            self.assertEqual(plano["next_batch"], [2, 3, 4])
            self.assertEqual(plano["incidents"][0]["status"], "blocked_system")
            self.assertNotIn("C:/privado/docker", (lote / "coleta_t0_manifesto.json").read_text())
