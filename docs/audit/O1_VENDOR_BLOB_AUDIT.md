# O1 Vendor Blob Audit — device_oppo_a33 (2026-12-02)

Declared dependency: `rvvishal/OPPO_A33f_VENDOR_LOS17.1` (lineage-17.1, 502 files) mapped to
`vendor/oppo` per `lineage.dependencies`; lists audited: `proprietary-files-qc.txt` (240
entries) + `proprietary-files.txt` (7) = **247, no duplicate source paths**.

## Method

For every list entry (after `|dest` extraction):
1. exact match against `A33f-vendor.mk` copy-rule sources → `VENDOR-COPY`;
2. exact path present in the vendor tree but without a copy rule → `VENDOR-FILE-NO-COPY`;
3. basename present anywhere in the vendor tree → `VENDOR-DIFF-PATH` (path differs from the
   list's implied destination — e.g. the vendor ships a 32-bit lib where the list expects
   `lib64`);
4. otherwise → `MISSING`.

`readelf -h` was used to confirm ELF class/machine of every present shared object.

Machine-readable outputs (committed):
- `docs/audit/vendor_blob_inventory.csv` — one row per entry (list, source, dest, status,
  vendor_path, elf_detail, class, no_hash flag)
- `docs/audit/vendor_blob_missing.txt` — the 34 missing sources

## Result

| Status | Count |
|---|---|
| VENDOR-COPY | 98 |
| VENDOR-DIFF-PATH | 113 (84 of them the expected `lib64`→32-bit `lib` relocation) |
| VENDOR-FILE-NO-COPY | 2 (`priv-app/qcrilmsgtunnel/qcrilmsgtunnel.apk`, `vendor/lib/libtime_genoff.so`) |
| **MISSING** | **34** |

ELF sanity: all 184 present shared objects are `ELF32 / ARM` — consistent with the 32-bit
msm8916 user space. Earlier session figures (109/131) came from an exact-path-only pass and
are superseded by this one.

## The 34 missing blobs by class

| Class | Count | Entries |
|---|---|---|
| camera | 26 | `libmmcamera2_q3a_core.so`; actuators `libactuator_dw9718s*` (6 variants); chromatix `gc2355_8916` (3), `imx219_2gong` (5), `imx219_q8n13a` (5); `libmmcamera_sony_imx219_eeprom.so`; `libmmcamera_gc2355_8916.so`; `libmmcamera_imx219_q8n13a.so`; cpp firmware `v1_1_1`, `v1_1_6`, `v1_2_0` (v1_4_0 present) |
| bluetooth-wlan | 3 | `bin/btnvtool`, `bin/hci_qcomm_init`, `lib64/libwpa_qmi_eap_proxy.so` |
| media-codec | 2 | `lib/libOmxVdecHevc.so` (blob), `vendor/lib/libHevcSwDecoder.so` — both moot: the HEVC OMX pair is now built from `hardware/qcom/media` `lineage-17.1-caf-msm8916` (see D-O1-01), and the vendor files do not exist so no copy rule/collision can occur |
| perf-thermal | 1 | `vendor/bin/perfd` |
| security-drm | 2 | `vendor/lib/libwvdrm_L3.so`, `vendor/lib/libWVStreamControlAPI_L3.so` (Widevine L3) |

## Consequences (cross-referenced)

- **Bluetooth (D-O1-08):** `libbt-vendor` has no buildable source on the lineage-17.1
  `hardware/qcom/bt` (no `msm8916` dir) and the two BT init blobs are missing → BT HAL has no
  provider. Not fixable from source.
- **Camera (D-O1-09):** the missing actuator/chromatix/eeprom/cpp blobs are loaded by
  `camera.msm8916` (in-tree) per sensor — camera support degrades to whatever sensor paths
  still resolve. Not fixable from source.
- **DRM (D-O1-10):** Widevine L3 absent; `android.hardware.drm@1.0-service` +
  `@1.2-service.clearkey` are packaged, so clearkey-only DRM works.
- **Perf (D-O1-10):** `perfd` absent → `ro.vendor.extension_library=libqti-perfd-client.so`
  has no daemon to talk to; device runs with stock scheduler behaviour.
- **wpa EAP proxy:** `libwpa_qmi_eap_proxy.so` (lib64) absent → EAP auth degraded; standard
  WPA2 unaffected (wpa_supplicant/hostapd built from `external/wpa_supplicant_8` at
  `VER_0_8_X` per BoardConfig; `lib_driver_cmd_qcwcn` from `hardware/qcom/wlan`, which the
  stock manifest provides via AOSP).

## Rules kept

- No blobs were fabricated, stubbed, or copied from another device's vendor trees; every
  present/absent verdict comes from the declared `rvvishal` dependency tree only.
- `proprietary-files*.txt` were not edited this pass: missing entries cannot create build
  rules (no file → no `PRODUCT_COPY_FILES` entry in the generated vendor makefile), so the
  lists remain faithful documentation of what a complete vendor tree must contain.
