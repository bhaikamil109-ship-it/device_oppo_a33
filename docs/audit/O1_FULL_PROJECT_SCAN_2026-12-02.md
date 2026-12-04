# O1 Full Project Scan — device_oppo_a33 (2026-12-02, post-merge)

Full-tree re-scan performed after PR #2 was merged (`oppo-a33f` @ `d526ee7`).
Scope: every `PRODUCT_PACKAGES` module, every rc service binary, every vendor copy rule,
SELinux macro/type layer, file_contexts regexes, config.fs, VINTF schema, and a public-tree
hunt for the missing blobs. Companion: `O1_VALIDATION_MATRIX.md` (rows V-37..V-44 below),
`O1_DEFECT_REGISTER.md` (new rows D-O1-12..13).

## 1. Errors found (and fixed)

### D-O1-12 — duplicate install paths (module + blob), build-breaking (P0)
The vendor makefile shipped by the declared dependency (`rvvishal/OPPO_A33f_VENDOR_LOS17.1`,
`A33f-vendor.mk`, 492 copy rules) copies prebuilts into install paths that source modules in
`device.mk` would also take. On Android 10 a duplicate install of the same path is a fatal
build error:

| Module (source-built) | Blob (vendor copy rule) | Install path |
|---|---|---|
| `libwcnss_qmi` (`hardware/qcom/wlan` qcwcn) | `vendor/oppo/A33f/proprietary/vendor/lib/libwcnss_qmi.so` | `/system/vendor/lib/libwcnss_qmi.so` |
| `libmm-omxcore` (`hardware/qcom/media` mm-core) | `vendor/oppo/A33f/proprietary/vendor/lib/libmm-omxcore.so` | `/system/vendor/lib/libmm-omxcore.so` |

- `libwcnss_qmi` had been packaged since phase 3 (latent through both earlier rounds — this
  scan caught it); `libmm-omxcore` became a collision when the O1 fix restored the full OMX
  set for the caf-msm8916 branch.
- **Correction:** both modules removed from `PRODUCT_PACKAGES` (the vendor blob wins — the
  vendor repo's copy rule is not under this tree's control; `wcnss_service` stays module-built
  because the vendor tree does not ship that binary). Comments added in `device.mk`.
- Regression test: `test_no_module_blob_install_collisions`.
- All other 91 packaged modules verified collision-free against the 492 vendor copy dests.

### D-O1-13 — scan tooling correction (Info)
The first pass of the rc-service scan reported 10 vendor binaries as "no provider" because the
parser missed vendor makefile dests without a leading slash. After correcting the parser,
**every rc service binary has a provider**: 10 blob copy rules (`irsc_util`, `rmt_storage`,
`qmuxd`, `netmgrd`, `mm-qcamera-daemon`, `qseecomd`, `time_daemon`, `mm-pp-daemon`,
`thermal-engine`, `vm_bms`) + 3 non-blob (`set_baseband.sh` = in-tree module, `/system/bin/charger`
= platform, `wcnss_service` = in-tree module). No defect in the tree itself.

## 2. Checks that pass (new coverage)

| # | Check | Result |
|---|---|---|
| S-01 | All 93 `PRODUCT_PACKAGES` entries resolve to a provider (in-tree module / pinned repo module / platform module / blob) | PASS (2 collisions found → fixed, see above) |
| S-02 | `manifest.xml` valid against AOSP Q-era `hal_manifest.xsd` (libvintf XSD) | **VALID** |
| S-03 | `compatibility_matrix.xml` valid against `compatibility_matrix.xsd` | **VALID** |
| S-04 | SELinux macro layer: every macro invoked by device `.te` (`set_prop`, `r_dir_file`, `binder_call`, `binder_service`, `binder_use`, `unix_socket_connect`, …) is defined in platform/legacy macro files | PASS |
| S-05 | `file_contexts` patterns compile (regex-level) | PASS |
| S-06 | `config.fs` structure (2 capability sections, `key: value` entries) | PASS |
| S-07 | rc service binary ↔ provider audit (13 services across `init.qcom.rc`, `init.target.rc`) | PASS after D-O1-13 correction |
| S-08 | Audio module existence on LOS 17.1: `android.hardware.audio@2.0-service` (`hardware/interfaces` `audio/common/all-versions/default/service/Android.mk`), `audio.a2dp.default` (`system/bt` `audio_a2dp_hw/Android.bp`), `audio@5.0-impl` / `effect@5.0-impl` (Q `hardware/interfaces`), `Camera2` (`packages/apps/Camera2` in manifest), `prebuilts/vndk/v28` (in manifest) | PASS |
| S-09 | Host regression suite | PASS — **29 tests** (was 28; collision guard added) |

