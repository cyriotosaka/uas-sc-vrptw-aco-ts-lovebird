// Menyiapkan folder public/ untuk Vercel: index.html + semua file yang dibutuhkan dashboard.
// Dijalankan otomatis oleh Vercel (vercel.json -> buildCommand). Lokal: node deploy_vercel/build.mjs
import { cpSync, mkdirSync, readdirSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const KODE = join(ROOT, "kode");
const OUT = join(ROOT, "public");
rmSync(OUT, { recursive: true, force: true });
mkdirSync(join(OUT, "app", "hasil"), { recursive: true });
mkdirSync(join(OUT, "app", "hasil_tbs"), { recursive: true });

const files = [];
const salin = (rel) => { cpSync(join(KODE, rel), join(OUT, "app", rel)); files.push(rel); };

// semua modul Python di kode/ (ts.py, lovebird.py, dan dashboard_cvrp.py otomatis ikut)
for (const f of readdirSync(KODE)) if (f.endsWith(".py")) salin(f);
salin("Data_Paper_Sun2022.xlsx");
if (existsSync(join(KODE, "jalan_osm.json"))) salin("jalan_osm.json");   // geometri jalan untuk peta
// hasil eksperimen Kasus 1 untuk mode "Hasil eksperimen"
const H = join(KODE, "hasil");
if (existsSync(H)) for (const f of readdirSync(H)) if (/^(hasil|riwayat)_.+\.(xlsx|pkl)$/.test(f)) salin(`hasil/${f}`);
// hasil eksperimen Kasus 2 (TBS) untuk toggle Kasus 2
const HT = join(KODE, "hasil_tbs");
if (existsSync(HT)) {
  if (existsSync(join(HT, "optimum.xlsx"))) salin("hasil_tbs/optimum.xlsx");
  for (const f of readdirSync(HT)) if (/^(hasil|riwayat)_.+\.(xlsx|pkl)$/.test(f)) salin(`hasil_tbs/${f}`);
}

cpSync(join(ROOT, "deploy_vercel", "index.html"), join(OUT, "index.html"));
writeFileSync(join(OUT, "manifest.json"), JSON.stringify({ dibuat: new Date().toISOString(), files }, null, 1));
console.log(`public/ siap: ${files.length} file`);
