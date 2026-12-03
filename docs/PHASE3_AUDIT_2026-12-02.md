# OPPO A33f phase3 full-source audit — 2026-12-02

Session branch: `arena/7f874256-device-oppo-a33` (base commit `ca61629`,
branched from the published `oppo-a33f` consolidation). Confirmed project
target: **OPPO A33f, LineageOS 17.1 / Android 10**. The PDF handover
("Ultimate Master Project Handover & Development Prompt") was read in full
(11 pages) and executed: live repository reconstruction, full source read,
external dependency verification against the actual LineageOS 17.1 trees,
implementation of the highest-priority fixes, and this evidence report.

Statuses used: PASS = the exact check ran and succeeded; FIXED-SOURCE =
source changed without build/runtime proof; BLOCKED = required
environment/evidence missing; FAILED = an executed check failed; NOT-TESTED =
not performed. There is no invented completion score.

## 1. Live repository reconstruction — PASS (inspection only)

- Remote default branch: `lineageos-17.1` at `4166ad9` (unchanged).
- Live remote heads (GitHub API): `lineageos-17.1`, `oppo-a33f`,
  `phase1/source-cleanup`, `phase2/c4-p0-remediation`,
  `phase2/c7-selinux-audit`, `phase2/c7-sepolicy-integration`,
  `phase2/g0-verified-fixes`, plus one Arena session branch.
- This session works on `arena/7f874256-device-oppo-a33`; original published
  branches were not touched. No force-push, no reset of published work.

## 2. Method and external evidence collected (all read in full)

Snapshots were downloaded to a temporary inspection area (not committed):

| Source | Revision | Why |
|---|---|---|
| LineageOS/android_system_core | lineage-17.1 | init first-stage mount + fstab read paths, init.rc imports |
| LineageOS/android_hardware_interfaces | lineage-17.1 | existence of every HAL module name in device.mk |
| LineageOS/android_build | lineage-17.1 (cloned) | BOARD_*/PRODUCT_* variables actually consumed by Q |
| LineageOS/android_system_sepolicy | lineage-17.1 (cloned) | property/file labels, neverallow checks |
| LineageOS/android_device_qcom_sepolicy | lineage-17.1-legacy | the declared legacy policy dependency (types, contexts) |
| LineageOS/android_device_samsung_jf-common | lineage-17.1 | official non-SAR Q reference for fstab handling |
| Jebaitedneko/device_oppo_msm8916-common + device_oppo_A37f | master | upstream LOS 17.1 Oppo msm8916 baseline for comparison |
| rvvishal/OPPO_A33f_VENDOR_LOS17.1 | lineage-17.1 | the declared vendor dependency (502 files inspected) |
| yashraj22/kernel_oppo_A37f | lineage-17.1 (full tree) | kernel/DTB configuration chain |
| LineageOS/android_external_toybox | lineage-17.1 | `strings` availability for set_baseband.sh |

## 3. Findings fixed this session (FIXED-SOURCE)

### P3F-01 — Critical — nothing mounted /system on first boot — FIXED-SOURCE
- Files: `rootdir/etc/fstab.qcom`, `device.mk`.
- Root cause: On Android 10, first-stage init mounts `/system` **only** from
  fstab entries flagged `first_stage_mount`, read from `/fstab.{hardware}` in
  the **boot ramdisk** (`fs_mgr_fstab.cpp GetFstabPath()` tries `/odm/etc`,
  `/vendor/etc`, then ramdisk `/` — `/vendor` is not mounted yet). This tree
  installed fstab.qcom only to `/vendor/etc` and marked the /system entry
  `wait,recoveryonly`. Result: first-stage mount skipped (empty fstab) →
  `execv("/system/bin/init")` fails → boot dead. No ramdisk fstab existed at
  all. The historical C4/C8 work (swap path, ZRAM) never touched this.
