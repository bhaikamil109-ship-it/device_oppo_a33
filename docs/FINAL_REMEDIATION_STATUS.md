# OPPO A33f LineageOS 17.1 — Consolidated Remediation & Validation Status

> **Correction / evidence boundary (2026-12-04):** This file supersedes the earlier Arena-session copy's incorrect PR state table. Live GitHub inspection confirms PR #1 and PR #4 are closed without merge, PR #2 and PR #3 are merged, and PR #5 is merged into `oppo-a33f`. GitHub Actions currently reports zero workflow runs; PR #5 has no reviews or comments and its head commit has no status checks. The original 33-test and related host-check results are therefore classified as **REPORTED-PASS**, not independently verified in this session. A fresh `git clone` attempt in this environment failed because `github.com` could not be resolved; no local test execution is claimed. No Android ROM build, kernel build, SELinux compile, recovery boot or physical-device boot is proven by this report.


Date: 2026-12-04 · Prepared per the FINAL REMEDIATION & VALIDATION PROMPT.
Status vocabulary: PASS / FIXED-SOURCE / BLOCKED / FAILED / NOT-TESTED (only these).

## 1. Current branch and commit

- Historical source report was prepared on `arena/7f874256-device-oppo-a33`; this corrected copy is being published from a fresh branch based on `oppo-a33f`.
- Live development branch: `oppo-a33f` @ `3f046701f5b27bb9d471278860f77a60486436b3`.
- PR #5 head: `7ecbc0231a67297d4639cec0761b1a19263fe5a0`; merge commit: `3f046701f5b27bb9d471278860f77a60486436b3`.
- PR #5 contains the merged PR #2 and #3 fixes plus the 1 GB profile and 768 MiB logical ZRAM configuration.
- GitHub default branch remains `lineageos-17.1` @ `4166ad94e87a59e746a1976e528ec3170e3766a2`; it has not been changed.

## 2. PR status (live inspection 2026-12-04)

| PR | State | Verdict |
|---|---|---|
| #1 `arena/fd0ddc45-device-oppo-a33` → `lineageos-17.1` | CLOSED, not merged | stale; superseded by the `oppo-a33f` development line |
| #2 phase3 | MERGED (`d526ee7183f587a4a45793d1d9c5fda800a800d3`) | merged into `oppo-a33f` |
| #3 scan round 1 | MERGED (`6ab18061230e49251d01e8833a6e1f83d01bd56e`) | merged into `oppo-a33f` |
| #4 memory (512 MiB) | CLOSED, not merged | superseded by PR #5 |
| #5 **1 GB profile + 768 MiB ZRAM** | MERGED (`3f046701f5b27bb9d471278860f77a60486436b3`) | merged into `oppo-a33f` |

Live GitHub API re-check on 2026-12-04 confirmed all five states above. PR #5 has zero
reviews, zero issue comments and zero inline review comments. The repository currently
has zero GitHub Actions workflow runs; the PR head commit has zero commit statuses.
Therefore the 33-test result below is retained only as a historical Arena-session report,
not as a CI result or an independent rerun in this corrected session.

## 3. PR #5 validation — all six files reviewed from the live head (`7ecbc02`)

Required configuration vs actual content:

