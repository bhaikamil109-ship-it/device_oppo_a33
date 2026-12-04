# O1 Master Reconciliation Audit — device_oppo_a33

- **Date:** 2026-12-02
- **Branch:** `arena/7f874256-device-oppo-a33` (base `oppo-a33f` @ `ca61629`)
- **Trigger:** O1 execution prompt ("Ultimate Source Audit, Reconciliation & Completion Execution Prompt")
- **Companion docs:** `O1_DEFECT_REGISTER.md`, `O1_VALIDATION_MATRIX.md`, `O1_VENDOR_BLOB_AUDIT.md`,
  `O1_BOARD_BOOT_AUDIT.md`, `O1_SELINUX_AUDIT.md`
- **Rule set applied:** never invent evidence; statuses limited to
  `PASS / FIXED-SOURCE / BLOCKED / FAILED / NOT-TESTED / REPORTED-PASS`
  (`PASS` only for claims reproduced this session); `SELINUX_IGNORE_NEVERALLOWS := false`;
  no permissive mode; no force-push/history rewrite; A33f identity preserved;
  PR #2 not merged without explicit approval.

## 0. Summary

| Area | Status |
|---|---|
| O1-A repo reconstruction + historical-claims reproduction | PASS |
| PR #2 five phase-3 fixes: actual-correctness verification | PASS (source-level; one redundant rule found) |
| libinit_msm8916 open investigation (O1 §6) | FIXED-SOURCE (module unpackaged, values made static) |
| HAL provider chain (O1 §10, was P0-OPEN) | FIXED-SOURCE (`lineage.dependencies` pinned to `lineage-17.1-caf-msm8916`) |
| Vendor blob recalculation (O1 §4) | PASS (34 missing entries; machine-readable outputs written) |
| SELinux static reconciliation (O1 §9) | PASS (static) / compile BLOCKED |
| Board/DTB/boot-image audit (O1 §7) | source PASS; hardware items BLOCKED |
| Init/fstab audit | FIXED-SOURCE (phase-3 fixes re-verified) |
| Cosmetic cleanup | FIXED-SOURCE |
| Host regression suite | PASS (28 tests, up from 21) |
| Android build / SELinux compile / device boot | BLOCKED (no build environment, no device) |

## 1. O1-A — repository reconstruction

