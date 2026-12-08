"""Tabu Search Alfan: permutasi dan evaluator bersama UAS, tanpa dependensi UI."""
import random
import time

import uas_core as uc

PARAM_BAWAAN = dict(tenure=7, variasi=2)
# S1, seed 1–10; hasil/tuning_alfan_tabu_search.xlsx. Tie-break tenure terkecil jika setara.
PARAM_TERPILIH = dict(tenure=10, variasi=2)


def arcs(perm):
    jalur = (0,) + tuple(perm) + (0,)
    return set(zip(jalur, jalur[1:]))


def tetangga(perm):
    """Relocate, swap, 2-opt pada permutasi; tanpa kandidat identik/duplikat."""
    asal = tuple(perm)
    seen = {asal}
    for i in range(len(asal)):
        for j in range(len(asal)):
            if i == j:
                continue
            calon = list(asal)
            calon.insert(j, calon.pop(i))
            key = tuple(calon)
            if key not in seen:
                seen.add(key)
                yield key
        for j in range(i + 1, len(asal)):
            calon = list(asal)
            calon[i], calon[j] = calon[j], calon[i]
            key = tuple(calon)
            if key not in seen:
                seen.add(key)
                yield key
            key = asal[:i] + asal[i:j + 1][::-1] + asal[j + 1:]
            if key not in seen:
                seen.add(key)
                yield key


def admissible(blocked, value, best_before):
    return not blocked or value < best_before - 1e-9


def run_ts(d, sk: uc.Skenario, seed: int, params: dict | None = None) -> dict:
    p = {**PARAM_BAWAAN, **PARAM_TERPILIH, **(params or {})}
    if set(p) != set(PARAM_BAWAAN):
        raise ValueError("Parameter TS tidak dikenal")
    for key, minimum in (("tenure", 1), ("variasi", 0)):
        if type(p[key]) is not int or p[key] < minimum:
            raise ValueError(f"{key} harus bilangan bulat >= {minimum}")
    if type(sk.anggaran) is not int or sk.anggaran < 1 or d.n_pel < 1:
        raise ValueError("Anggaran dan jumlah pelanggan harus positif")
    rng = random.Random(seed)
    ev = uc.Evaluator(d, sk)
    start = time.perf_counter()
    current = tuple(rng.sample(range(1, d.n_pel + 1), d.n_pel))
    ev.nilai(current)
    step = iter_terbaik = 0
    tabu_until = {}
    while ev.sisa:
        step += 1
        old_arcs = arcs(current)
        candidates = list(tetangga(current))
        if not candidates:  # Kasus satu pelanggan, tidak ada langkah yang mungkin.
            break
        rng.shuffle(candidates)
        chosen, chosen_arcs, chosen_z, ties = None, None, float("inf"), 0
        for candidate in candidates:
            if not ev.sisa:
                break
            new_arcs = arcs(candidate)
            blocked = any(tabu_until.get(a, 0) >= step for a in new_arcs - old_arcs)
            best_before = ev.best_z
            value = ev.nilai(candidate)
            if ev.best_z < best_before - 1e-9:
                iter_terbaik = step
            if not admissible(blocked, value, best_before):
                continue
            if value < chosen_z - 1e-9:
                chosen, chosen_arcs, chosen_z, ties = candidate, new_arcs, value, 1
            elif abs(value - chosen_z) <= 1e-9:
                ties += 1
                if rng.randrange(ties) == 0:
                    chosen, chosen_arcs = candidate, new_arcs
        if chosen is None:
            if not ev.sisa:
                break
            # Semua tetangga tabu: tunggu expiry, tanpa reset atau evaluasi fiktif.
            step = max(step, min(tabu_until.values(), default=step))
            tabu_until = {a: until for a, until in tabu_until.items() if until > step}
            continue
        duration = rng.randint(max(1, p["tenure"] - p["variasi"]), p["tenure"] + p["variasi"])
        tabu_until = {a: until for a, until in tabu_until.items() if until > step}
        for a in old_arcs - chosen_arcs:
            tabu_until[a] = step + duration
        current = chosen
    _, rute = ev.dek.dekode(ev.best_perm)
    result = uc.hasil_standar("TS", d, sk, seed, rute, ev.n, time.perf_counter() - start,
                             iter_terbaik, ev.eval_terbaik, ev.riwayat,
                             konfigurasi=f"TS permutasi, tenure {p['tenure']}, variasi {p['variasi']}, aspiration best-global")
    if abs(result["Z"] - ev.best_z) > 1e-6:
        raise RuntimeError("Z pelaporan TS berbeda dari evaluator bersama")
    return result
