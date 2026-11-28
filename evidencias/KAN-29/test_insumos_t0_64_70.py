import csv
import gzip
import json
import unittest
from pathlib import Path

import consolidar as c


class InsumosT06470Test(unittest.TestCase):
    IMAGE_ID = "sha256:7a7650e375c4c3534f0302953449f953e075f656f46d7a2dd2156892384fcc4a"
    EXPECTED_POSITIONS = [64, 65, 66, 67, 68, 69, 70]

    def test_durable_manifest_and_reconciliation_64_70(self):
        folder = c.BASE / "insumos-t0-64-70"
        self.assertTrue((folder / "manifesto-insumos.json").is_file())
        verified = c.verify_durable_manifest(folder)
        self.assertIsNotNone(verified)
        self.assertGreaterEqual(verified["durable_files_verified"], 22)

        win_manifest = json.loads((folder / "coleta_t0_manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(win_manifest["image_id"], self.IMAGE_ID)
        positions = [att["position"] for att in win_manifest["attempts"]]
        self.assertEqual(positions, self.EXPECTED_POSITIONS)
        self.assertNotIn(96, positions)

        for att in win_manifest["attempts"]:
            deriv = folder / att["label"] / "derivados"
            resumo = json.loads((deriv / "resumo.json").read_text(encoding="utf-8"))
            self.assertEqual(resumo["gaps"], {})
            self.assertGreater(resumo["matched_cases"], 59000)
            self.assertEqual(resumo["matched_cases"], resumo["xml_cases"])

            with (deriv / "t0_runs.csv").open(encoding="utf-8", newline="") as fh:
                runs = list(csv.DictReader(fh))
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["commit_sha"], att["sha"])
            self.assertGreater(int(runs[0]["suite_duration_ms"]), 0)

            with gzip.open(deriv / "t0_results.csv.gz", mode="rt", encoding="utf-8", newline="") as fh:
                results = list(csv.DictReader(fh))
            self.assertGreater(len(results), 4000)
            self.assertTrue(all(r["commit_sha"] == att["sha"] for r in results))


if __name__ == "__main__":
    unittest.main()
