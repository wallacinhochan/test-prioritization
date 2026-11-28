import unittest
from importlib import import_module

replica = import_module("custo-replica")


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
        self.assertEqual(replica.duration(rows, 100), 50000000)
        with self.assertRaisesRegex(ValueError, "Fases ausentes"):
            replica.duration(rows[:2] + rows[3:], 100)
        rows[-1]["start_ns"] = "10000000"
        with self.assertRaisesRegex(ValueError, "não monotônico"):
            replica.duration(rows, 100)