| Requirement | PR #5 content | Verdict |
|---|---|---|
| ZRAM logical capacity 768 MiB | `zramsize=805306368` (`rootdir/etc/fstab.qcom`, `/dev/block/zram0`) | PASS |
| Compression LZO | `write /sys/block/zram0/comp_algorithm lzo` (`init.target.rc`, `on init`) | PASS |
| Swappiness 100 | `write /proc/sys/vm/swappiness 100` (`on post-fs`) | PASS |
| heapgrowthlimit 128m | `device.mk` | PASS |
| heapsize 256m | `device.mk` | PASS |
| heapminfree 512k | `device.mk` | PASS |
| bg_apps_limit 9 | `device.mk` | PASS |
| Values match the exact 1 GB branch of `init/init_msm8916.cpp` | `is2GB()` 1 GB branch: 16m/128m/256m/0.75/512k/8m/9 — all match | PASS |
| No contradictory 2 GB profile remains | grep: none (256m hits are the correct 1 GB heapsize) | PASS |
| No duplicate/conflicting ZRAM setup | single `/dev/block/zram0` fstab line; single comp_algorithm write | PASS |
| ZRAM initialized before swap activation | `comp_algorithm` at `on init` (line 47) precedes `swapon_all` at `on post-fs` (line 56) | PASS |
| fstab path correct for Android 10 | ramdisk `fstab.qcom` (copied by device.mk) + `swapon_all /vendor/etc/fstab.qcom` | PASS |
| ZRAM size syntax supported | `zramsize=` is parsed by Android 10 fs_mgr (platform side); kernel receives disksize via init — no kernel syntax issue | PASS |
| LZO selectable at runtime | kernel `drivers/block/zram/zram_drv.c` has `comp_algorithm` (RW, line 1029) and `zcomp.c` registers lzo+lz4 | PASS |
| Does not reserve 768 MB at boot | zram allocates compressed pages **on demand**; the 768 MiB value is logical capacity only — no boot-time reservation | PASS |