- Fix: `/system` entry is now `wait,first_stage_mount`, and fstab.qcom is
  additionally copied to `$(TARGET_COPY_OUT_RAMDISK)/fstab.qcom`. The
  officially-supported LOS 17.1 Galaxy S4 (jf-common) uses exactly this
  pattern. `swapon_all /vendor/etc/fstab.qcom` (second stage) is unchanged.
- Test: new `test_fstab_first_stage_mount_contract` PASS.

### P3F-02 — Critical — boot image built without any DTB — FIXED-SOURCE
- Files: `BoardConfig.mk`.
- Root cause: `BOARD_KERNEL_IMAGE_NAME := Image` +
  `BOARD_KERNEL_SEPARATED_DT := true` + `TARGET_CUSTOM_DTBTOOL :=
  dtbToolOppo` are all **unconsumed by the Android 10 build** (verified
  against the full LineageOS/android_build lineage-17.1 tree: zero
  references). The resulting boot.img would contain no DTB at all.
- Fix: `BOARD_KERNEL_IMAGE_NAME := Image.gz-dtb`. The selected kernel provides
  the Image.gz-dtb target and its dtb-y list contains
  `msm8916-mtp-15399.dtb` (defconfig `CONFIG_MACH_15399=y` →
  `select MACH_OPPO_MSM8939` → `ARCH_MSM8916`; the ARM64 DTS makefile is a
  symlink to the ARM one). The msm8916 bootloader selects the appended DTB by
  board ID at boot. The upstream LOS 17.1 oppo msm8916-common/A37f tree uses
  the same value for the same kernel family. The dtbtool host tool remains in
  `dtbtool/` for reference but no longer builds (its guard variable is gone).
- Test: new `test_kernel_dtb_contract` PASS. Board-ID provenance (15399 vs the
  real A33f handset) remains BLOCKED (unchanged from previous reports).

### P3F-03 — High — sensor HAL could never start — FIXED-SOURCE
- Files: `device.mk`.
- Root cause: `android.hardware.sensors@1.0-impl` was packaged but not
  `android.hardware.sensors@1.0-service`. A passthrough HAL still needs its
  service binary to register with hwservicemanager; `manifest.xml` declares
  `android.hardware.sensors@1.0 (passthrough)` and nothing would serve it.
- Fix: service binary added (module verified in LineageOS
  android_hardware_interfaces lineage-17.1).
- Test: new `test_sensors_service_packaged` PASS. Sensor runtime NOT-TESTED.

### P3F-04 — High — PRODUCT_PACKAGES entries with no provider — FIXED-SOURCE
- Files: `device.mk`.
- Root cause: `libbt-vendor`, `libcnefeatureconfig`, `librmnetctl` and
  `keystore.msm8916` are not built by this tree, do not exist as modules in
  LineageOS 17.1 platform trees, are absent from the selected vendor repo
  (rvvishal, 502 files inspected) and from `proprietary-files*.txt`. They were
  silently skipped by the build (PRODUCT_ENFORCE_PACKAGES_EXIST is not
  enabled), which makes the config lie about what ships.
- Fix: removed. BT ships via the vendor blob HAL
  (`android.hardware.bluetooth@1.0-impl-qti` + service, present in the vendor
  tree); keymaster falls back to SoftKeymasterDevice (verified in
  hardware/interfaces keymaster/3.0 KeymasterDevice.cpp). If a real device
  dump contains a `keystore.msm8916.so` blob, add it to
  `proprietary-files-qc.txt` and re-introduce the module with that evidence.
- Test: new `test_no_unprovidable_modules` PASS.

### P3F-05 — High — set_baseband service could never exec — FIXED-SOURCE
- Files: `rootdir/etc/init.qcom.rc`, `rootdir/etc/set_baseband.sh`,
  `sepolicy/file_contexts`, `sepolicy/init_shell.te`.
- Root cause: the service execed `/vendor/bin/sh`, which does not exist on
  Android 10 (toybox sh is `/system/bin/sh`; no vendor sh ships in this
  vendor). Also the script had no SELinux file label, and `qti_init_shell`
  had no rule to set `radio_prop` (`gsm.*` maps to `radio_prop` on Q), so even
  a running script could not set `gsm.version.baseband`.
