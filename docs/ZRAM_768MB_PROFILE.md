# OPPO A33f — 768 MiB ZRAM / 1 GiB RAM profile

Date: 2026-12-04  
Target: OPPO A33f, owner-confirmed 1 GB RAM / 16 GB storage  
Branch: `fix/a33f-zram-768mb-profile` (isolated from `oppo-a33f`)

## Corrections applied

| Area | Previous live branch value | Remediation branch value |
|---|---:|---:|
| ZRAM logical capacity | 268435456 bytes (256 MiB) | 805306368 bytes (768 MiB) |
| VM swappiness | 35 | 100 |
| Dalvik heap growth limit | 256 MiB | 128 MiB |
| Dalvik heap maximum | 512 MiB | 256 MiB |
| Dalvik heap minimum free | 2 MiB | 512 KiB |
| QTI background app limit | 17 | 9 |

The 1 GiB Dalvik values are copied from the existing
`init/init_msm8916.cpp` `is2GB() ? ... : ...` 1 GB branch. Android 10 init
does not call `vendor_load_properties()` in this integration, so the values
must be set statically in `device.mk`. The retained values are heapstartsize
16 MiB, heaptargetutilization 0.75, heapmaxfree 8 MiB.

## ZRAM and kernel evidence

- `rootdir/etc/fstab.qcom` now sets `zramsize=805306368` for `/dev/block/zram0`.
- `rootdir/etc/init.target.rc` selects LZO and sets `vm.swappiness=100`.
- The selected kernel's `arch/arm/configs/lineageos_a37f_defconfig` contains
  `CONFIG_ZRAM=y` and `CONFIG_ZSMALLOC=y`.
- The selected kernel's `drivers/block/zram/Kconfig` makes ZRAM select
  `LZO_COMPRESS` and `LZO_DECOMPRESS`.
- The selected kernel's `drivers/block/zram/zram_drv.c` sets its default
  compressor to `lzo`.

The 768 MiB figure is the ZRAM block device's **logical swap capacity**, not
768 MiB of extra physical RAM and not a fixed 768 MiB boot-time reservation.
Compressed pages consume physical RAM as they are written, plus allocator and
metadata overhead. A larger logical limit can still increase memory pressure
on a 1 GiB handset under sustained load. This value is the requested tuning
target and must be stress-tested on the actual handset; it is not asserted to
be optimal or stable yet.

## PR #4 reconciliation

The live PR #4 was still open and described a 512 MiB ZRAM proposal. It had no
submitted reviews and no associated pull-request workflow run in the inspected
state. Its 512 MiB value was not present on `oppo-a33f`; that branch still
had 256 MiB. This isolated branch supersedes the earlier 512 MiB proposal with
the requested 768 MiB source setting. PR #4 was not merged or modified.

## Verification status

- `FIXED-SOURCE`: fstab ZRAM capacity set to 768 MiB.
- `FIXED-SOURCE`: init selects LZO and swappiness 100.
- `FIXED-SOURCE`: Dalvik/background-app properties now match the source's
  1 GiB branch.
- `FIXED-SOURCE`: regression tests updated to check the 1 GiB profile and
  768 MiB ZRAM contract.
- `NOT-TESTED`: Python host regression suite was not executed in this
  GitHub-only edit session.
- `BLOCKED`: full Android/ROM build, kernel build and SELinux compilation.
- `NOT-TESTED`: physical boot, actual ZRAM activation, memory pressure,
  application retention, thermal behaviour and sustained stability.

No flash or boot operation was performed. Do not treat this branch as a
validated or flash-ready ROM.