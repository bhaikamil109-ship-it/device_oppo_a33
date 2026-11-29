# G0 Reconciliation Report — OPPO A33 / LineageOS 17.1

Date: 2026-11-29

## Scope and safety

G0 reconciles the published `phase2/c4-p0-remediation` branch against baseline
`499de3e068becbf53101320b47bf866ee7148789`, and evaluates the reported C6–C10
remediation. The target remains provisionally `A33`. No merge, reset, force-push,
or changes to the original C4 branch were performed.

## Git evidence

- Baseline: `499de3e068becbf53101320b47bf866ee7148789`.
- C4 head: `43998f12659a9589b7136daadaded1a93c9d36b4` (3 commits ahead, 0 behind baseline).
- The reported `phase2/c6-c10-remediation` branch is not present in the repository's
  accessible branch list. Its Freebuff-only commits and exact patch cannot be fetched
  or independently diffed from GitHub.
- This branch: `phase2/g0-verified-fixes`, based on C4 head and 3 follow-up commits.

## C4 changes retained

1. `rootdir/etc/init.target.rc`: `swapon_all` now points to
   `/vendor/etc/fstab.qcom`, matching the installed fstab location.
2. `BoardConfig.mk`: includes the device `sepolicy` directory.
3. `BoardConfig.mk`: removes `androidboot.selinux=permissive` and
   `SELINUX_IGNORE_NEVERALLOWS := true`. These security changes are retained;
   successful enforcing-policy compilation is still unverified.

## C6–C10 reconciliation

### C6 — Board ID / DTB selection

- Kernel defconfig contains `CONFIG_MACH_15399=y`.
- Device configuration uses `TARGET_CUSTOM_DTBTOOL := dtbToolOppo` and a separated DTB.
- The reported Freebuff result says DTB packing found four entries, but the actual
  Freebuff patch and a phone bootloader board-ID reading are unavailable here.
- No speculative board-ID or product-identity change was made.
- Status: source evidence partially checked; hardware match pending.

### C7 — SELinux policy

- C4's policy-directory inclusion and removal of permissive/neverallow bypasses are retained.
- Existing policy files include device-specific rules and contexts, but there is no
  successful Android 10 SELinux policy build log in the available evidence.
- The supplied remediation report described missing policy domains/object types.
  Because the actual Freebuff patch and build output are unavailable, inventing
  allow rules or restoring permissive mode would be unsafe.
- Status: unresolved build-validation blocker; enforcing readiness is not claimed.

### C8 — fstab, ZRAM, Zswap and KSM

- C4 already fixed the fstab path; it is not duplicated.
- Kernel defconfig has `CONFIG_ZRAM=y`; kernel ZRAM Kconfig selects LZO support.
- Defconfig does not enable Zswap or KSM.
- `init.target.rc` now selects LZO and no longer writes unsupported Zswap or KSM
  sysfs parameters.
- Status: source-level fix applied; runtime swap activation still needs device testing.

### C9 — A33 / A33f vendor gate

- Product makefile declares `PRODUCT_DEVICE := A33`, but also contains
  `TARGET_OTA_ASSERT_DEVICE := A33f`, `TARGET_DEVICE="A33f"`, and an A33f fingerprint.
- `BoardConfig.mk` includes `vendor/oppo/A33f/BoardConfigVendor.mk`.
- `device.mk` inherits `vendor/oppo/A33f/A33f-vendor.mk`; the vendor repository's
  generated `A33f/Android.mk` gates modules on `TARGET_DEVICE=A33f`.
- This is a real identity/vendor integration inconsistency. Changing the product to
  A33f without hardware proof is not accepted. Vendor makefile compatibility needs a
  deliberate, separately validated change.
- Status: unresolved; A33 remains provisional.

### C10 — Sensors HAL and WCNSS config

- `device.mk` packages `sensors.msm8916`; `_hals.conf` previously named
  `sensors.a6000.so`. The config now names `sensors.msm8916.so`.
- `device.mk` already copies `WCNSS_qcom_cfg.ini` into the vendor firmware path.
  The duplicate `Android.mk` symlink rule targeting `/data/vendor/wifi/` was removed.
- Status: source-level corrections applied; runtime HAL/Wi-Fi testing pending.

## Changes on this branch

- `e28932e`: Fix sensors HAL module name for MSM8916.
- `8b23cd4`: Remove conflicting WCNSS config symlink rule.
- `82b4234`: Use supported ZRAM LZO and drop unavailable Zswap/KSM tunables.

## Merge decision

Do not merge the unavailable C6–C10 branch or claim a clean merge. C4 is fully
preserved as the base of this reconciliation branch. The three independently
verified source corrections are isolated here. C6 hardware match, C7 SELinux
compilation, and C9 vendor integration remain explicit blockers. Full ROM build,
kernel build, and device boot tests have not been run.

## G0 exit criteria

- [x] Confirm baseline and published C4 branch ancestry.
- [x] Inspect exact C4 diffs and preserve its non-conflicting changes.
- [x] Verify and apply supported C8/C10 source corrections.
- [x] Record C6/C7/C9 risks without speculative identity or policy changes.
- [x] Keep original branches and history untouched.
- [ ] Recover and inspect the actual C6–C10 branch diff (branch is not published).
- [ ] Validate SELinux policy with a real Android 10 build.
- [ ] Validate board ID / DTB and vendor integration on target hardware.

**G0 result:** reconciliation work that can be performed from published Git evidence
is complete and documented. G0 cannot honestly be marked 100% end-to-end until the
unpublished C6–C10 patch is recoverable and the listed build/hardware checks are run.
