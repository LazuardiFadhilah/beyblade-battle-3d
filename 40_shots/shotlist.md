# Shot List — Beyblade Battle 3D (Anime Style, 9:16)

- **Format:** `1080x1920` (9:16 vertikal), `30 fps`, Eevee (`16 samples`).
- **Total Durasi:** **36.0 detik (`1,080 frame`)** across 6 shots.
- **Asset Linking:** Semua `.blend` di `40_shots/` hanya me-**link** (`link=True`) `10_blades/*` dan `20_arena/*` (tidak pernah copy/append).
- **Aturan Kamera & Framing:** Sudut rendah agresif, push-in cepat, **2 beat slow-motion** (`shot03` & `shot05`), dan **kedua blade wajib masuk frame 9:16 di 100% frame** (`0.05 <= NDC_x <= 0.95`, `0.05 <= NDC_y <= 0.95`).

| Shot | File | Beat | Frame Range | Durasi | Aksi Blade (Dragoon CCW vs Dranzer CW) | Kamera & Ritme |
|---|---|---|---|---|---|---|
| `shot01` | `shot01_intro.blend` | **Intro (Launch)** | `1–165` | `5.5 s` | Kedua blade turun ke zona launch (`r=13.5 cm`) dan mulai spiral masuk ke bowl dengan wobble awal yang mereda. | Low 3/4 rim angle (`35mm`), push-in lambat `36 -> 27 cm` menampakkan gerbang arena + truss atas. |
| `shot02` | `shot02_circling.blend` | **Circling** | `1–180` | `6.0 s` | Orbit berlawanan fase (`180°`) menyusuri Tornado Ridge (`r=10..13 cm`), miring mengikuti dinding bowl + noise wobble. | Low-angle orbital tracking (`38mm`) menjaga jarak pandang dinamis untuk kedua blade. |
| `shot03` | `shot03_first_clash.blend` | **First Clash (Slow-Mo #1)** | `1–165` | `5.5 s` | Dragoon menukik memotong Dranzer di tengah (`f65–95` **slow-mo 0.25x** saat benturan), lalu rebound ke `r=9.5 cm`. | Fast push-in (`36 -> 48mm`) turun ke ketinggian bowl (`z=6 cm`), hold saat spark/slow-mo, tarik sedikit saat rebound. |
| `shot04` | `shot04_escalation.blend` | **Escalation** | `1–195` | `6.5 s` | Skirmish cepat 3x lintasan saling sambar (`f55, f115, f165`) naik-turun dinding luar (`r=13.5 cm`) ke tengah. | Low dutch-tilt (`8°`, `36mm`) mengikuti titik tengah kedua blade. |
| `shot05` | `shot05_climax_impact.blend` | **Climax Impact (Slow-Mo #2)** | `1–210` | `7.0 s` | Charge penuh dari dinding berseberangan menuju benturan keras tepat di pusat (`f85–145` **slow-mo 0.18x** + impact recoil), Dragoon mementalkan Dranzer keluar. | Extreme low-angle push-in (`35 -> 52mm`), impact shake di `f85`, arc kamera mengelilingi clash saat slow-mo. |
| `shot06` | `shot06_finish.blend` | **Finish (Spin-Out)** | `1–165` | `5.5 s` | Dranzer kehilangan putaran di luar (`r=13.5 cm`), wobble hebat lalu roboh berhenti (`f110–165`), sementara Dragoon berputar stabil di pusat (`r=1.5 cm`). | Hero pull-up & slow orbit (`42mm`) menampilkan Dranzer tumbang + Dragoon menang di tengah ring. |

## Catatan Audit Siti (Gate 4 Pre-Animation Check)
- **Status Shotlist:** **OK / APPROVED FOR BLOCKING**
- Semua beat PRD tercakup (`intro`, `circling`, `first clash`, `escalation`, `climax impact`, `finish`).
- Total `1.080` frame (`36.0 s` @ `30 fps`) berada di tengah target PRD (`30–60 s`) dan aman untuk waktu render Eevee di Mac mini M1.
