import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from coletar_t0_janela import load_positions, sha256_file
from verificar_lote_t0 import validar


class VerificarLoteTest(unittest.TestCase):
    def test_checkpoints_com_lacuna_tem_hash_e_posicoes_pendentes(self):
        with TemporaryDirectory() as temp:
            lote = Path(temp) / "t0-fila-001-003"
            pasta = lote / "pos-001"
            pasta.mkdir(parents=True)
            log = pasta / "maven.log"
            log.write_text("fixture", encoding="utf-8")
            sha = load_positions()[1]
            manifesto = {"positions": [1, 2, 3], "attempts": [],
                         "incidents": [{"position": 1, "sha": sha, "label": "pos-001",
                                        "source_ref": "evidencias/KAN-29/local/t0-fila-001-003/pos-001/",
                                        "status": "failed_revision",
                                        "artifact_sha256": {"maven.log": sha256_file(log)}}]}
            (lote / "coleta_t0_manifesto.json").write_text(json.dumps(manifesto), encoding="utf-8")
            self.assertEqual(validar(lote)["pending"], [2, 3])
            log.write_text("modificado", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash divergente"):
                validar(lote)