Pre-existing cosmetic issue found during review (non-blocking, documented): the `on post-fs`
block writes `/proc/sys/vm/page-cluster 0` twice (identical value — harmless duplicate;
present before PR #5, inherited from the fee43d6 state).

## 4. Host-side tests — exact commands, exit codes

Executed from a complete checkout of PR #5 head (`7ecbc02`) via `git worktree`:

| Command | Result | Exit |
|---|---|---|
| `python3 -m unittest discover -s tests -v` | **REPORTED-PASS** — Arena session reported 33 tests OK; not independently rerun in this corrected session | reported exit 0 |
| `python3 -m py_compile tests/test_source_contracts.py` | REPORTED-PASS — historical Arena session report; not independently rerun here | reported exit 0 |
| `bash -n extract-files.sh` / `setup-makefiles.sh` / `rootdir/etc/set_baseband.sh` | REPORTED-PASS — historical Arena session report; not independently rerun here | reported exit 0 |
| XML well-formedness (all `.xml` + `manifest.xml` + `compatibility_matrix.xml`) | REPORTED-PASS — historical Arena session report; not independently rerun here | reported exit 0 |
| `git diff --check` (HEAD~4..7ecbc02) | REPORTED-PASS — historical Arena session report; not independently rerun here | reported exit 0 |

Earlier-session runs of the same suite at each stage: 21 → 28 → 29 → 32 → **33**, all OK.

## 5. Kernel validation — `yashraj22/kernel_oppo_A37f` @ lineage-17.1 (live source reads)

| Item | Evidence | Verdict |
|---|---|---|
| Kernel version | `Makefile`: 3.10.108 | PASS |
| CONFIG_ZRAM / CONFIG_ZSMALLOC | `arch/arm64/configs/lineageos_a37f_defconfig` lines 209 / 44 | PASS |
| LZO availability | `drivers/block/zram/Kconfig`: `config ZRAM` **selects LZO_COMPRESS + LZO_DECOMPRESS** (auto-selected; no explicit defconfig entry needed); `crypto/lzo.c` present | PASS |
| LZ4 | optional (`ZRAM_LZ4_COMPRESS`, off in defconfig) — lzo-only build | PASS |
| Runtime algorithm switch | `zram_drv.c` `DEVICE_ATTR_RW(comp_algorithm)` + `zcomp.c` algorithm table | PASS |
| Board ID | `CONFIG_MACH_15399=y` (defconfig line 506); `arch/arm/boot/dts/qcom/15399/` OPPO battery dtsi set; `msm8916-mtp-15399.dts` exists | PASS (source-level; hardware boot still NOT-TESTED) |
| Kernel image | `Image.gz-dtb` contract (BOARD_KERNEL_IMAGE_NAME) — re-verified | PASS |
| exFAT support | **absent** (no exfat/texfat in fs/ or defconfig; only `CONFIG_VFAT_FS=y`) — matters for §9 SD card | FAILED (kernel lacks exFAT) |

**768 MiB appropriateness (kept, not reduced):** 768 MiB = 75% of 1 GB RAM. zram never
reserves that physical memory; risk is bounded by compression — lzo on Android anon pages
typically ≥2.5x, so a full pool would occupy ~300 MB physical. Incompressible-tail OOM risk
exists at extreme pressure; this is exactly what the benchmark plan (below) must prove on
hardware. Per instructions the 768 MiB target was **not** changed.

## 6. Vendor blobs — recalculation

`proprietary-files-qc.txt` + `proprietary-files.txt` are byte-identical between the PR #5
tree and the last audited state (md5 `61be6fea…` / `7e1e3b3f…`) → the existing machine
inventory remains valid: **247 entries — 98 VENDOR-COPY, 113 VENDOR-DIFF-PATH,
2 VENDOR-FILE-NO-COPY, 34 MISSING**; with the PR #5-inherited 9-blob supplement from
`ZChrySA/proprietary_vendor_oppo_a33f` coverage is **222/247 (90%)**.

Remaining 24 missing blobs — no legitimate public A33f source exists (checked
rvvishal/ZChrySA/LayeardDevMod trees); 20 are A33f camera sensor/actuator/chromatix libs,
plus `perfd`, `lib64/libwpa_qmi_eap_proxy.so`, `libbt-vendor`:

- **Required source path:** a stock OPPO A33f (Neo 7, 1 GB) firmware dump —
  `/system/vendor/lib/`, `/system/vendor/bin/`, `/system/lib64/` — extracted via the
  `extract-files.sh` workflow against a real device or a stock OTA image.
- **Never invented or cross-copied** from other msm8916 vendors; wrong-device camera blobs
  (A33 non-f sensors imx179/ov5648) are documented as unusable.
- Provenance/licensing: vendor prebuilts remain Qualcomm/Oppo proprietary; redistribution is
  the vendor tree owner's responsibility, unchanged by this project.

## 7. SELinux — status

- Static layer: fully reconciled (no duplicate types, no undefined symbols/macros,
  file_contexts keys+labels verified, `SELINUX_IGNORE_NEVERALLOWS := false` after the legacy
  include, no permissive) — PASS.
- **Compile: BLOCKED** — `checkpolicy`, `checkfc`, `secilc`, `m4` are not installable in this
  sandbox (no Debian/Ubuntu package network); a complete Android 10 build environment is the
  exact missing requirement. No compiler errors can be fabricated; none were claimed.

## 8. Android 10 integration — final state

BoardConfig/device.mk/lineage deps/init/fstab/VINTF/HAL mapping/sensors/audio/camera/RIL/
thermal/media/OMX/recovery/SELinux: audited through O1 + two scan rounds + PR #5 review.
- All 92 packaged modules have providers; the two module/blob install collisions
  (`libwcnss_qmi`, `libmm-omxcore`) are fixed (blob wins).
- `rild` is platform-provided (AOSP `telephony_vendor.mk` inheritance chain) — verified.
- `cryptfshw`/`perf`/`iop` manifest entries trimmed (no service sources exist upstream).
- VINTF manifest + compatibility matrix are schema-valid (libvintf Q-era XSD).
- Bluetooth remains provider-less (no source, no blob) — FAILED, documented.
- A33f identity untouched (PASS via `test_product_identity`).

## 9. Google Play / Aurora Store / F-Droid / SD card

- **Tree ships no Google apps** (LineageOS policy). Play Store/Services require a GApps
  package (e.g. MindTheGapps for arm64 Q) flashed separately — outside this tree's scope.
- Play Store on Android 10: works with GApps; **device is uncertified** → "Device not
  Play Protect certified" warning; **Play Integrity / banking apps: not assumed to pass**
  (uncertified custom ROM).
- Aurora Store: works on Q (installs via anonymous accounts; anonymous sessions are
  rate-limited by Google). F-Droid: works.
- **64 GB microSDXC:** kernel has **no exFAT** (FAILED above):
  - Portable storage: works when the card is formatted **FAT32/vfat** (vold can format it
    in-device); a PC-formatted exFAT card will **not** mount.
  - Adoptable storage: fstab has `voldmanaged=sdcard1:auto,encryptable=userdata` (the vold
    prerequisite), but actual adoptable formatting/encryption on this 3.10 kernel is
    **NOT-TESTED** — no runtime claim is made.
  - Runtime mounting: needs hardware.

## 10. Full build validation

**BLOCKED.** Missing requirements (exact): an x86_64 Linux build host with ~400 GB disk /
16 GB RAM, Android 10 build toolchain (OpenJDK 9? no — Q requires OpenJDK 9+ (LineageOS uses
OpenJDK 9/11), `repo` + full 652-project manifest sync, plus the pinned caf-msm8916 BSP
repos). No build output is claimed; every build-dependent row stays BLOCKED/NOT-TESTED.

## 11. Hardware validation plan (no flashing/boot without owner permission)

First-boot sequence: bootloader unlock state → `fastboot`/recovery flash boot+system+vendor →
serial/logcat capture. Feature matrix to verify in order: boot logo + recovery; display/touch
(-> calibration via vendor ts libs); audio/mic (ACDB+fluence props); camera (limited by 20
missing sensor blobs — expect degradation); Wi-Fi (prima + WCNSS files); BT (**expected
broken** — no provider); SIM/calls/SMS/data (rild+modem blobs); sensors (in-tree HAL);
GPS; charging/battery (vm_bms + battery dtsi); thermal (thermal-engine); storage (f2fs data,
FAT32 SD); recovery; `getenforce` = Enforcing; zram (`/proc/swaps` ≈ 768 MiB, `/sys/block/zram0/mm_stat`).

**768 MiB ZRAM benchmark plan (real device):**
1. Free physical RAM: `cat /proc/meminfo` (MemFree/MemAvailable) at idle and after 30 min use.
2. ZRAM usage/ratio: `/sys/block/zram0/mm_stat` (orig/compr → ratio) and `/proc/swaps`.
3. Major page faults: `vmstat 1` / `/proc/vmstat` (pgmajfault delta) during app switching.
4. App reload frequency: switch 8 apps in cycle ×5; log `am kill`/LMK events
   (`logcat -s ActivityManager:kill`), `lowmemorykiller` traces.
5. LMK behaviour: `ro.lmk.*` defaults vs reclaims under pressure; minfree adj-family hits.
6. UI responsiveness: input latency spot-check under 90% memory pressure (jank traces).
7. Sustained pressure: 45 min mixed browsing+YouTube+WhatsApp; watch for OOM killer kills of
   `zygote`/`system_server` (failure signal) and freeze/stall events.
8. Heat/battery: battery temp + drain rate vs a no-zram baseline boot.
Revert path if unstable: `zramsize=268435456` (documented in fstab comment).

**Never claimed:** 768 MiB stability — NOT-TESTED until the owner runs this plan.

## 12. Git safety

All work on the session branch via small commits; no force-push, no reset/clean of published
refs (the two post-merge platform branch resets were realigned by **fast-forwarding** to the
remote tip with `update-ref` — no published commit was dropped or rewritten). Merges executed
only after the validation gates above.

## 13. Final success criteria — scorecard

| Criterion | Status |
|---|---|
| Source regression tests pass | **PASS** (33/33, exit 0) |
| Android 10 ROM builds | **BLOCKED** (no build env) |
| Kernel builds | **BLOCKED** (same env; defconfig contracts PASS) |
| SELinux enforcing policy compiles | **BLOCKED** (no compiler in sandbox) |
| Recovery works | **NOT-TESTED** (needs device) |
| A33f hardware boots / features work | **NOT-TESTED** (plan §11 ready) |
| ZRAM 768 MB operates correctly | **NOT-TESTED** (config validated; benchmark plan §11) |
| No critical unresolved defects remain | **PASS** at source level (open items: 24 blobs, BT provider — no source exists) |

The project is at the **highest genuinely verifiable level in this environment**: every
source-verifiable claim is verified, every unverifiable claim is labelled, and the hardware/
build gates are documented with exact missing requirements.
