# Gate Audit Log — Beyblade Battle 3D

Auditor: **Siti** (Script + Metrics + Visual Contact Sheet Review)

| Gate | Tahap | Owner | Status | Catatan |
|---|---|---|---|---|
| G1 | Style lock | Ardi, Siti | PASS | Ardi pilih **Opsi B**: bentuk & warna 1:1 anime asli (Dragoon S putih/merah/hijau + emblem Seiryuu; Dranzer S royal blue/merah-kuning + emblem Suzaku). Referensi resmi Wiki disimpan di `00_styleguide/ref/`. |
| G2 | Modeling blade (Dragoon & Dranzer) | Jojo | PASS | Upgrade shader `NG_ToonMetal` (5-stop brushed anime steel + radial wave + AO + bounce-lifted shadow), `NG_ToonBase` (airbrush Z-gradient + AO + crisp specular gloss), plus detailing top (metal Bit-Chip bezel, hub rivets, vent louvers, armor ridges, machined WD pockets). `qa_check.py`: Dragoon `5.680 tris` (`0` errors), Dranzer `4.480 tris` (`0` errors). Ardi PASS G2. |
| G3 | Arena & Backdrop | Kenji | PASS | `stadium.blend` (`4.968 tris`, `0` errors) & `backdrop.blend` (`0` errors) lulus `qa_check.py`. Neutral graphite dish `#424654`, cyan ring/crosshair markings, 12 arena spotlight towers + overhead truss ring (`r=78 cm`, aman di luar orbit kamera), skala 1u=1cm cocok dengan blade. |
| G4 | Shotlist & Blocking animasi | Kenji | PASS (Siti) | `40_shots/shot01..shot06.blend` (`1.080` frames = `36.0 s` @ `30fps`, `12` linked libraries, `0` local mesh copy). `qa_g4_blocking.py`: `0` NDC violations (`0.095..0.905`), `0` raycast occlusion, `min_sep = 4.72 cm`, `dish_clearance >= 0.0 cm`. Contact sheet `40_shots/g4_blocking_contact_sheet.png` siap dicek Ardi. |
| G5 | VFX & Polish | Kenji | PENDING | - |
| G6 | Test 10 Frame & Render penuh | Kenji | PENDING | - |
