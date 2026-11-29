import os
import shutil
import subprocess
import tarfile
import unittest
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

replica = import_module("custo-replica")
POSIX_SH = os.environ.get("POSIX_SH") or (shutil.which("sh") if os.name != "nt" else None)


class ReplicaTest(unittest.TestCase):
    def test_selection_and_holdout(self):
        for position, count in ((64, 26), (75, 7), (100, 4663)):
            with self.subTest(position=position):
                _, ids = replica.frozen(position)
                self.assertEqual(len(ids), count)
                replica.exact_selection(list(ids), ids, ids)
                changed = (ids - {next(iter(ids))}) | {"fixture.Test#substituto()"}
                with self.assertRaisesRegex(ValueError, "IDs selecionados"):
                    replica.exact_selection(list(changed), changed, ids)
        with self.assertRaisesRegex(ValueError, "fora do escopo"):
            replica.frozen(96)

    def test_monotonic_full_phase_contract(self):
        names = ("startup", "arvore_fallback", "inventario_jdeps", "fallback", "materializacao")
        rows = [{"phase": name, "start_ns": str(i * 10000000),
                 "end_ns": str((i + 1) * 10000000), "rc": "0"}
                for i, name in enumerate(names, 1)]
        elapsed, phases, between = replica.timing(rows, 100)
        self.assertEqual((elapsed, phases["startup"]["duration_ns"], between),
                         (50000000, 10000000, 0))
        with self.assertRaisesRegex(ValueError, "Fases ausentes"):
            replica.timing(rows[:2] + rows[3:], 100)
        rows[-1]["start_ns"] = "10000000"
        with self.assertRaisesRegex(ValueError, "não monotônico"):
            replica.timing(rows, 100)

    @unittest.skipUnless(POSIX_SH, "Defina POSIX_SH para testar o coletor com shell POSIX")
    def test_clean_target_preserves_only_validated_state(self):
        with TemporaryDirectory(dir=replica.HERE) as directory:
            work = Path(directory)
            runner = work / "rodar.sh"
            runner.write_text(replica.runner_source(), encoding="utf-8", newline="\n")
            subprocess.run([POSIX_SH, "-n", runner.name], cwd=work, check=True)
            parent = work / "source"
            (parent / ".dirts").mkdir(parents=True)
            (parent / ".dirts" / "seal").write_text("parent", encoding="utf-8")
            (parent / "removed.java").touch()
            (work / "target.java").touch()
            with tarfile.open(work / "target.tar", "w") as archive:
                archive.add(work / "target.java", arcname="target.java")
            function = runner.read_text(encoding="utf-8").split("\nprepare_stable() (", 1)[1]
            function = function.split("\nmaterialize() {", 1)[0]
            script = work / "regressao.sh"
            script.write_text(
                'set -eu\nPATH=/usr/bin:$PATH\nexport PATH\n'
                'valid_state() { [ "$(cat .dirts/seal)" = "$1" ]; }\n'
                'unpack() { tar -xf "$1.tar" -C "$2"; }\n'
                + "prepare_stable() (" + function +
                '\nprepare_stable "$PWD" target parent\n'
                '[ ! -e source/removed.java ]\n'
                '[ -f source/target.java ]\n'
                '[ -f source-parent/removed.java ]\n'
                '[ ! -e source-parent/.dirts ]\n'
                '[ "$(cat source/.dirts/seal)" = parent ]\n',
                encoding="utf-8", newline="\n")
            subprocess.run([POSIX_SH, script.name], cwd=work, check=True)