## 3. VINTF provider map (manifest HAL ↔ provider), now complete

| Manifest HAL | Provider | Status |
|---|---|---|
| audio 5.0 / effect 5.0 | `android.hardware.audio@2.0-service` + `@5.0-impl` + `effect@5.0-impl` (platform) + `audio.primary.msm8916` (caf audio repo) + blob `android.hardware.bluetooth@1.0-impl-qti.so` (BT only) | OK |
| bluetooth 1.0 | **none** (see D-O1-08) | FAILED |
| camera.provider 2.4 | `camera.provider@2.4-service` + `camera.msm8916` (in-tree) + `camera.device@1.0-impl` | OK (sensor blobs missing → D-O1-09) |
| configstore 1.1 | platform default service | OK |
| graphics allocator/composer/mapper 2.0/2.1 | caf display repo modules | OK |
| keymaster 3.0 | `keymaster@3.0-service` soft (in-tree packages) | OK |
| light 2.0 | in-tree `android.hardware.light@2.0-service.a6000` | OK |
| memtrack 1.0 | caf display repo | OK |
| radio 1.0 + deprecated | rild blob stack (`rild` binary is NOT in vendor tree!) — see §4 | OPEN |
| renderscript 1.0 | `renderscript@1.0-impl` platform | OK |
| health 2.0 | in-tree packages | OK |
| usb 1.0 | in-tree `usb@1.0-service.cyanogen_8916` | OK |
| vibrator 1.0 | platform impl | OK |
| drm 1.0 | `drm@1.0-service` + clearkey 1.2 | OK (L3 Widevine blob missing) |
| wifi 1.3 / hostapd 1.1 / supplicant 1.2 | `android.hardware.wifi@1.0-service`, `hostapd`, `wpa_supplicant` + wlan repo + prima firmware | OK |
| power 1.0 | in-tree `power.msm8916` + platform service | OK |
| gnss 1.0 | `gnss@1.0-impl`/`service` + `gps.msm8916` (in-tree) | OK |
| media.omx 1.0 | caf media repo modules (blob `libmm-omxcore` core) | OK |
| cryptfshw 1.0 | `cryptfshw@1.0-base` only — service binary provider? | OPEN (see §4) |
| sensors 1.0 | `sensors@1.0-impl`/`service` + `sensors.msm8916` | OK |
| lineage.trust 1.0 | `vendor.lineage.trust@1.0-service` (interfaces repo) | OK |

## 4. Open items found during this scan (reported, not fixable now)

