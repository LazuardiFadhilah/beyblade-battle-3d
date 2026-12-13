# Beyblade Battle 3D — Style Guide & Technical Lock (Gate 1)

## 1. Spesifikasi Proyek
- **Resolusi & FPS:** `1080x1920` (9:16 vertikal), `30 fps`, target durasi `30–45 detik` (`900–1350 frame`).
- **Engine:** Blender `5.3.0` headless (`bpy`), **`BLENDER_EEVEE`** (Apple Silicon Metal), `taa_render_samples = 16` (final) / `32` (look-dev turntable), `view_transform = "Standard"` (menjaga warna anime flat & saturasi tetap tajam, tidak pudar seperti AgX/Filmic).
- **Skala:** **1 Blender unit = 1 cm** (`scene.unit_settings.system = "METRIC"`, `scale_length = 0.01`, `length_unit = "CENTIMETERS"`).
  - Diameter total blade: **4.8 cm** (`R = 2.4 cm`).
  - Tinggi total blade: **2.5 cm** (Dragoon) / **2.7 cm** (Dranzer).
  - Diameter stadium bowl: **38.0 cm** (battle floor ~34 cm, kedalaman cekungan 5.0 cm, tinggi rim 4.0 cm).
- **Konvensi Penamaan:**
  - Objek: `<blade>_<part>` tanpa spasi dan tanpa suffix default `.001` (contoh: `dragoon_attack_ring`, `dranzer_weight_disk`, `stadium_bowl`).
  - Material: `mat_toon_<name>` (contoh: `mat_toon_blue`, `mat_toon_red`, `mat_outline_global`).

## 2. Arsitektur 5 Part Blade (1.0 unit = 1.0 cm)
Setiap blade di `10_blades/<blade>/` dipecah menjadi 5 file `.blend` terpisah (masing-masing koleksi `Asset_<Blade>_<Part>`), lalu dirakit/di-link di shot tanpa copy:
1. **`bit_chip.blend`** (`z = 2.15 .. 2.55 cm`): Plate emblem oktagonal datar (`R = 0.78 cm`), bezel miring + relief emblem naga/phoenix 3D tipis (Fase 1 flat emblem plate, tanpa full bit-beast 3D).
2. **`attack_ring.blend`** (`z = 1.50 .. 2.20 cm`): Bagian paling dominan di siluet 200 px. Bevel tajam, panel line, slot bit-chip di tengah.
   - **Dragoon (*Reverse Dragon* — Left Spin):** 4 bilah sayap naga menyapu berlawanan arah jarum jam (4-fold symmetry), taring/tanduk tajam di ujung luar, lubang ventilasi/panel line di sayap.
   - **Dranzer (*Double Wing* — Right Spin):** 2 sayap lebar simetris (2-fold symmetry) menyapu searah jarum jam dengan ujung bergerigi ganda (twin feather notches) + paruh/crest emas di pusat.
3. **`weight_disk.blend`** (`z = 1.15 .. 1.50 cm`): Cincin logam oktagonal di bawah Attack Ring, berdiameter **4.2–4.4 cm** agar sisi metal terlihat berkilau di antara Attack Ring dan Blade Base.
   - Dragoon: *Eight Wide* (profil lebar, tepi tegas).
   - Dranzer: *Eight Balance* (profil berundak/bevel miring).
4. **`spin_gear.blend`** (`z = 0.70 .. 1.25 cm`): Inti pengunci tengah (core cylinder + gigi/kait kiri/kanan + ring aksen) yang menghubungkan Weight Disk dan Blade Base.
5. **`blade_base.blend`** (`z = 0.00 .. 0.85 cm`): Bagian bawah yang menyentuh lantai arena di `z = 0.00 cm`.
   - Dragoon: *Storm Grip Base* (lebih rendah & agresif, flat rubber tip).
   - Dranzer: *Spiral Change Base* (lebih tinggi sedikit, collar bergerigi & sharp/semi-flat tip).

