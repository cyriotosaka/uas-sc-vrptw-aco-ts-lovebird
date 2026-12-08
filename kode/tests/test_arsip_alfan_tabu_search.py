import copy
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model_arsip_alfan_tabu_search import baca_excel, evaluasi, kepuasan, validasi_rute
from algoritma_arsip_alfan_tabu_search import arcs, boleh, jalankan, tetangga


class TestTabuSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = baca_excel(ROOT / "Data_Paper_Sun2022_arsip_alfan_tabu_search.xlsx")

    def test_default_thirty_runs(self):
        import inspect
        from jalankan_arsip_alfan_tabu_search import eksperimen, semua_skenario
        self.assertEqual(inspect.signature(eksperimen).parameters["ulangan"].default, 30)
        self.assertEqual(inspect.signature(semua_skenario).parameters["ulangan"].default, 30)

    def test_data(self):
        self.assertEqual(self.d.n, 13)
        self.assertEqual(self.d.D.shape, (14, 14))
        self.assertNotIn("pop", self.d.par)
        validasi_rute(self.d.rute_awal, self.d)

    def test_manual_single_customer(self):
        d = copy.deepcopy(self.d)
        d.pelanggan = pd.DataFrame([
            dict(Permintaan=0, e=0, l=10, E=0, L=11, Layanan=0),
            dict(Permintaan=0.5, e=2, l=4, E=0, L=6, Layanan=0.5)])
        d.D = __import__("numpy").array([[0., 10.], [10., 0.]])
        d.par.update(t0=0., v=10., Q=1., f1=100., f2=2., f3=10., f4=20., menunggu=0)
        s = evaluasi([[1]], d)
        # Tiba jam 1: penalti 10, kepuasan 0.5; jarak pulang-pergi 20.
        self.assertEqual(s["C1"], 100)
        self.assertEqual(s["C2"], 40)
        self.assertEqual(s["C3"], 10)
        self.assertEqual(s["F"], 0.5)
        self.assertEqual(s["Z"], 150.5)
        self.assertEqual(s["detail"][0]["kembali"], 2.5)
        d.par["menunggu"] = 1
        self.assertEqual(evaluasi([[1]], d)["detail"][0]["kembali"], 3.5)

    def test_membership(self):
        for a, expected in [(0, 0), (1, 0.5), (2, 1), (3, 1), (4, 1), (5, 0.5), (6, 0)]:
            self.assertEqual(kepuasan(a, 0, 2, 4, 6), expected)

    def test_invalid_routes(self):
        with self.assertRaises(ValueError):
            validasi_rute([[1, 1]], self.d)
        with self.assertRaises(ValueError):
            validasi_rute([list(range(1, 14))], self.d)
        d = copy.deepcopy(self.d)
        d.par["n_maks"] = 1
        with self.assertRaises(ValueError):
            validasi_rute(d.rute_awal, d)

    def test_neighbors_valid_unique_and_reversible_arcs(self):
        neighbors = list(tetangga(self.d.rute_awal, self.d))
        self.assertGreater(len(neighbors), 0)
        self.assertEqual(len(neighbors), len({r for r, _ in neighbors}))
        for r, _ in neighbors:
            validasi_rute(r, self.d)
        old = arcs(self.d.rute_awal)
        new = arcs(neighbors[0][0])
        self.assertTrue(old - new)
        # Arc yang dihapus akan ditambahkan kembali pada gerakan balik.
        removed = old - new
        forbidden = {arc: 8 for arc in removed}
        reverse_added = arcs(self.d.rute_awal) - new
        self.assertTrue(any(forbidden.get(arc, 0) >= 2 for arc in reverse_added))
        self.assertFalse(any(forbidden.get(arc, 0) >= 9 for arc in reverse_added))

    def test_tabu_and_aspiration(self):
        self.assertFalse(boleh(True, False))
        self.assertTrue(boleh(True, True))
        self.assertTrue(boleh(False, False))

    def test_search_reproducible_and_monotone(self):
        a = jalankan(self.d, anggaran=2000, seed=42)
        b = jalankan(self.d, anggaran=2000, seed=42)
        self.assertEqual(a["rute"], b["rute"])
        self.assertEqual(a["riwayat"], b["riwayat"])
        self.assertLessEqual(a["Z"], evaluasi(self.d.rute_awal, self.d)["Z"])
        hist = a["riwayat"]
        self.assertTrue(all(y["Z_terbaik"] <= x["Z_terbaik"] + 1e-9 for x, y in zip(hist, hist[1:])))
        validasi_rute(a["rute"], self.d)

    def test_exact_budgets(self):
        for budget in (1, 2, 100, 2000, 5000, 40200):
            s = jalankan(self.d, anggaran=budget)
            self.assertEqual(s["evaluasi"], budget)
            self.assertEqual(s["riwayat"][-1]["evaluasi"], budget)
            self.assertEqual(s["alasan_berhenti"], "batas evaluasi")

    def test_penalty_and_boundaries(self):
        d = copy.deepcopy(self.d)
        for row in range(1, d.n + 1):
            d.pelanggan.loc[row, ["E", "L"]] = [20, 21]
        s = evaluasi(d.rute_awal, d, 1000)
        self.assertEqual(s["pelanggaran_toleransi"], 13)
        self.assertEqual(s["penalti_toleransi"], 13000)
        self.assertAlmostEqual(s["Z"] - s["Z_dasar"], 13000)
        # Per kunjungan, bukan per jam. Batas E dan L inklusif.
        base = evaluasi(d.rute_awal, d)
        visits = [k for v in base["detail"] for k in v["jadwal"]]
        for i, k in enumerate(visits):
            a = k["tiba"]
            d.pelanggan.loc[k["pelanggan"], ["E", "L"]] = [a, a + 1] if i % 2 else [a - 1, a]
        self.assertEqual(evaluasi(d.rute_awal, d, 1000)["penalti_toleransi"], 0)
        s = jalankan(self.d, anggaran=2000, penalti_toleransi=1000)
        self.assertAlmostEqual(s["Z"], s["Z_dasar"] + 1000 * s["pelanggaran_toleransi"])

    def test_paired_budget_quality(self):
        short = jalankan(self.d, anggaran=2000, seed=2026)
        long = jalankan(self.d, anggaran=5000, seed=2026)
        self.assertLessEqual(long["Z"], short["Z"] + 1e-9)

    def test_bad_settings(self):
        for k in ("anggaran", "tenure"):
            with self.assertRaises(ValueError):
                jalankan(self.d, **{k: 0})


if __name__ == "__main__":
    unittest.main()
