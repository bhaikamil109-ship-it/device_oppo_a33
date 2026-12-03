# O1 Board / Boot / Kernel Integration Audit — device_oppo_a33 (2026-12-02)

Scope: everything verifiable from source in the sandbox. Anything needing a real `boot.img`,
a device, or an Android build is BLOCKED and marked as such.

## Board facts (source, current values)

| Item | Value | Source |
|---|---|---|
| `TARGET_BOARD_PLATFORM` | `msm8916` | BoardConfig.mk:20 |
| Kernel cmdline | `console=ttyHSL0,115200,n8 androidboot.console=ttyHSL0 androidboot.hardware=qcom msm_rtb.filter=0x237 ehci-hcd.park=3 androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 earlyprintk ramoops.mem_address=0x9ff00000 ramoops.mem_size=0x400000 ramoops.record_size=0x40000` | BoardConfig.mk:39 |
| `BOARD_KERNEL_BASE` | `0x80000000` | BoardConfig.mk:40 |
| `BOARD_KERNEL_TAGS_OFFSET` | `0x00000100` | BoardConfig.mk:41 |
| `BOARD_KERNEL_PAGESIZE` | `2048` | BoardConfig.mk:43 |
| `BOARD_KERNEL_OFFSET` | `0x00008000` | BoardConfig.mk:44 |
| `BOARD_KERNEL_IMAGE_NAME` | `Image.gz-dtb` | BoardConfig.mk:51 |
| `TARGET_KERNEL_SOURCE` | `kernel/oppo/msm8939` | BoardConfig.mk:52 (matches `lineage.dependencies` target path) |
| `TARGET_KERNEL_ARCH` | `arm64` | BoardConfig.mk:53 |
| `TARGET_KERNEL_CONFIG` | `lineageos_a37f_defconfig` | BoardConfig.mk:54 |
| SAR | non-SAR (no `BOARD_BUILD_SYSTEM_ROOT_IMAGE`) | BoardConfig.mk (absent) |

The `7824900.sdhci` boot device and `soc.0` sysfs prefixes in fstab/sepolicy are the msm8916
SDHC addresses — consistent with `TARGET_BOARD_PLATFORM := msm8916`.

## Kernel integration contract

- `vendor/lineage build/tasks/kernel.mk` (lineage-17.1, 455 lines) hard-requires
  `BOARD_KERNEL_IMAGE_NAME` (`$(error)` otherwise) and builds
  `arch/$(KERNEL_ARCH)/boot/$(BOARD_KERNEL_IMAGE_NAME)`; `CONFIG_OF=y` appends dtbs;
  `=m` modules auto-`modules_install` — and `lineageos_a37f_defconfig` leaves `CONFIG_MODULES`
  unset, so no module step runs. **Source-level PASS** (re-read this session).
- The historical kernel evidence (MACH 15399 "A37f board", `drivers/platform/oppo/Kconfig`,
  built `Image.gz-dtb` from `yashraj22/kernel_oppo_A37f`) was reproduced in an earlier session
  and recorded in the C7/G0 documents; the kernel tarball is no longer present in the sandbox,
  so those claims carry `REPORTED-PASS`, not a fresh PASS.

## DTB / dtbTool

- Android 10 (17.1) has no `BOARD_KERNEL_SEPARATED_DT`/dtbTool build path; the tree no longer
  references one (phase-3 removal re-verified). `dtbToolOppo` exists in-tree but nothing
  packages it.
- DTB content correctness for the A33f panel/board: **BLOCKED** — requires the kernel build or
  a real `boot.img`.

## Boot-image offsets — open hardware question

- Earlier session work flagged a discrepancy between this tree's offsets
  (`TAGS_OFFSET 0x100`, `KERNEL_OFFSET 0x8000`) and values quoted for the stock A37f-derived
  boot image (`0x01E00000`/`0x02000000`). Re-verification requires unpacking the actual A33f
  `boot.img`, which is not available in the sandbox: **BLOCKED**.
- No offset change was made: inventing different offsets without the real image would violate
  the no-invented-evidence rule.

## Init / fstab audit (re-verification)

- `fstab.qcom`: `/system` carries `wait,first_stage_mount`; `/data`/`/cache` have f2fs-then-ext4
  dual lines; `zramsize=268435456`; sdcard1 host path `/devices/soc.0/7864900.sdhci/mmc_host*`.
  Contract test `test_fstab_first_stage_mount_contract` PASS.
- Ramdisk copy `$(TARGET_COPY_OUT_RAMDISK)/fstab.qcom` present (phase-3 fix re-verified).
- rc files (`init.target.rc`, `init.qcom.rc`, `init.qcom.power.rc`, `init.qcom.ssr.rc`,
  `init.qcom.usb.rc`, `init.recovery.qcom.rc`, `ueventd.qcom.rc`) packaged; `set_baseband`
  service execs the labeled script directly (no `/vendor/bin/sh`); `thermal-engine` service
  present; ueventd deduplicated (phase-3 fixes, all re-verified via tests).

## Blocked items (explicit)

| Item | Why blocked |
|---|---|
| Kernel build (`Image.gz-dtb` reproduction) | no Android build environment |
| `boot.img` unpack / offsets verification | real A33f boot image not available |
| DTB content inspection | same as above |
| Board-ID probe (15399) re-verification | kernel tarball absent; earlier evidence REPORTED-PASS |
| Boot, sensor/camera/BT function on hardware | no device |
