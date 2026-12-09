"""Pengujian TS Alfan pada evaluator bersama, tanpa mengubah komponen ACO."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import algoritma_alfan_tabu_search as ts
import uas_core as uc
import vrptw_core as vc


class TestTS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = vc.baca_excel(ROOT / "Data_Paper_Sun2022.xlsx")

    def test_neighbors(self):
        p = (1, 2, 3, 4, 5)
        neighbors = list(ts.tetangga(p))
        self.assertEqual(len(neighbors), len(set(neighbors)))
        self.assertNotIn(p, neighbors)
        for n in neighbors:
            self.assertEqual(sorted(n), list(p))
        self.assertIn((2, 3, 4, 5, 1), neighbors)  # relocate
        self.assertIn((5, 2, 3, 4, 1), neighbors)  # swap
        self.assertIn((1, 4, 3, 2, 5), neighbors)  # 2-opt

    def test_aspiration_and_reverse_arcs(self):
        self.assertFalse(ts.admissible(True, 10, 9))
        self.assertTrue(ts.admissible(True, 8, 9))
        self.assertTrue(ts.admissible(False, 10, 9))
        old, new = ts.arcs((1, 2, 3)), ts.arcs((2, 1, 3))
        removed = old - new
        self.assertTrue(removed & (old - new))
        expiry = {a: 8 for a in removed}
        self.assertTrue(any(expiry.get(a, 0) >= 8 for a in old - new))
        self.assertFalse(any(expiry.get(a, 0) >= 9 for a in old - new))

    def test_budgets_and_shared_evaluator(self):
        for budget in (1, 2, 100, 2000, 5000, 40200):
            sk = uc.Skenario("TEST", "Test", budget, 0)
            instances = []
            original = uc.Evaluator
            def create(d, s):
                ev = original(d, s)
                instances.append(ev)
                return ev
            with patch.object(uc, "Evaluator", side_effect=create):
                result = ts.run_ts(self.d, sk, 2026)
            ev = instances[0]
            self.assertEqual(ev.n, budget)
            self.assertEqual(result["n_evals"], ev.n)
            self.assertAlmostEqual(result["Z"], ev.best_z)
            self.assertEqual(result["eval_terbaik"], ev.eval_terbaik)
            self.assertEqual(result["_riwayat"], ev.riwayat)
            self.assertTrue(all(b[1] < a[1] for a, b in zip(ev.riwayat, ev.riwayat[1:])))
            self.assertEqual(sorted(x for r in result["rute"].split(" | ")
                                    for x in map(int, r.split("-")[1:-1])), list(range(1, 14)))

    def test_reproducible_and_s3(self):
        sk = uc.SKENARIO["S2a"]
        a = ts.run_ts(self.d, sk, 42)
        b = ts.run_ts(self.d, sk, 42)
        for key in a:
            if key != "waktu":
                self.assertEqual(a[key], b[key])
        c = ts.run_ts(self.d, uc.SKENARIO["S3"], 42)
        self.assertAlmostEqual(c["Z"], c["Z_model"] + 1000 * c["pelanggaran_toleransi"])
        for arrival in (1, 3):
            self.assertTrue(uc.di_luar_toleransi(arrival, 1, 3))
        self.assertFalse(uc.di_luar_toleransi(2, 1, 3))

    def test_invalid_params(self):
        for params in ({"tenure": 0}, {"tenure": True}, {"variasi": -1}, {"unknown": 1}):
            with self.assertRaises(ValueError):
                ts.run_ts(self.d, uc.SKENARIO["S1"], 1, params)

    def test_no_admissible_and_partial_scan(self):
        sk = uc.Skenario("TEST", "Semua kandidat ditolak", 400, 0)
        with patch.object(ts, "admissible", return_value=False):
            r = ts.run_ts(self.d, sk, 1)
        self.assertEqual(r["n_evals"], 400)
        self.assertGreaterEqual(r["eval_terbaik"], 1)
        self.assertLessEqual(r["eval_terbaik"], 400)

    def test_cache_counts_and_tuning_selection(self):
        ev = uc.Evaluator(self.d, uc.Skenario("TEST", "Cache", 2, 0))
        perm = list(range(1, 14))
        self.assertEqual(ev.nilai(perm), ev.nilai(perm))
        self.assertEqual(ev.n, 2)
        self.assertEqual(len(ev.cache), 1)
        with self.assertRaises(uc.AnggaranHabis):
            ev.nilai(perm)
        import pandas as pd
        from tuning_alfan_tabu_search import ringkas
        df = pd.DataFrame([
            dict(tenure=t, variasi=2, Z=10.0, eval_terbaik=e, waktu=1)
            for t, e in ((3, 5), (7, 2), (10, 2))])
        self.assertEqual(int(ringkas(df).iloc[0].tenure), 7)

    def test_named_outputs_and_compatibility(self):
        import tempfile
        import jalankan_alfan_tabu_search as runner
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "hasil").mkdir()
            for name in ("hasil_TS.xlsx", "riwayat_TS.pkl"):
                (root / "hasil" / name).write_bytes(name.encode())
            with patch.object(runner, "ROOT", root):
                runner.sinkronkan_hasil()
            self.assertEqual((root / "hasil/hasil_TS.xlsx").read_bytes(),
                             (root / "hasil/arsip/hasil_alfan_tabu_search.xlsx").read_bytes())
            self.assertEqual((root / "hasil/riwayat_TS.pkl").read_bytes(),
                             (root / "hasil/arsip/riwayat_alfan_tabu_search.pkl").read_bytes())
        import ts as bridge
        self.assertIs(bridge.run_ts, ts.run_ts)
        self.assertIs(bridge.PARAM_TERPILIH, ts.PARAM_TERPILIH)

    def test_registry(self):
        import daftar_algoritma as da
        self.assertIs(da.ALGORITMA["TS"][0], ts.run_ts)
        self.assertNotIn("TS", da.BELUM_ADA)


if __name__ == "__main__":
    unittest.main()
