# Beyblade Battle 3D — Style Guide & Technical Lock (Gate 1 — Opsi B 1:1 Anime)

## 1. Spesifikasi Proyek
- **Resolusi & FPS:** `1080x1920` (9:16 vertikal), `30 fps`, target durasi `30–45 detik` (`900–1350 frame`).
- **Engine:** Blender `5.3.0` headless (`bpy`), **`BLENDER_EEVEE`** (Apple Silicon Metal), `taa_render_samples = 16` (final) / `32` (look-dev turntable), `view_transform = "Standard"` (menjaga warna anime flat & saturasi tetap tajam, tidak pudar seperti AgX/Filmic).
- **Skala:** **1 Blender unit = 1 cm** (`scene.unit_settings.system = "METRIC"`, `scale_length = 0.01`, `length_unit = "CENTIMETERS"`).
  - Diameter total blade: **4.8 cm** (`R = 2.4 cm`).
  - Tinggi total blade: **2.45 cm** (Dragoon S) / **2.75 cm** (Dranzer S).
  - Diameter stadium bowl: **38.0 cm** (battle floor ~34 cm, kedalaman cekungan 5.0 cm, tinggi rim 4.0 cm).
- **Konvensi Penamaan:**
  - Objek: `<blade>_<part>` tanpa spasi dan tanpa suffix default `.001` (contoh: `dragoon_attack_ring`, `dranzer_weight_disk`, `stadium_bowl`).
  - Material: `mat_toon_<name>` (contoh: `mat_toon_dragoon_white`, `mat_toon_dranzer_blue`, `mat_outline_global`).

## 2. Arsitektur 5 Part Blade (1:1 Anime Bakuten Shoot)
Setiap blade di `10_blades/<blade>/` dipecah menjadi 5 file `.blend` terpisah (masing-masing koleksi `Asset_<Blade>_<Part>`):

### Dragoon S (Anime Version — Left Spin)
1. **`bit_chip.blend`**: Disk silindris putih (`d = 1.8 cm`, `h = 0.32 cm`) dengan 2 locking lug 180°, chamfer atas 45°, serta recessed circular sticker (ring luar cyan `#12C8E8`, bidang kuning `#FFE02E`, naga biru Seiryuu `#1E6BFF` + teks `YK-07` & `DRAGOON`).
2. **`attack_ring.blend` (*Reverse Dragon*)**: Putih mutiara `#F2F5FA`, 4 bilah sayap menyapu CCW ber-bevel tajam, bibir cetakan luar di tiap sayap + cekungan stiker (merah-hitam `#E62028`), 4 cutout segitiga di pangkal sayap dengan aksen hijau zamrud `#10B858`, dan 2 pelindung lengkung mengapit bit chip.
3. **`weight_disk.blend` (*Eight Wide*)**: Oktagon beraturan 8 sisi, metal silver-zinc `#BAC6D4` dengan bevel atas-bawah dan step profil lebar di keliling (`R = 2.15 cm`).
4. **`spin_gear.blend` (*Left SG*)**: Inti silinder abu-putih `#D8DEE8` dengan dua klip pengunci samping arah putar kiri dan cincin metal internal.
5. **`blade_base.blend` (*Storm Grip Base*)**: Bodi rendah putih `#F2F5FA` dengan flange penahan Weight Disk, 2 kait klip vertikal, collar bergaris, dan rubber flat tip gelap `#232838` menyentuh `z = 0.00 cm`.

### Dranzer S (Dranzer Spiral — Right Spin)
1. **`bit_chip.blend`**: Disk silindris royal blue `#1543B4` dengan 2 locking lug 180°, recessed circular sticker (ring luar hijau `#00C853`, bidang kuning `#FFEB3B`, phoenix merah-oranye Suzaku `#E53935` + teks `DRZ2` & `DRANZER`).
2. **`attack_ring.blend` (*Double Wing*)**: Royal cobalt blue `#1543B4`, simetri 2-fold: 2 sayap sabit utama dengan bibir luar & cekungan stiker gradasi merah-kuning (`#E53935 -> #FFEB3B`), 2 pahatan kepala phoenix di kuadran 90° lengkap dengan stiker mata segitiga kuning `#FFEB3B`, dan 2 void cutout lengkung besar yang memperlihatkan Weight Disk metal di bawahnya.
3. **`weight_disk.blend` (*Eight Balance*)**: Oktagon beraturan 8 sisi metal zinc `#A4AEB8` berundak dengan alur tengah di tepi (`R = 2.12 cm`).
4. **`spin_gear.blend` (*Right SG Free Shaft*)**: Royal blue `#1543B4` dengan poros bearing metal tengah `#A4AEB8`.
5. **`blade_base.blend` (*Spiral Change Base*)**: Bodi bertingkat lebih tinggi royal blue `#1543B4`, 2 pengait samping, collar bergerigi, dan tip logam tajam/semi-flat `#A4AEB8` menyentuh `z = 0.00 cm`.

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
