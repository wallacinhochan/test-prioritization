import csv
import gzip
import hashlib
import json
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class InsumosT091100Sem96Test(unittest.TestCase):
    IMAGE_ID = "sha256:7a7650e375c4c3534f0302953449f953e075f656f46d7a2dd2156892384fcc4a"
    EXPECTED_POSITIONS = [91, 92, 93, 94, 95, 97, 98, 99, 100]

    def test_durable_manifest_and_reconciliation_91_100_sem96(self):
        folder = BASE / "insumos-t0-91-100-sem96"
        manifest_path = folder / "manifesto-insumos.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        durable_hashes = manifest["arquivos_duraveis_sha256"]
        self.assertGreaterEqual(len(durable_hashes), 28)
        for rel, expected_sha in durable_hashes.items():
            target = folder / rel
            self.assertTrue(target.is_file(), rel)
            self.assertEqual(sha256_file(target), expected_sha, rel)

        gitattributes = (folder / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("whitespace=cr-at-eol", gitattributes)
        self.assertFalse((folder / "pos-096").exists())

        win_manifest = json.loads((folder / "coleta_t0_manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(win_manifest["image_id"], self.IMAGE_ID)
        positions = [att["position"] for att in win_manifest["attempts"]]
        self.assertEqual(positions, self.EXPECTED_POSITIONS)
        self.assertNotIn(96, positions)

        for att in win_manifest["attempts"]:
            self.assertNotEqual(att["position"], 96)
            self.assertEqual(att["exit_code"], 0, att["label"])
            self.assertEqual(att["image"], self.IMAGE_ID, att["label"])
            deriv = folder / att["label"] / "derivados"
            resumo = json.loads((deriv / "resumo.json").read_text(encoding="utf-8"))
            self.assertEqual(resumo["gaps"], {}, att["label"])
            self.assertGreater(resumo["matched_cases"], 59000, att["label"])
            self.assertEqual(resumo["matched_cases"], resumo["xml_cases"], att["label"])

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
