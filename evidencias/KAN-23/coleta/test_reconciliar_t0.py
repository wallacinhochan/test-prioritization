from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from reconciliar_t0 import alinhar, descritor, exportar_kan15, reconciliar


class ColetaTest(unittest.TestCase):
    def test_intersecta_ancoras_e_rejeita_deriva(self):
        with TemporaryDirectory() as temp:
            ancoras = Path(temp) / "ancoras.tsv"
            marcos = Path(temp) / "marcos.tsv"
            marcos.write_text(
                "prepare_start\t9.00\nrunner_start\t10.00\n"
                "reports_start\t11.10\nreports_finish\t11.11\n", encoding="utf-8")
            ancoras.write_text("start\t0\t10.01\t1000000\n"
                               "finish\t1000000000\t11.01\t1001000000\n", encoding="utf-8")
            resultado = alinhar(ancoras, marcos, 999000000)
            self.assertEqual(resultado["wall_ms"], 2110)
            self.assertEqual(resultado["plan_origin_lower_ns"], 999000000)
            self.assertEqual(resultado["plan_origin_upper_ns"], 1020000000)
            ancoras.write_text(ancoras.read_text().replace("11.01", "11.08"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "relógios incompatíveis"):
                alinhar(ancoras, marcos, 999000000)

    def test_preserva_classe_executora_e_assinatura(self):
        uid = "[engine:junit-jupiter]/[class:p.T]/[nested-class:N]"
        self.assertEqual(descritor(uid + "/[method:x()]", "p.Base#x()"),
                         (("p.T$N", "x"), "p.T$N#x()"))
        template = uid + "/[test-template:x(java.lang.String)]"
        self.assertIsNone(descritor(template, "p.Base#x(java.lang.String)"))
        self.assertEqual(descritor(template + "/[test-template-invocation:#2]",
                                   "p.Base#x(java.lang.String)"),
                         (("p.T$N", "x(String)[2]"), "p.T$N#x(java.lang.String)"))
        self.assertEqual(descritor(uid + "/[test-factory:x()]/[dynamic-test:#2]", "p.Base#x()"),
                         (("p.T$N", "x()[2]"), "p.T$N#x()"))
        self.assertEqual(descritor(template, "p.Base#x(java.lang.String)", ignorado=True),
                         (("p.T$N", "x(String)"), "p.T$N#x(java.lang.String)"))
        multi = uid + "/[test-template:x(java.lang.String, int)]/[test-template-invocation:#2]"
        self.assertEqual(descritor(multi, "p.Base#x(java.lang.String, int)"),
                         (("p.T$N", "x(String, int)[2]"), "p.T$N#x(java.lang.String,int)"))
        aninhado = uid + "/[test-template:x(java.util.Map$Entry)]"
        self.assertEqual(descritor(aninhado, "p.Base#x(java.util.Map$Entry)", ignorado=True),
                         (("p.T$N", "x(Entry)"), "p.T$N#x(java.util.Map$Entry)"))
        self.assertEqual(descritor(aninhado + "/[test-template-invocation:#1]",
                                   "p.Base#x(java.util.Map$Entry)"),
                         (("p.T$N", "x(Entry)[1]"), "p.T$N#x(java.util.Map$Entry)"))

    def test_exportacao_exige_cobertura_completa(self):
        with TemporaryDirectory() as temp:
            pasta = Path(temp)
            resumo = {"gaps": {"unmatched_xml_cases": 1}, "matched_cases": 0, "xml_cases": 1,
                      "xml_outcomes": {"pass": 1}}
            with self.assertRaisesRegex(ValueError, "T0 incompleto"):
                exportar_kan15(pasta, resumo, [], "a" * 40, "evidencia")
            self.assertEqual(list(pasta.iterdir()), [])
    def test_surefire_falha_natural_completa_e_rejeita_relatorio_truncado(self):
        with TemporaryDirectory() as temp:
            pasta = Path(temp)
            evidencia = pasta / "evidencia"
            reports = evidencia / "surefire-reports"
            reports.mkdir(parents=True)
            uid = "[engine:junit-jupiter]/[class:p.T]/[method:testFail()]"
            eventos = [(0, "plan_start", "", "", ""),
                       (1, "start", uid, "p.T#testFail()", ""),
                       (16_000_000, "finish", uid, "p.T#testFail()", "FAILED"),
                       (27_000_000, "plan_finish", "", "", "")]
            linhas = ["seq\tns\tevent\tunique_id_b64\tsource_b64\tdetail_b64"]
            for seq, (ns, evento, *valores) in enumerate(eventos, 1):
                codificados = [b64encode(v.encode()).decode() for v in valores]
                linhas.append("\t".join([str(seq), str(ns), evento, *codificados]))
            (evidencia / "eventos.tsv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
            (evidencia / "eventos.tsv.clock.tsv").write_text(
                "start\t0\t10.02\t0\nfinish\t30000000\t10.05\t30000000\n", encoding="utf-8")
            (evidencia / "marcos.tsv").write_text(
                "prepare_start\t9.00\nrunner_start\t10.00\nreports_start\t10.08\nreports_finish\t10.10\n",
                encoding="utf-8")
            xml = reports / "TEST-p.T.xml"
            xml.write_text('<testsuite><testcase classname="p.T" name="testFail"><failure/>'
                           '</testcase></testsuite>', encoding="utf-8")
            log = pasta / "maven.log"
            log.write_text(
                "[INFO] Results:\n[ERROR] Tests run: 1, Failures: 1, Errors: 0, Skipped: 0\n"
                "[ERROR] Failed to execute goal org.apache.maven.plugins:maven-surefire-plugin:"
                "3.5.4:test (default-cli) on project sample: There are test failures.\n",
                encoding="utf-8")
            resumo, _, metodos = reconciliar(evidencia)
            saida = pasta / "out"
            saida.mkdir()
            estado = exportar_kan15(saida, resumo, metodos, "a" * 40, "fixture", 1, ["full-suite", "1", "0"])
            self.assertEqual(estado, "complete_natural_failure")
            self.assertIn(",fail,16,1,", (saida / "t0_results.csv").read_text())
            self.assertIn(",complete,", (saida / "t0_runs.csv").read_text())
            with self.assertRaisesRegex(ValueError, "Código de saída"):
                exportar_kan15(saida, resumo, metodos, "a" * 40, "fixture", 1, ["filtered", "1", "0"])
            with self.assertRaisesRegex(ValueError, "Código de saída"):
                exportar_kan15(saida, {**resumo, "surefire_fork_dumps": ["fork.dump"]},
                               metodos, "a" * 40, "fixture", 1, ["full-suite", "1", "0"])
            xml.write_text("<testsuite/>", encoding="utf-8")
            truncado, _, metodos = reconciliar(evidencia)
            with self.assertRaisesRegex(ValueError, "T0 incompleto"):
                exportar_kan15(saida, truncado, metodos, "a" * 40, "fixture", 1, ["full-suite", "1", "0"])
