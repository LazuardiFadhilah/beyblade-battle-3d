# Gate Audit Log — Beyblade Battle 3D

Auditor: **Siti** (Script + Metrics + Visual Contact Sheet Review)

| Gate | Tahap | Owner | Status | Catatan |
|---|---|---|---|---|
| G1 | Style lock | Ardi, Siti | PASS | Ardi pilih **Opsi B**: bentuk & warna 1:1 anime asli (Dragoon S putih/merah/hijau + emblem Seiryuu; Dranzer S royal blue/merah-kuning + emblem Suzaku). Referensi resmi Wiki disimpan di `00_styleguide/ref/`. |
| G2 | Modeling blade (Dragoon & Dranzer) | Jojo | PASS | Upgrade shader `NG_ToonMetal` (5-stop brushed anime steel + radial wave + AO + bounce-lifted shadow), `NG_ToonBase` (airbrush Z-gradient + AO + crisp specular gloss), plus detailing top (metal Bit-Chip bezel, hub rivets, vent louvers, armor ridges, machined WD pockets). `qa_check.py`: Dragoon `5.680 tris` (`0` errors), Dranzer `4.480 tris` (`0` errors). Ardi PASS G2. |
| G3 | Arena & Backdrop | Kenji | PASS | `stadium.blend` & `backdrop.blend` (Opsi A — 1:1 Anime Bakuten Shoot) lulus `qa_check.py`: dish/deck textures, rim clamps/vents/rivets, launch gates, clear guard shield, tiered grandstands + crowd, floodlight towers, double truss, 4 scoreboards. Ardi PASS G3. |
| G4 | Shotlist & Blocking animasi | Kenji | PASS | `40_shots/shot01..shot06.blend` (`1.080` frames = `36.0 s` @ `30fps`, `12` linked libraries, `0` local mesh copy). `qa_g4_blocking.py`: `0` NDC violations (`0.095..0.905`), `0` raycast occlusion, `min_sep = 4.72 cm`, `dish_clearance >= 0.0 cm`. Ardi PASS G4. |
| G5 | VFX & Polish | Kenji | PASS (Siti) | `30_vfx/vfx_pack.blend` (`6` linked VFX collections: Spin Trails, Spark Burst, Shockwave, Speed Lines, radial Impact Flash) + Blender 5.3 Compositor `Fog Glow`. `30_vfx/g5_vfx_contact_sheet.png` & `50_render/g6_test10_sheet.png` verified. |
| G6 | Test 10 Frame & Render penuh | Kenji | TEST 10 PASS | `test10` @ `1080x1920` `16` spp EEVEE: `2.741 s/frame`, estimasi full `1.080` frame = `~49.3 menit`. Menunggu konfirmasi Ardi untuk render penuh. |