- Fix: init now execs `/system/vendor/bin/set_baseband.sh` directly (Q init
  computes the domain from args_[0]; the legacy policy's
  `init_daemon_domain(qti_init_shell)` provides the transition once the script
  is labeled `qti_init_shell_exec`); shebang corrected to `/system/bin/sh`
  (`strings` verified present in Q toybox: CONFIG_STRINGS=y); file label and
  `set_prop(qti_init_shell, radio_prop)` added.
- Test: new `test_set_baseband_contract` PASS. Runtime NOT-TESTED.

### P3F-06 — Medium — no thermal management service — FIXED-SOURCE
- Files: `rootdir/etc/init.qcom.rc`.
- Root cause: `thermal-engine` is shipped by the vendor tree and its domain +
  file label already exist (legacy policy), but no init service started it
  (the upstream oppo msm8916-common tree declares one).
- Fix: `service thermal-engine /system/vendor/bin/thermal-engine` added
  (upstream-equivalent definition).
- Test: new `test_thermal_engine_service` PASS. Runtime NOT-TESTED.

### P3F-07 — Low — dead BoardConfig variables and stale policy label — FIXED-SOURCE
- Files: `BoardConfig.mk`, `sepolicy/file_contexts`, `rootdir/etc/ueventd.qcom.rc`.
- `TARGET_INIT_VENDOR_LIB` / `TARGET_PLATFORM_DEVICE_BASE` (vendor init libs
  no longer exist on Q — the property-setting code in `libinit_msm8916` never
  runs; alarm-boot properties it used to set are lost on Q) and
  `DEVICE_MATRIX_FILE` (no consumer in the Q build) were removed with
  comments. The stale
  `android.hardware.power@1.0-service.a6000` exec label (binary never built
  here; the AOSP `android.hardware.power@1.0-service` is labeled by platform
  policy) was removed. Duplicate `/dev/adsprpc-smd` ueventd entry deduplicated.
- Test: `test_dead_boardconfig_vars_removed`,
  `test_ueventd_no_duplicate_entries` PASS.

## 4. Findings verified but NOT changed (need device/build evidence or user decision)