- Working tree `arena/7f874256-device-oppo-a33` @ `8459e5f6`, clean at session start
  (all phase-3 work committed and pushed; PR #2 open, MERGEABLE/CLEAN, **not merged**).
- The clone was shallow; `git fetch --unshallow origin '+refs/heads/*:refs/remotes/origin/*'`
  was applied (no history rewrite — an unshallow adds objects only).
- Ancestry reproduced after unshallow:
  - `ca61629` is **16 ahead** of C7 tip `ce37015`, **56 ahead** of `lineageos-17.1` tip `4166ad9`,
    **0 behind** → the "C7 = lineageos-17.1 + 14 + 2" historical claim is reproduced.
  - `origin/arena/fd0ddc45-device-oppo-a33` (`7c96052`) also live.
- Uncommitted work from the running session was preserved (never reset/cleaned), per O1 rule.

## 2. PR #2 — the five phase-3 fixes verified for actual correctness (not text match)

### 2.1 fstab `wait,first_stage_mount` + ramdisk copy
- **Source truth:** Android 10 first-stage init reads `fstab.{hardware}` from the **ramdisk**
  when no device-tree fstab exists; `first_stage_mount` gates the /system mount; `fs_mgr`
  falls back to the f2fs line when ext4 fails.
- **Verified:** `rootdir/etc/fstab.qcom` /system line carries `wait,first_stage_mount`;
  `device.mk` copies it to `$(TARGET_COPY_OUT_RAMDISK)/fstab.qcom`; the tree is non-SAR
  (no `BOARD_BUILD_SYSTEM_ROOT_IMAGE`), so a ramdisk fstab is the correct mount path.
- **Status:** FIXED-SOURCE (boot-time behaviour itself: BLOCKED — needs device).

### 2.2 `BOARD_KERNEL_IMAGE_NAME := Image.gz-dtb` + dead vars removed
- **Source truth:** `vendor/lineage build/tasks/kernel.mk` (lineage-17.1, 455 lines) hard-requires
  `BOARD_KERNEL_IMAGE_NAME` via `$(error)`; with `CONFIG_OF=y` it builds dtbs into the image;
  `=m` modules would auto-`modules_install`, but `lineageos_a37f_defconfig` has `CONFIG_MODULES`
  unset → no module step. `TARGET_INIT_VENDOR_LIB`, `TARGET_PLATFORM_DEVICE_BASE`,
  `DEVICE_MATRIX_FILE`, `BOARD_KERNEL_SEPARATED_DT`, `dtbToolOppo` have no consumer on Q.
- **Status:** FIXED-SOURCE; contract test `test_kernel_dtb_contract` re-passes.

### 2.3 sensors@1.0-service packaged
- Re-verified: `android.hardware.sensors@1.0-impl` + `@1.0-service` + `sensors.msm8916` (in-tree)
  all packaged; the manifest declares `android.hardware.sensors` 1.0, so a service binary is
  mandatory for hwservicemanager registration. Status: FIXED-SOURCE.

### 2.4 set_baseband direct exec + label + prop rule
- Re-verified: `service set_baseband /system/vendor/bin/set_baseband.sh` (direct exec; Q has no
  `/vendor/bin/sh`), `#!/system/bin/sh` shebang, `qti_init_shell_exec` file_contexts label.
- **New O1 finding:** the `set_prop(qti_init_shell, radio_prop)` rule added by phase 3 is
  **redundant** — `sepolicy-legacy/common/init_shell.te` (line ~236) already grants
  `set_prop(qti_init_shell, radio_prop)`, and `gsm.` maps to `radio_prop` via
  `system/sepolicy/private/property_contexts`. The device-side duplicate was removed this
  session (D-O1-04). Phase-3 fix was correct but partly redundant; documented, not reverted.

### 2.5 tests 21 → re-run
- All 21 phase-3 tests re-passed unchanged before this session's edits; after O1 edits the
  suite grew to **28 tests** and passes (`python3 -m unittest discover -s tests`).

## 3. libinit_msm8916 — open investigation concluded (O1 §6)

### 3.1 Dead-code proof (source-level)
- `LineageOS/android_system_core` lineage-17.1: `vendor_init.h` exists, `vendor_init.cpp` is a
  **weak empty stub**; `init.cpp`/`main.cpp` contain **zero** references to
  `vendor_load_properties()` → Q init never calls vendor init libraries.
- `property_service.h` on Q declares `property_set` as a
  `uint32_t (*)(const std::string&, const std::string&)` function pointer; the legacy library's
  `void property_set(const char*, const char*)` linkage is compile-incompatible even if it were
  linked.
- Upstream (`Jebaitedneko/msm8916-common`, master) does **not** package `libinit_msm8916` either.

### 3.2 Function / property table (from `init/init_msm8916.cpp`, kept for reference)

| Function | Property set | 1 GB branch | 2 GB branch | O1 replacement |
|---|---|---|---|---|
| `vendor_load_properties()` | entry point (never called on Q) | — | — | removal of packaging |
| `set_device_dalvik_properties()` | `dalvik.vm.heapstartsize` | 16m | 16m | static `16m` |
| | `dalvik.vm.heapgrowthlimit` | 128m | **256m** | static `256m` |
| | `dalvik.vm.heapsize` | 256m | **512m** | static `512m` |
| | `dalvik.vm.heaptargetutilization` | 0.75 | 0.75 | static `0.75` |
| | `dalvik.vm.heapminfree` | 512k | **2m** | static `2m` |
| | `dalvik.vm.heapmaxfree` | 8m | 8m | static `8m` |
| | `ro.vendor.qti.sys.fw.bg_apps_limit` | 9 | **17** | static `17` |
| `init_alarm_boot_properties()` | `ro.alarm_boot` (true if boot_reason==3 && /persist/alarm/powerOffAlarmSet==1, or ro.boot.alarmboot=true) | — | — | **dropped**: no consumer found |
| `is2GB()` | `sysinfo().totalram > 1 GiB` | — | — | ROUND-3 UPDATE: user-confirmed physical unit is 1 GB RAM/16 GB storage (A33f/Neo 7 variant) → **1 GB branch deployed** (D-O1-18) |

### 3.3 Consumer analysis (all searched device + vendor trees)
- `ro.alarm_boot`: no `.rc`/`.mk`/`.xml` consumer in the device or vendor tree; the LineageOS
  power-off alarm UI is absent on 17.1. Replacement **not** added (no fabricated functionality).
- `bg_apps_limit`: only the library itself references it; `ro.vendor.qti.sys.fw.bg_apps_limit=17`
  is now a static prop (consumed by the QTI framework if present).
- `dalvik.vm.heap*`: ART reads them directly from build props — static values are equivalent.
- **Fix (D-O1-07):** `PRODUCT_PACKAGES` no longer contains `libinit_msm8916` (source kept under
  `init/` for reference); device.mk carries the static dalvik block (1 GB branch — see D-O1-18).
- Regression tests: `test_libinit_msm8916_not_packaged`, `test_dalvik_heap_static_1gb_profile`.

## 4. HAL provider chain — P0 resolved (O1 §10)

The earlier open question ("who builds `audio.primary.msm8916`, `gralloc.msm8916`,
`hwcomposer.msm8916`, the OMX stack for msm8916 on LineageOS 17.1?") is now answered with
verified evidence:

| Repo | Branch used by stock manifest | Branch actually required | Modules provided |
|---|---|---|---|
| `LineageOS/android_hardware_qcom_audio` | `lineage-17.1` (msm8916 excluded by its root filter) | **`lineage-17.1-caf-msm8916`** | `audio.primary.msm8916`, `libqcomvisualizer`, `libqcomvoiceprocessing`, `libqcompostprocbundle`, `libaudio-resampler` |
| `LineageOS/android_hardware_qcom_display` | `lineage-17.1` | **`lineage-17.1-caf-msm8916`** | `gralloc.msm8916`, `hwcomposer.msm8916`, `memtrack.msm8916`, `copybit.msm8916`, `libgenlock` |
| `LineageOS/android_hardware_qcom_media` | `lineage-17.1` | **`lineage-17.1-caf-msm8916`** | `libOmxCore`, `libmm-omxcore`, `libOmxVdec`, `libOmxVdecHevc`, `libOmxSwVdec`, `libOmxVenc`, `libOmxSwVencMpeg4`, `libOmxSwVencHevc`, `libOmxVidcCommon`, `libstagefrighthw` |

- The caf-msm8916 media branch's root `Android.mk` includes `mm-video-v4l2` **and**
  `libc2dcolorconvert` for `msm8909 msm8916 msm8939` — all twelve OMX modules packaged by the
  device tree are buildable. An interim edit that dropped four of them
  (`libmm-omxcore`, `libOmxVdecHevc`, `libOmxSwVencHevc`, `libOmxVidcCommon`) was made against
  the wrong branch's evidence and was **reverted** in the same session.
- `lineage.dependencies` now pins all three repos to `lineage-17.1-caf-msm8916` (D-O1-01).
- `vendor.lineage.trust@1.0-service` (source: `android_hardware_lineage_interfaces`, absent from
  the stock manifest) and `FMRadio`/`libfmjni` (source: `packages/apps/FMRadio`) added to
  `lineage.dependencies` at `lineage-17.1` (D-O1-02).
- **Still without a provider (documented, not fixable from source):**
  - Bluetooth: `hardware/qcom/bt` lineage-17.1 has **no `msm8916` directory** (only
    msm8909/msm8960/msm8992/msm8996), and the vendor dependency has neither `libbt-vendor` nor
    the `hci_qcomm_init`/`btnvtool` blobs → `android.hardware.bluetooth@1.0` is declared but has
    no service. FAILED / open (D-O1-08).
  - Camera sensor support blobs (actuator/chromatix/eeprom/cpp firmware) missing → camera
    degraded. FAILED / open (D-O1-09).
  - `perfd`, Widevine L3 pair, `libwpa_qmi_eap_proxy` (lib64) missing. FAILED / open (D-O1-10).
- Regression tests: `test_media_hal_repos_pinned_to_caf_msm8916`,
  `test_extra_lineage_dependency_repos`.

## 5. Vendor blob recalculation (O1 §4)

Recalculated with basename fallback + `readelf` arch extraction
(`docs/audit/vendor_blob_inventory.csv`, `vendor_blob_missing.txt`):

- `proprietary-files-qc.txt` (240 entries) + `proprietary-files.txt` (7) = 247, no duplicates.
- **98 VENDOR-COPY** (exact `A33f-vendor.mk` copy rule) · **113 VENDOR-DIFF-PATH** (basename
  found at a different vendor path; 84 are the expected 32-bit `lib64`→`lib` relocations)
  · **2 VENDOR-FILE-NO-COPY** (`priv-app/qcrilmsgtunnel/qcrilmsgtunnel.apk`,
  `vendor/lib/libtime_genoff.so` — present, no copy rule) · **34 MISSING**.
- All 184 ELF blobs present are `ELF32 / ARM` — consistent with a 32-bit user-space msm8916.
- The 34 missing entries are dominated by camera (26), BT tools (2+1 lib64), HEVC blob pair
  (moot — now built from source), `perfd`, Widevine L3 pair. Details: `O1_VENDOR_BLOB_AUDIT.md`.
- No blobs were fabricated; no entries silently dropped; the earlier 109/131 figures from the
  exact-path pass are superseded.

## 6. SELinux reconciliation (O1 §9)

Static-only (compile BLOCKED — no Android build environment):
- No duplicate type declarations within device sepolicy; no same-name type declared by both
  device and legacy/platform dirs (so the duplicate-basename files that Q's `build_policy`
  wildcard concatenates only produce harmless duplicate allow rules).
- `qemu_hw_mainkeys_prop` (referenced by `priv_app.te`) is declared nowhere and set by nothing →
  rule removed (D-O1-03).
- `file_contexts`: every label type resolves (legacy `sensors_exec`, `sensors_data_file`,
  `camera_socket`, `smd_device`, `persist_block_device`, `qti_init_shell_exec`; platform
  `sysfs_leds`, `hal_light_default_exec`, `hal_usb_default_exec`); the light/usb HIDL services
  are in-tree `proprietary:true` `cc_binary`s with `relative_install_path: "hw"`, so their
  `bin/hw` labels are correct.
- `SELINUX_IGNORE_NEVERALLOWS := false` set **after** the `sepolicy-legacy` include in
  BoardConfig — the legacy `.mk`'s userdebug `true` is overridden. No permissive mode.
- Full detail: `O1_SELINUX_AUDIT.md`.

## 7. Board / boot / kernel integration (O1 §7, §12)

- `Image.gz-dtb` contract re-verified against `vendor/lineage kernel.mk` (source-level PASS).
- `TARGET_KERNEL_SOURCE := kernel/oppo/msm8939` matches the `lineage.dependencies` target path;
  `TARGET_KERNEL_ARCH := arm64`; `TARGET_KERNEL_CONFIG := lineageos_a37f_defconfig`
  (`CONFIG_MODULES` unset → no modules step).
- Board-ID 15399 / A37f kernel board name, boot-image offsets, dtb content: REPORTED-PASS /
  BLOCKED — details in `O1_BOARD_BOOT_AUDIT.md` (kernel tarball no longer in the sandbox, and
  unpacking the real `boot.img` needs hardware/artifacts not present).

## 8. Cosmetic cleanup (O1 §11)

- `apns-conf.xml` (592 KB) removed — referenced by nothing in the tree (D-O1-05a).
- `overlay/packages/apps/Settings/res/values/ancient_strings.xml` removed — foreign-ROM
  maintainer string with no consumer (D-O1-05b).
- Bluetooth local name and default tether SSID: `Kraft-A6000` → `OPPO A33f` (D-O1-06;
  `android.hardware.light@2.0-service.a6000` module name is a real in-tree module and keeps
  its `a6000` segment — that is a module identity, not a branding claim).
- `BOARD_USES_GENERIC_AUDIO`, `ro.product.first_api_level` handling and the
  `audio_policy_configuration.xml` v1.0 question were reviewed: first two already absent from
  BoardConfig / acceptable as-is; XML `mVersion=1.0` matches the Q PolicySerializer
  (phase-3 P3F-14 conclusion re-confirmed). No further change.

## 9. Validation and open items

- Machine-readable matrix: `O1_VALIDATION_MATRIX.md`.
- Defect register with per-fix fields (Priority/File/Root cause/Evidence/Correction/Regression
  test/Impact): `O1_DEFECT_REGISTER.md`.
- **Merge policy:** PR #2 remains open and unmerged; this work is pushed to the session branch
  so PR #2 picks it up automatically. Merging requires explicit user approval.