| ID | Item | Detail |
|---|---|---|
| D-O1-14 | `rild` binary | `manifest.xml` declares `android.hardware.radio@1.0` + deprecated, `rild.libpath` points to the blob `libril-qc-qmi-1.so`, but **no `rild` daemon exists in the vendor tree and no repo builds it** (`hardware/ril` lineage-17.1 builds `libril`/`rild`? — `rild` IS built by `hardware/ril/rild` on Q; LOS 17.1 manifest provides `hardware/ril`; device must package `rild` module). **Fix candidate for next round: `PRODUCT_PACKAGES += rild`** (needs verification that `hardware/ril` lineage-17.1 builds the `rild` module — NOT-TESTED here). |
| D-O1-15 | `cryptfshw` service | manifest declares `vendor.qti.hardware.cryptfshw@1.0`; only `@1.0-base` is packaged. Blob `vendor/bin/cryptfshw` absent from vendor tree → crypto HAL has no service. Needs blob (unobtainable) or removal of the manifest entry + `base` package. Decision deferred to next round. |
| D-O1-16 | `vendor.qti.hardware.perf/iop` | manifest declares perf@1.0 + iop@1.0; `perfd` blob missing (D-O1-10) so no service. Same resolution path: blob or manifest trim. Deferred. |
| D-O1-17 | Missing blobs — alternate sources found | Public-tree hunt results (see §5): 10 of the 34 missing blobs exist in `ZChrySA/proprietary_vendor_oppo_a33f` (btnvtool, hci_qcomm_init, cpp firmware ×3, libHevcSwDecoder, libwvdrm_L3, libWVStreamControlAPI_L3, libmmcamera2_q3a_core, libOmxVdecHevc [moot]). **No public tree found** for: the 25 remaining camera blobs (actuator_dw9718s family, chromatix gc2355_8916 / imx219_2gong / imx219_q8n13a, sony imx219 eeprom, libmmcamera_gc2355_8916, libmmcamera_imx219_q8n13a), `perfd` daemon, `lib64/libwpa_qmi_eap_proxy.so`, `libbt-vendor` (no source either). `LayeardDevMod/vendor_oppo_a33` (lineage-17.1) has camera blobs for the **A33 (non-f) sensors** (imx179/ov5648/s5k3h7/dw9714) — wrong hardware, not usable. |

## 5. Blob dependency swap — decision for next round

- Swapping/supplementing the vendor dependency with `ZChrySA/proprietary_vendor_oppo_a33f`
  would recover BT tools + Widevine L3 + q3a core + HevcSwDecoder (~10 entries) but its tree
  is an older CM-era set (302 files) and lacks the 98+ blob paths the current dependency
  provides — it cannot replace `rvvishal`, only supplement it.
- A supplement means: add a second `lineage.dependencies` vendor entry (different
  `target_path`, e.g. `vendor/oppo-alt`) + extra `PRODUCT_COPY_FILES` in the device tree, or
  fork-and-merge the vendor trees. Both are repo-restructuring decisions — **deferred to the
  next round with explicit user approval** per the no-unilateral-vendor-swap rule.

## 6. Round-2 fixes applied (same day, user-approved)

| Item | Resolution |
|---|---|
| D-O1-14 `rild` | **CLOSED (false positive):** AOSP Q `target/product/telephony_vendor.mk` line 21-22 carries `PRODUCT_PACKAGES := rild`; the chain `lineage_A33.mk` → `full_base_telephony.mk` → `telephony.mk` → `telephony_vendor.mk` packages it automatically from `hardware/ril` (in stock manifest). No device change needed. |
| D-O1-15 cryptfshw | **FIXED-SOURCE:** the service module upstream references (`…cryptfshw@1.0-service-qti.qsee`) comes from a repo LineageOS deleted; the sole surviving fork (LumosOS, pie) builds only `libcryptfs_hw`; the declared vendor tree ships no cryptfshw binary; `vendor/qcom/opensource/interfaces` is not in the LOS manifest and defines only the hidl stub. Manifest entry + `@1.0-base` package removed; FDE falls back to software crypto (graceful libcryptfs_hw path). |
| D-O1-16 perf/iop | **FIXED-SOURCE:** official msm8916-common declares neither HAL; both manifest entries removed. `ro.vendor.extension_library`/`vendor.iop.*` props kept — `libqti-perfd-client.so` exists in the declared vendor tree. |
| D-O1-17 blob recovery | **FIXED-SOURCE (9/34):** `ZChrySA/proprietary_vendor_oppo_a33f` added to `lineage.dependencies` (`vendor/oppo-alt`, master) with 9 `PRODUCT_COPY_FILES` rules: `btnvtool`, `hci_qcomm_init`, `cpp_firmware_v1_1_1/1_1_6/1_2_0`, `libHevcSwDecoder.so` (the blob `libmm-omxcore` registry expects it), `libmmcamera2_q3a_core.so`, `libwvdrm_L3.so`, `libWVStreamControlAPI_L3.so`. The 10th match (`lib/libOmxVdecHevc.so`) is deliberately NOT copied — that module is source-built and the blob would collide. Blob coverage: 213/247 → **222/247 (90%)**. Remaining 24 missing: 20 A33f camera sensor blobs, `perfd`, `lib64/libwpa_qmi_eap_proxy.so`, `libbt-vendor` — found in **no** public tree; BT remains provider-less (no source, no blob). |
| Tests | 29 → **32** (`test_rild_provided_by_platform_inheritance`, `test_unprovidable_qti_hal_entries_trimmed`, `test_alt_vendor_blob_supplement`). |