## 3. Palet Warna Anime (Hex & sRGB)
### Dragoon (Hero Biru — Left Spin)
- **Primary Blue (`mat_toon_blue`):** `#1E6BFF` `(0.118, 0.420, 1.000)`
- **Secondary Ice White (`mat_toon_ice`):** `#EBF2FF` `(0.922, 0.949, 1.000)`
- **Accent Energy Cyan (`mat_toon_cyan`):** `#2EE8FF` `(0.180, 0.910, 1.000)`
- **Dark Navy Trim (`mat_toon_navy`):** `#14224A` `(0.078, 0.133, 0.290)`
- **Metal Weight Disk (`mat_toon_silver_cool`):** `#B8CCE0` `(0.722, 0.800, 0.878)` — Specular band aktif (`0.45`)
- **Shadow Tint:** Cool Indigo `#4F5D9E` (dikalikan ke base color agar bayangan bersih, tidak abu-abu kotor)

### Dranzer (Hero Merah — Right Spin)
- **Primary Crimson (`mat_toon_red`):** `#E62028` `(0.902, 0.125, 0.157)`
- **Secondary Charcoal (`mat_toon_charcoal`):** `#221E2E` `(0.133, 0.118, 0.180)`
- **Accent Flame Gold (`mat_toon_gold`):** `#FFB524` `(1.000, 0.710, 0.141)`
- **Metal Weight Disk (`mat_toon_silver_warm`):** `#C8C2CC` `(0.784, 0.761, 0.800)` — Specular band aktif (`0.45`)
- **Shadow Tint:** Deep Plum `#6B2A4A`

### Arena & Backdrop
- **Stadium Dish (`mat_toon_arena_dish`):** `#242D45` (slate navy gelap agar Dragoon biru/putih & Dranzer merah/emas kontras tinggi)
- **Stadium Rim (`mat_toon_arena_rim`):** `#DCE4F5` dengan zona launch `#1E6BFF` (biru) & `#E62028` (merah)
- **Stadium Ring Markings (`mat_toon_arena_mark`):** `#4B6091` & `#5EE8FF`
- **Backdrop:** Gradient langit anime `#0B0D1F` → `#181E42` dengan pilar lampu arena stylized

### VFX (Stylized Anime)
- **Sparks (`mat_vfx_spark`):** Core `#FFF3B0` → Outer `#FF8C1A` (plus `#5EE8FF` cyan clash)
- **Shockwave (`mat_vfx_shockwave`):** `#FFE875` / `#70F3FF`
- **Spin Trails:** Dragoon `#2EE8FF`, Dranzer `#FF4824`

## 4. Toon Shader & Global Outline Rule
- **Shared Node Group (`NG_ToonBase`):** `Diffuse BSDF` → `Shader to RGB` → 3-tone `ColorRamp` (Shadow / Mid / Lit) → `Mix` dengan `Shadow Tint`, ditambah `LayerWeight` Rim Light di sisi terang dan opsi hard `Specular` untuk metal/plastik mengkilap.
- **Global Outline Setting:** Satu sumber kebenaran di `scripts/toon_style.py` (`GLOBAL_OUTLINE_CM = 0.035` cm = `0.35 mm` untuk blade; `0.07` cm untuk arena via multiplier di satu node/konstanta global).
- **Outline Material (`mat_outline_global`):** Inverted-hull (`Solidify`, `offset = 1.0`, `use_flip_normals = True`, `material_offset` ke slot `mat_outline_global`, `Backfacing → Transparent BSDF`). Warna ink: `#0C0A14`.
- **Standard Lighting Rig (`rig_lighting_standard()`):**
  - `Key_Sun`: arah `(-35°, 25°, 40°)` / rotasi konsisten, energi `3.2`, warna putih hangat `#FFF8EB`.
  - `Rim_Sun`: backlight arah berlawanan untuk memisahkan siluet blade dari arena gelap, energi `1.8`, warna `#D6ECFF`.
  - `World`: ambient rendah `#121629` agar shadow tetap dalam dan bersih.