| ID | Severity | Status | Evidence |
|---|---|---|---|
| P3F-08 | High | BLOCKED | **Vendor blob coverage gap.** rvvishal/OPPO_A33f_VENDOR_LOS17.1 provides ~109 of the 240 blob paths in `proprietary-files-qc.txt` (32-bit only, no lib64). Missing 131 paths are concentrated in camera chromatix/actuator/sensor libs + cpp firmware (camera broken), `libOmxVdecHevc`/`libHevcSwDecoder` (HEVC decode broken), 64-bit variants of graphics/audio/RIL/QSEE libs (harmless for this 32-bit-only userspace), `btnvtool`/`hci_qcomm_init`/`libbtnv` (BT config tools), 64-bit `libloc_api_v02`, and `perfd`. A ROM built with only the declared dependencies would boot into a system without camera and with degraded media/BT tooling. Blobs must come from a real A33f dump via `extract-files.sh`, or a more complete vendor repo must be selected. Not fixable from source alone. |
| P3F-09 | High | BLOCKED | **Board ID provenance.** Kernel labels `CONFIG_MACH_15399` as "A37f board"; whether the physical A33f reports board ID 15399 is unknown. The appended-DTB mechanism mitigates selection errors (all msm8916 DTBs from dtb-y are appended and matched by ID), but `msm8916-mtp-15399`'s hardware map (sensors, touch, panel) must match A33f hardware. Requires stock boot/DTB evidence from the handset. |
| P3F-10 | Medium | NOT-TESTED | **Boot offsets.** `BOARD_KERNEL_TAGS_OFFSET := 0x00000100` / `BOARD_RAMDISK_OFFSET := 0x01000000` differ from the upstream A37f tree (`0x01E00000` / `0x02000000`). No stock A33f boot.img evidence is available; changing without evidence would be guesswork. Verify against the stock boot image before first flash. |
| P3F-11 | Medium | FIXED-SOURCE (prior) | **Kernel selection remains an A37f tree** (F-04 in the handover). `TARGET_KERNEL_SOURCE := kernel/oppo/msm8939` = yashraj22/kernel_oppo_A37f lineage-17.1. It has `CONFIG_ARCH_MSM8916=y`, ZRAM/LZO, SELinux, and the 15399 DTB, but full driver-level A33f compatibility is unverified. |
| P3F-12 | Low | NOT-TESTED | **VINTF.** `manifest.xml` was cross-checked for module availability; `PRODUCT_ENFORCE_VINTF_MANIFEST` is not set by LineageOS 17.1, so the runtime check is lenient. Full framework-matrix validation still requires a real build (`assemble_vintf`). |
| P3F-13 | Low | NOT-TESTED | **SELinux compile.** The legacy policy compiles conceptually (types used by local .te files verified present in sepolicy-legacy/platform; `system_file` exists as a type in Q), but a real `m selinux_policy` compile with neverallow enforcement is the only proof. Policy input set includes more than inspected snapshots. |
| P3F-14 | Info | OPEN | **rc/self-referencing cleanup candidates** (P2/P3): `audio_policy_configuration.xml` version 1.0 verified compatible with the Q PolicySerializer (mVersion=1.0); `ro.product.first_api_level=19` is set via PRODUCT_PROPERTY_OVERRIDES instead of `PRODUCT_SHIPPING_API_LEVEL := 19` (works via vendor build.prop, cleaner via SHIPPING); `BOARD_USES_GENERIC_AUDIO := true` alongside ALSA audio is a leftover (upstream does not set it); `btm_def_local_name "Kraft-A6000"` is A6000-era Bluetooth branding; `apns-conf.xml` (592 KB) is referenced by nothing in this tree; `overlay/.../ancient_strings.xml` carries a foreign-ROM maintainer string; `configs/privapp-permissions-qti.xml` matches the vendor qcrilmsgtunnel module. |

## 5. Validation executed this session

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests` (21 tests, incl. 9 new) | PASS |
| `git diff --check` | PASS (no whitespace errors) |
| Module-name cross-check of every PRODUCT_PACKAGES entry against local trees, LineageOS android_hardware_interfaces lineage-17.1, rvvishal vendor modules, and proprietary-files*.txt | PASS (analysis; findings P3F-03/P3F-04) |
| fstab/init first-stage flow re-derived from lineage-17.1 init sources | PASS (analysis; finding P3F-01) |
| Kernel config chain MACH_15399 → MACH_OPPO_MSM8939 → ARCH_MSM8916 verified in the actual kernel tree | PASS (analysis) |
| Vendor blob coverage diff (extract-utils destination mapping) | PASS (analysis; finding P3F-08) |
| Android build / kernel build / SELinux compile / device test | BLOCKED (no Android workspace, toolchain, or handset here) |

Commits (this branch, on top of `ca61629`):

```
baf74e6 phase3: first-stage mount /system and sensors service packaging
1979503 phase3: build kernel as Image.gz-dtb and drop dead Q build config
64822bc phase3: fix set_baseband exec, add thermal-engine, policy labels
<tests> phase3: extend host source-contract tests
<docs>  phase3: record phase3 full-source audit
```

## 6. Remaining work, in PDF Section 18 priority order

- **P0:** A33f vendor blob completion (P3F-08) — needs a device dump or a
  complete vendor repo; stock boot.img offsets + board-ID evidence (P3F-09/10).
- **P1:** full LineageOS 17.1 workspace build: `m selinux_policy`, then
  `m bootimage recoveryimage`, then `m bacon`, fixing real errors as they
  appear; kernel cross-build with the appended-DTB target.
- **P2:** verify HAL/binary linkage after blobs are complete (audio/camera/
  GNSS/RIL remain NOT-TESTED at ABI level).
- **P3:** cosmetic/branding list in P3F-14.

No flashable ROM has been produced by this session, and nothing in this
report should be read as build or boot proof.