Hardware caveat (NOT-TESTED): the 9 supplemented blobs come from a public same-device tree
(ZChrySA, "vendor blobs for oppo a33f"); their build/version identity was not verified against
a stock A33f ROM dump — flagged as REPORTED-source, on-device verification BLOCKED.

## 8. Round-3: memory profile corrected to the physical device (1 GB)

The owner confirmed the actual hardware: **A33f with 1 GB RAM / 16 GB storage** (the A33f
ships as the 1 GB "Neo 7" variant). The tree had statically deployed the **2 GB** branch of
the removed libinit_msm8916 profile (public-spec assumption). Corrections (D-O1-18):

| Setting | Before | After | Why |
|---|---|---|---|
| `dalvik.vm.heapgrowthlimit` | 256m | **128m** | 1 GB branch of libinit (`is2GB()` = false) |
| `dalvik.vm.heapsize` | 512m | **256m** | per-app ceiling must not balloon on 1 GB |
| `dalvik.vm.heapminfree` | 2m | **512k** | 1 GB branch |
| `ro.vendor.qti.sys.fw.bg_apps_limit` | 17 | **9** | fewer cached background apps on 1 GB |
| `zramsize` | 268435456 (256 MB) | **536870912 (512 MB)** | 50% of RAM — the safe maximum for a zram-only device with lzo (~2.5–3x compression → ~1–1.5 GB effective swap pool) |
| `vm.swappiness` | 35 | **100** | zram-only device: keep anonymous pages moving into the compressed pool (no file swap exists to compete) |
| file swap on eMMC | — | **not added** | `/data` defaults to f2fs and the 3.10 msm8939 kernel cannot host an f2fs swapfile; an ext4 `/data` swapfile would add eMMC wear and thrash — rejected |

Kernel support verified: `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y` in
`arch/arm64/configs/lineageos_a37f_defconfig` (yashraj22/kernel_oppo_A37f lineage-17.1);
lzo selected at init (`/sys/block/zram0/comp_algorithm`). If on-device instability is ever
observed, revert `zramsize` to `268435456` (documented in the fstab comment).

## 7. Status deltas (validation matrix)

| Row | Claim | Old | New |
|---|---|---|---|
| V-24 | SELinux compiles | BLOCKED | BLOCKED (unchanged) + macro/type layer now fully resolved (S-04) |
| V-25 | VINTF assembly | BLOCKED | schema-level **PASS** (S-02, S-03); full assembly still BLOCKED |
| V-36.. | module/blob collision audit | n/a | PASS after D-O1-12 fix |
| V-37 | rc service binary providers | n/a | PASS (S-07) |
| V-38 | Audio/BT platform module existence | n/a | PASS (S-08) |
| V-39 | `rild` packaged | n/a | OPEN (D-O1-14 — next-round fix candidate) |
| V-40 | cryptfshw service | n/a | OPEN (D-O1-15) |
| V-41 | perf/iop services | n/a | OPEN (D-O1-16) |
| V-42 | blob alternates | n/a | documented (D-O1-17) |
