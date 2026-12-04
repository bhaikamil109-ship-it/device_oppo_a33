# OPPO A33f — LineageOS 17.1 / Android 10

The confirmed **project target is OPPO A33f**. This does not establish that
other A33/A33fw/A33m variants, the selected A37f kernel, or the selected vendor
blobs are hardware-compatible. No successful ROM build or physical-device boot
has been verified in this session. Do not flash this source as a validated ROM.

## Android source checkout layout

This repository must be checked out at **`device/oppo/A33f`** inside a full
LineageOS 17.1 source tree. Android 10 discovers `BoardConfig.mk` by
`PRODUCT_DEVICE` (`A33f`); leaving this checkout at `device/oppo/A33` will not
match that discovery rule. Update any external local-manifest project path to
`device/oppo/A33f`, and remove the obsolete duplicate checkout from that build
workspace through your normal manifest workflow. Do not keep two copies of this
device tree in one Android source workspace.

The existing build alias remains **`lineage_A33-userdebug`**, registered in
`AndroidProducts.mk`; it is not a claim that generic A33 hardware is supported.
The source-level `PRODUCT_DEVICE`, `PRODUCT_MODEL`, OTA assertion, local module
gate and selected vendor module gate are now aligned on `A33f`.

Dependencies are declared in `lineage.dependencies`. The kernel is selected from
`yashraj22/kernel_oppo_A37f:lineage-17.1`, and vendor sources from
`rvvishal/OPPO_A33f_VENDOR_LOS17.1:lineage-17.1`. These are source selections,
**not independently verified A33f hardware provenance**.

## Current memory profile

The current remediation branch uses the owner-confirmed 1 GB Dalvik profile and
768 MiB logical ZRAM capacity. This is source configuration only; it is not
evidence of runtime stability. See [the 768 MiB memory-profile report](docs/ZRAM_768MB_PROFILE.md).

## Validation

Host-only source regression checks (Python 3, GNU Make, Bash and find):

```sh
python3 -m unittest discover -s tests -v
git diff --check
```

These checks do **not** compile Android, kernel, HALs or SELinux policy, validate
VINTF schemas, or prove runtime functionality.

See [the current evidence report](docs/A33F_REMEDIATION_2026-12-02.md) for the
identity mapping, source findings, test evidence and remaining blockers. See
[the phase3 full-source audit](docs/PHASE3_AUDIT_2026-12-02.md) for the latest
session: first-stage-mount fstab fix, Image.gz-dtb kernel/DTB contract, sensors
HAL service, vendor blob coverage analysis and remaining blockers. See the
[branch consolidation report](docs/CONSOLIDATION_OPPO_A33F_2026-12-02.md) for the
branch-by-branch reconciliation and publication history. `G0_RECONCILIATION.md` is preserved historical
evidence; its provisional A33 target is superseded by the confirmed A33f target.
`C7_SEPOLICY_AUDIT.md` describes the inherited policy work and pending validation.

The O1 re-audit (2026-12-02) lives in [docs/audit/](docs/audit/): the
[master reconciliation audit](docs/audit/O1_MASTER_RECONCILIATION_AUDIT.md)
(Ancestry reproduction, PR #2 fix verification, libinit_msm8916 table, HAL provider
chain resolution), the [defect register](docs/audit/O1_DEFECT_REGISTER.md), the
[validation matrix](docs/audit/O1_VALIDATION_MATRIX.md), the
[vendor blob audit](docs/audit/O1_VENDOR_BLOB_AUDIT.md) with
[machine-readable inventory CSV](docs/audit/vendor_blob_inventory.csv) and
[missing list](docs/audit/vendor_blob_missing.txt), the
[board/boot audit](docs/audit/O1_BOARD_BOOT_AUDIT.md) and the
[SELinux audit](docs/audit/O1_SELINUX_AUDIT.md).
