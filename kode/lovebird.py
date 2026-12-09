"""Lovebird VRPTW: adaptasi proposal UAS, kompatibel dengan uas_core kelompok.
Semua penilaian kandidat lewat Evaluator.nilai; dekode tambahan hanya untuk
membaca rute parent (guided swap) dan pelaporan akhir, bukan menilai kandidat baru.
"""
import random
import time
import vrptw_core as core
import uas_core as uc

OPERATORS = ("swap_two", "flip", "interchange", "slide", "guided_swap")
PARAM_BAWAAN = dict(population=30, max_loop=20, elite=2,
                    p_neighborhood=0.9, operators=OPERATORS)
# Sementara: ganti dengan konfigurasi peringkat 1 dari tuning_umum.py LB.
PARAM_TERPILIH = {
    "population": 50,
    "max_loop": 10,
    "elite": 2,
    "p_neighborhood": 0.9,
    "operators": (
        "swap_two",
        "flip",
        "interchange",
        "slide",
        "guided_swap"
    )
}
GRID_TUNING = [
    dict(PARAM_BAWAAN, population=n, max_loop=m)
    for n in (30, 40, 50) for m in (10, 20)
] + [
    dict(PARAM_BAWAAN, population=40, elite=1),
    dict(PARAM_BAWAAN, population=40, operators=OPERATORS[:-1]),
    dict(PARAM_BAWAAN, elite=1),
]

def mutate(perm, op, rng, routes=None, data=None):
    """Semua operator menjaga permutasi; definisi operasional sementara."""
    p=list(perm); n=len(p)
    if n<2: return tuple(p)
    i,j=sorted(rng.sample(range(n),2))
    if op=='swap_two': p[i],p[j]=p[j],p[i]
    elif op=='flip': p[i:j+1]=p[i:j+1][::-1]
    elif op=='interchange':
        # Pertukaran dua blok tidak tumpang tindih, panjang boleh berbeda.
        if n<4: p[i],p[j]=p[j],p[i]
        else:
            a,b,c,d=sorted(rng.sample(range(n+1),4))
            p=p[:a]+p[c:d]+p[b:c]+p[a:b]+p[d:]
    elif op=='slide':
        a,b=rng.sample(range(n),2); p.insert(b,p.pop(a))
    elif op=='guided_swap':
        # Pilih pelanggan dengan denda Eq.3 terbesar dari rute parent.
        visits=[v for r in (routes or []) for v in core.jalankan_rute(r,data)['kunjungan']] if data is not None else []
        if visits:
            penalties={v['pelanggan']:v['denda'] for v in visits}
            high=max(penalties.values())
            target=rng.choice([c for c in p if abs(penalties[c]-high)<1e-9])
            i=p.index(target); j=rng.choice([k for k in range(n) if k!=i])
        p[i],p[j]=p[j],p[i]
    elif op=='scramble':
        segment=p[i:j+1]; rng.shuffle(segment); p[i:j+1]=segment
    else: raise ValueError(f'Operator tidak dikenal: {op}')
    return tuple(p)



def run_lb(d, sk, seed, params=None):
    p = {**PARAM_BAWAAN, **(params or {})}
    N, elite, max_loop = p["population"], p["elite"], p["max_loop"]
    if not (2 <= N <= sk.anggaran and 1 <= elite < N and max_loop >= 0
            and 0 <= p["p_neighborhood"] <= 1 and p["operators"]
            and set(p["operators"]) <= set(OPERATORS)):
        raise ValueError("Parameter Lovebird tidak valid")
    rng = random.Random(seed)
    ev = uc.Evaluator(d, sk)
    t0 = time.perf_counter()
    gen = iter_terbaik = 0
    best = None
    route_cache = {}

    def nilai(perm):
        nonlocal best, iter_terbaik
        perm = tuple(perm)
        sebelum = ev.eval_terbaik
        z = ev.nilai(perm)
        item = (z, perm)
        if ev.eval_terbaik != sebelum:
            best, iter_terbaik = item, gen
        return item

    def rute_parent(perm):
        # Diagnostik solusi yang sudah dinilai: tidak menguji kandidat baru.
        if perm not in route_cache:
            _, route_cache[perm] = ev.dek.dekode(perm)
        return route_cache[perm]

    pelanggan = list(range(1, d.n_pel + 1))
    try:
        pop = [nilai(rng.sample(pelanggan, len(pelanggan))) for _ in range(N)]
        while ev.sisa:
            gen += 1
            before = ev.best_z
            elites = sorted(pop, key=lambda x: x[0])[:elite]
            n_children = N - elite
            n_neigh = round(p["p_neighborhood"] * n_children)
            kinds = [rng.choice(p["operators"]) for _ in range(n_neigh)]
            kinds += ["scramble"] * (n_children - n_neigh)
            rng.shuffle(kinds)
            weights = [1.0 / x[0] for x in pop]
            children = []
            for op in kinds:
                if not ev.sisa:
                    break
                parent = rng.choices(pop, weights=weights, k=1)[0]
                routes = rute_parent(parent[1]) if op == "guided_swap" else None
                children.append(nilai(mutate(parent[1], op, rng, routes, d)))
            pop = elites + children
            if ev.best_z >= before - 1e-9:
                for _ in range(max_loop):
                    if not ev.sisa:
                        break
                    nilai(mutate(best[1], "swap_two", rng))
            if not any(x[1] == best[1] for x in pop):
                pop[max(range(len(pop)), key=lambda i: pop[i][0])] = best
    except uc.AnggaranHabis:
        pass
    _, rute = ev.dek.dekode(ev.best_perm)
    return uc.hasil_standar("LB", d, sk, seed, rute, ev.n,
                            time.perf_counter() - t0, iter_terbaik,
                            ev.eval_terbaik, ev.riwayat, konfigurasi=repr(p))
