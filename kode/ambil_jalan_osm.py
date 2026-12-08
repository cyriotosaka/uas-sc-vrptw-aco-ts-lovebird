"""Mengambil geometri jalan asli (OpenStreetMap, layanan OSRM) untuk setiap pasangan titik.

Hasil: jalan_osm.json, dipakai dashboard untuk menggambar rute mengikuti jalan.
Cukup dijalankan SEKALI (atau bila koordinat di Excel berubah):  python ambil_jalan_osm.py

Catatan: ini HANYA untuk visualisasi. Fungsi objektif tetap memakai matriks jarak Tabel 5 paper.
"""
import json
import time
import urllib.request

import vrptw_core as vc

URL = "https://router.project-osrm.org/route/v1/driving/{},{};{},{}?overview=full&geometries=geojson"


def ambil(a, b, d):
    url = URL.format(d.lon[a], d.lat[a], d.lon[b], d.lat[b])
    for coba in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "uas-sc-vrptw"}), timeout=30) as r:
                j = json.load(r)
            rt = j["routes"][0]
            return {"km": round(rt["distance"] / 1000, 3), "menit": round(rt["duration"] / 60, 1),
                    "garis": [[round(x, 5), round(y, 5)] for x, y in rt["geometry"]["coordinates"]],
                    "snap_m": [round(w["distance"], 1) for w in j["waypoints"]]}
        except Exception as e:
            print("  ulang", a, b, e)
            time.sleep(2 + 2 * coba)
    raise RuntimeError(f"gagal {a}->{b}")


if __name__ == "__main__":
    d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
    n = len(d.lat)
    hasil = {"sumber": "OpenStreetMap via OSRM (router.project-osrm.org), mode mengemudi",
             "koordinat": [[float(d.lon[i]), float(d.lat[i])] for i in range(n)], "jalan": {}}
    for a in range(n):
        for b in range(n):
            if a != b:
                hasil["jalan"][f"{a}-{b}"] = ambil(a, b, d)
                time.sleep(1.0)            # sopan pada server demo publik (maks 1 permintaan/detik)
        print("node", a, "selesai")
    with open("jalan_osm.json", "w", encoding="utf8") as f:
        json.dump(hasil, f, separators=(",", ":"))
    print("tersimpan jalan_osm.json")
