"""Tabu Search langsung pada kumpulan rute: relocate, swap, dan 2-opt."""
import random
import time

from model_arsip_alfan_tabu_search import EPS, evaluasi, evaluasi_rute, validasi_rute


def canonical(rute):
    return tuple(sorted(tuple(r) for r in rute if r))


def arcs(rute):
    return {(a, b) for r in rute for a, b in zip((0,) + tuple(r), tuple(r) + (0,))}


def tetangga(rute, d):
    """Bangkitkan solusi unik; filter kapasitas dan armada sebagai kendala keras."""
    asal = canonical(rute)
    seen = {asal}
    q = d.pelanggan.Permintaan.to_numpy()

    def terima(rs):
        key = canonical(rs)
        if key in seen:
            return None
        seen.add(key)
        if len(key) > d.par["n_maks"]:
            return None
        if any(sum(q[x] for x in r) > d.par["Q"] + EPS for r in key):
            return None
        return key

    for i, r in enumerate(asal):
        for j, x in enumerate(r):
            # Relocate dalam/antar-rute, termasuk membuka satu rute baru.
            base = [list(a) for a in asal]
            base[i].pop(j)
            for k in range(len(base) + 1):
                for pos in range((len(base[k]) if k < len(base) else 0) + 1):
                    rs = [a[:] for a in base]
                    if k == len(rs):
                        rs.append([x])
                    else:
                        rs[k].insert(pos, x)
                    key = terima(rs)
                    if key is not None:
                        yield key, "relocate"
            for k in range(i, len(asal)):
                for pos in range(len(asal[k])):
                    if k == i and pos <= j:
                        continue
                    rs = [list(a) for a in asal]
                    rs[i][j], rs[k][pos] = rs[k][pos], rs[i][j]
                    key = terima(rs)
                    if key is not None:
                        yield key, "swap"
        for a in range(len(r)):
            for b in range(a + 1, len(r)):
                rs = [list(v) for v in asal]
                rs[i][a:b + 1] = reversed(rs[i][a:b + 1])
                key = terima(rs)
                if key is not None:
                    yield key, "2-opt"


def boleh(tabu, aspiration):
    return not tabu or aspiration


def jalankan(d, anggaran=40200, tenure=7, seed=2026, penalti_toleransi=0.0):
    """Batas evaluasi termasuk solusi awal; audit akhir tidak dihitung sebagai pencarian."""
    if any(not isinstance(x, int) or isinstance(x, bool) or x < 1 for x in (anggaran, tenure)):
        raise ValueError("Anggaran dan tenure harus bilangan bulat positif")
    import math
    if not math.isfinite(penalti_toleransi) or penalti_toleransi < 0:
        raise ValueError("Penalti toleransi harus hingga dan nonnegatif")
    validasi_rute(d.rute_awal, d)
    start = time.perf_counter()
    rng = random.Random(seed)
    current = best = canonical(d.rute_awal)
    cache = {}
    evaluations = 0

    def score(rs):
        nonlocal evaluations
        evaluations += 1
        total = 1.0
        for r in rs:
            if r not in cache:
                v = evaluasi_rute(r, d)
                luar = sum(not k["dalam_toleransi"] for k in v["jadwal"])
                cache[r] = (d.par["f1"] + d.par["f2"] * v["jarak"] + v["penalti"]
                            - v["puas"] / d.n + penalti_toleransi * luar)
            total += cache[r]
        return total

    z = best_z = score(current)
    tabu_until = {}
    history = [dict(iterasi=0, Z_saat_ini=z, Z_terbaik=z, evaluasi=evaluations,
                    gerakan="awal", tabu_aktif=0, aspiration=False)]
    reason = "batas evaluasi"
    step = 0
    while evaluations < anggaran:
        step += 1
        old_arcs = arcs(current)
        chosen = None
        chosen_z = float("inf")
        ties = 0
        candidates = list(tetangga(current, d))
        rng.shuffle(candidates)
        for candidate, move in candidates:
            if evaluations >= anggaran:
                break
            candidate_arcs = arcs(candidate)
            added = candidate_arcs - old_arcs
            blocked = any(tabu_until.get(a, 0) >= step for a in added)
            value = score(candidate)
            aspiration = value < best_z - EPS
            if not boleh(blocked, aspiration):
                continue
            if value < chosen_z - EPS:
                chosen_z, ties = value, 1
                chosen = candidate, candidate_arcs, move, blocked and aspiration
            elif abs(value - chosen_z) <= EPS:
                ties += 1
                if rng.randrange(ties) == 0:
                    chosen = candidate, candidate_arcs, move, blocked and aspiration
        if chosen is None:
            reason = "batas evaluasi" if evaluations >= anggaran else "tidak ada tetangga admissible"
            history.append(dict(iterasi=step, Z_saat_ini=z, Z_terbaik=best_z, evaluasi=evaluations,
                                gerakan="berhenti", tabu_aktif=len(tabu_until), aspiration=False))
            break
        current, new_arcs, move, used_aspiration = chosen
        z = chosen_z
        # Larang penambahan kembali arc yang dihapus selama tenure iterasi berikutnya.
        tabu_until = {a: until for a, until in tabu_until.items() if until > step}
        durasi = rng.randint(max(1, tenure - 2), tenure + 2)
        for a in old_arcs - new_arcs:
            tabu_until[a] = step + durasi
        if z < best_z - EPS:
            best, best_z = current, z
        history.append(dict(iterasi=step, Z_saat_ini=z, Z_terbaik=best_z, evaluasi=evaluations,
                            gerakan=move, tabu_aktif=len(tabu_until), aspiration=used_aspiration))
    result = evaluasi(best, d, penalti_toleransi)
    if abs(result["Z"] - best_z) > 1e-7:
        raise RuntimeError("Skor pencarian tidak sesuai evaluasi akhir")
    result.update(seed=seed, riwayat=history, evaluasi=evaluations, alasan_berhenti=reason,
                  waktu_detik=time.perf_counter() - start, iterasi=len(history) - 1)
    return result
