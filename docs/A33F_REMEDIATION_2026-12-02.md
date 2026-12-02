# OPPO A33f remediation evidence — 2026-12-02

## Scope and outcome

Confirmed project target: **OPPO A33f, LineageOS 17.1 / Android 10**.
The commercial identity is supplied by the project handover; it is not a physical
hardware reading. Internal build identity is now aligned with the selected vendor
module gate. Board ID, stock fingerprint provenance and blob compatibility remain
unverified. No generic A33/A33fw/A33m compatibility is asserted.

Actual implementation was performed, not only a plan: inherited published
remediations, corrected product/checkout/module-gate configuration, removed
three dangling policy rules, deduplicated configuration, added host regression
tests and corrected documentation. **No flashable ROM has been built.**

Statuses used below: PASS = exact check executed successfully; FIXED-SOURCE =
source correction without complete build/runtime proof; BLOCKED = missing required
environment/evidence; FAILED = actual check returned failure; NOT-TESTED = not run.
There is no invented overall score or completion percentage.

## 1. Live repository reconstruction — PASS (inspection only)

Executed on the existing session branch `arena/fd0ddc45-device-oppo-a33`:

```sh
git status --short
git branch --show-current
git rev-parse HEAD
git rev-parse --is-shallow-repository
git fetch origin --prune
gh repo view --json nameWithOwner,defaultBranchRef
git ls-remote --heads origin
git fetch --unshallow origin '+refs/heads/*:refs/remotes/origin/*'
git log --all --oneline --decorate -45
```

Initial working tree was clean; initial HEAD was `4166ad94e87a59e746a1976e528ec3170e3766a2`.
The clone initially was shallow (`true`); after fetching it reports `false`.
The configured fetch refspec originally exposed only default/session branches;
explicitly fetching all remote heads recovered the historical remediation work.
GitHub reports default branch **`lineageos-17.1`**, still at `4166ad9`.

Remote heads at inspection (full SHAs also saved in
[`validation/2026-12-02-repository-state.json`](validation/2026-12-02-repository-state.json)):

| Branch | HEAD | Relationship to selected C7 baseline |
|---|---|---|
| lineageos-17.1 | 4166ad94e87a59e746a1976e528ec3170e3766a2 | ancestor |
| phase1/source-cleanup | 499de3e068becbf53101320b47bf866ee7148789 | ancestor, C7 ahead 33 commits |
| phase2/c4-p0-remediation | 43998f12659a9589b7136daadaded1a93c9d36b4 | ancestor, C7 ahead 30 |
| phase2/c7-selinux-audit | 2b9b69346b9aa71be06a0acd74dab57599cf2e38 | ancestor, C7 ahead 25 |
| phase2/c7-sepolicy-integration | ce37015e51f0aa679670d81449c042f1925b9b09 | selected source baseline |
| phase2/g0-verified-fixes | f96d658ddea22e7d938ecec3641c7adde3bdf23a | diverged; C7 ahead 26, G0 ahead 1 |

`git merge-base` for C7/G0 returned `021297c7850fd895c0b6cf1f41f29301bf7eb9f2`.
The G0-only commit `f96d658` adds an older C7 audit; the more recent integration
branch already has a revised audit. Its source fixes are inherited through their
common ancestry. The historical `phase2/c6-c10-remediation` branch was not in the
live remote head list; its existence/content is not asserted.

After checking ancestry, ran:

```sh
git merge-base --is-ancestor HEAD origin/phase2/c7-sepolicy-integration
git merge --ff-only origin/phase2/c7-sepolicy-integration
```

Actual output: `Updating 4166ad9..ce37015`, `Fast-forward`. Only the existing
session branch advanced. No new local branch, reset, force-push, PR, remote
branch modification or push was performed. The default branch remains unchanged.
The selected baseline is the latest inspected published integration source, **not
a build-verified baseline**.

Inherited corrections include vendor extraction paths/dependencies, enforcing
configuration, neverallow override after the Qualcomm include, vendor fstab swap
path, LZO selection, sensor module naming, duplicate WCNSS symlink removal,
legacy Qualcomm policy wiring, duplicate temporary policy removal and DT2W
cleanup. They remain source corrections unless a particular host check is listed.

## 2. Identity mapping and build layout

| Configuration field | Original baseline value | Current / expected A33f value | Evidence and dependent files | Compatibility risk / action / status |
|---|---|---|---|---|
| Commercial model | provisional A33 in old docs | confirmed OPPO A33f | supplied handover; README | no physical verification; project scope recorded |
| PRODUCT_MODEL | A33 | A33f | `lineage_A33.mk`; confirmed project scope | FIXED-SOURCE; build property not runtime-read |
| PRODUCT_DEVICE / derived TARGET_DEVICE | A33 | A33f | selected vendor `A33f/Android.mk` requires A33f; OTA/device override already A33f | FIXED-SOURCE; not proof of stock codename |
| Local Android.mk module gate | A33 | A33f only | vendor gate and product key; root `Android.mk` | FIXED-SOURCE; GNU Make gate fixture PASS for A33f, excluded A33/A33fw |
| Device checkout / PLATFORM_PATH | device/oppo/A33 | device/oppo/A33f | Android 10 `core/board_config.mk` searches `*/$(TARGET_DEVICE)/BoardConfig.mk`; `BoardConfig.mk`, `lineage_A33.mk` | FIXED-SOURCE; external local manifest must use new path |
| PRODUCT_NAME / lunch | lineage_A33 / lineage_A33-userdebug | retained build alias | `AndroidProducts.mk`, `lineage_A33.mk` | not hardware identity; no unnecessary product-file rename |
| OTA assertion | A33f | retained A33f only | `lineage_A33.mk` | no variants added; real recovery/device identity BLOCKED |
| Build prop TARGET_DEVICE override | A33f | retained | `PRODUCT_BUILD_PROP_OVERRIDES` | source consistency only |
| Vendor include / extraction key | vendor/oppo/A33f / DEVICE=A33f | retained | `device.mk`, `BoardConfig.mk`, extraction scripts; vendor tree | source paths PASS; binary compatibility BLOCKED |
| Stock fingerprint | OPPO/A33fw/A33f:5.1.1/LMY47V/1519717163:user/release-keys | unknown genuine stock value; retained, not certified | `lineage_A33.mk` | stock property dump required; no speculative replacement |
| Private build description | msm8916_64-user 5.1.1 LMY47V eng.root.20190711.032745 release-keys | unknown verified stock value; retained | `lineage_A33.mk` | fingerprint/description provenance BLOCKED |
| Kernel source/config | msm8939 path / lineageos_a37f_defconfig | compatibility unknown; retained | selected A37f kernel | source selection does not prove A33f compatibility |
| Kernel board ID | selected DTS `<8 0 15399>` | actual handset ID unknown | `msm8916-mtp-15399.dts` | BLOCKED on physical/stock boot evidence |
| HAL identifiers | a6000 light service, msm8916 power/sensors | retain actual implementation names | local BP/MK/RC and packaging | light name is functional, not cosmetic; no blind rename |

**Required build layout:** put this repository at `device/oppo/A33f` in the
Android source workspace, with the vendor dependency at `vendor/oppo` (containing
`A33f/`) and kernel dependency at `kernel/oppo/msm8939`. The current Arena checkout
root was not moved or renamed. External manifests are outside this repository;
none was silently edited. Do not keep duplicate A33/A33f device-tree checkouts.
Do not manually set `TARGET_DEVICE_DIR`: Android 10 explicitly restricts this.

## 3. Source findings and exact changes

Every source finding below refers to the inspected `ce37015` baseline unless
otherwise specified. Diffs are preserved by the listed local commits:

```sh
git show 815282856a766823cdcd2bb6556319c4f5a84af9
git show b57bd98464e82ecb626cff9a24f5c16f97b4e00e
git show 307b83b35baf60096f393a639408ff8dfa34ecc3
```

### A33F-01 — High — product/vendor module gate mismatch — FIXED-SOURCE

- Files: `lineage_A33.mk`, `Android.mk`, `BoardConfig.mk`.
- Original: product/device gate A33 while selected vendor modules require A33f;
  product model A33; hard-coded checkout references still A33.
- Root cause: separate product/vendor identity changes were not reconciled.
- Diff/fix: PRODUCT_DEVICE and PRODUCT_MODEL become A33f; local gate becomes
  A33f; PLATFORM_PATH and product inheritance reference `device/oppo/A33f`.
  Existing lunch alias and unverified fingerprint are retained.
- Evidence: vendor source `cbfaa5c825da93e08c76426c4ae1780fd6e19229`,
  `A33f/Android.mk: ifeq ($(TARGET_DEVICE),A33f)`; Android build source
  `71a47798ac090b81c6b7db0b5c470f1fa3e604cd`, `core/board_config.mk` search rule.
- Test: `python3 -m unittest discover -s tests -v`; product, gate and simulated
  checkout discovery checks PASS. Before correction product emitted
  `A33|A33|lineage_A33|A33f`; after: `A33f|A33f|lineage_A33|A33f`.
- Git commit: `815282856a766823cdcd2bb6556319c4f5a84af9`.
- Remaining risk: full Android product discovery/build and physical codename
  evidence absent; external checkout layout must be updated as documented.

### A33F-02 — High — dangling deleted SELinux type — FIXED-SOURCE

- Files: `sepolicy/system_server.te`, `sepolicy/vold.te`.
- Original: two system_server rules and one vold rule reference `proc_touchpanel`.
- Root cause: `0d1a231` removed its only local type declaration but missed these
  three consumers. Earlier DT2W init/context/power rules were already removed.
- Evidence: `git show 0d1a231`; recursive text inspection of local policy plus
  the complete fetched Qualcomm and platform policy snapshots found only these
  three remaining references, and no declaration in those dependency snapshots.
- Diff/fix: delete the three obsolete allow rules; no substitute type, permissive
  domain or new permissions added.
- Test: removed-type regression FAILED before, PASS after. Complete policy
  compiler diagnostic is not claimed: the compiler was not available.
- Git commit: `b57bd98464e82ecb626cff9a24f5c16f97b4e00e`.
- Remaining risk: other policy symbol/neverallow issues may remain; full policy
  input set includes more than the inspected snapshots. Compile on Android 10.

### A33F-03 — Low — identical duplicate configuration — FIXED-SOURCE

- Files: `device.mk`, `BoardConfig.mk`.
- Original: five duplicated property keys (not four):
  `persist.hwc.mdpcomp.enable=true`, `persist.hwc.ptor.enable=true`,
  `persist.data.qmi.adb_logmask=0`, `persist.radio.apm_sim_not_pwdn=1`,
  `ro.telephony.call_ring.multiple=false`; two identical sound-monitor assignments.
- Root cause: repeated makefile configuration blocks.
- Diff/fix: retain the first identical property assignment; remove repeated
  `AUDIO_FEATURE_ENABLED_SND_MONITOR := true`.
- Test: GNU Make evaluation of baseline and current `device.mk` property lists
  returned **97 -> 92 entries; all 92 unique key/value pairs unchanged**. Duplicate
  property and single sound-monitor regression checks now PASS.
- Git commits: `307b83b35baf60096f393a639408ff8dfa34ecc3` (properties),
  `815282856a766823cdcd2bb6556319c4f5a84af9` (one redundant audio assignment).
- Remaining risk: equality check covers local lists, not the effective full-ROM
  property aggregation across all dependencies.

### A33F-04 — Medium — stale/current-status documentation — FIXED-SOURCE

- Files: `README.md`, `C7_SEPOLICY_AUDIT.md`; historical `G0_RECONCILIATION.md`
  preserved unchanged.
- Original: README treated variants interchangeably with unverified spec table;
  C7 section 3 claimed removed `sepolicy_tmp` files still existed; C7 referenced
  generic A33 hardware. G0's provisional A33 scope was historical.
- Root cause: follow-up source changes and target correction outpaced reports.
- Fix/diff: README states confirmed A33f scope, checkout prerequisite and build
  limitations; C7 records removed temporary files, dangling-type cleanup and
  A33f-only hardware validation. Current report supersedes provisional identity,
  without erasing the historical G0 audit.
- Test: `git diff --check`; test suite confirms the temporary directory is absent.
- Git commit: documentation/test commit containing this report (see `git log -1`).
- Remaining risk: old historical claims remain historical, not current proof.

## 4. External dependency and kernel evidence

Live GitHub API commit/tree queries were run, and the following snapshots recorded:

| Source | Commit inspected | Inspection extent |
|---|---|---|
| rvvishal/OPPO_A33f_VENDOR_LOS17.1 | cbfaa5c825da93e08c76426c4ae1780fd6e19229 | untruncated recursive tree (527 entries), three generated makefiles |
| yashraj22/kernel_oppo_A37f | 82343f085d2ec38ff98b0b6d64b04f066fba6050 | untruncated recursive tree (49,972 entries), selected config/build/DTS/ZRAM files only |
| LineageOS/android_device_qcom_sepolicy | 22b912cbdddc152f56368d75f508e95bc0967ea6 | complete policy archive and sepolicy.mk |
| LineageOS/android_system_sepolicy | see saved repository-state JSON | complete policy archive |
| LineageOS/android_build | 71a47798ac090b81c6b7db0b5c470f1fa3e604cd | board_config.mk and envsetup.mk |

Reproduce API source retrieval without credentials in files/chat:

```sh
gh api 'repos/rvvishal/OPPO_A33f_VENDOR_LOS17.1/contents/A33f/Android.mk?ref=cbfaa5c825da93e08c76426c4ae1780fd6e19229' --jq .content | base64 -d
gh api 'repos/yashraj22/kernel_oppo_A37f/contents/arch/arm64/configs/lineageos_a37f_defconfig?ref=82343f085d2ec38ff98b0b6d64b04f066fba6050' --jq .content | base64 -d
gh api 'repos/LineageOS/android_build/contents/core/board_config.mk?ref=71a47798ac090b81c6b7db0b5c470f1fa3e604cd' --jq .content | base64 -d
```

- Vendor copy-source existence check: **492 referenced copy sources, 0 absent**
  from the pinned Git tree. This is metadata/path verification, not binary loading,
  ABI validation, licensing/provenance validation or hardware compatibility.
- BoardConfig selects 32-bit ARM userspace (`arm`, armv8-a/cortex-a53 ABI settings)
  with an ARM64 kernel and 64-bit binder. Kernel config contains
  `CONFIG_ARCH_MSM8916=y`, `CONFIG_MACH_15399=y`, `CONFIG_ZRAM=y`, binder device
  names and `CONFIG_SECURITY_SELINUX=y`. No cross-build was performed.
- Inspected `arch/arm/boot/dts/qcom/msm8916-mtp-15399.dts` includes the base MTP,
  memory and `15399/msm8916-mtp-15399.dtsi`; board ID is `<8 0 15399>`.
  The ARM DTS makefile lists the 15399 DTB inside a
  `CONFIG_MACH_OPPO_MSM8939` conditional. Complete effective defconfig/Kconfig
  resolution, ARM64 DTS include chain, all driver paths and handset board match
  remain NOT-TESTED/BLOCKED. An untruncated tree listing is not a complete kernel
  source audit.
- ZRAM Kconfig selects LZO compression/decompression. Local fstab/init LZO/swap
  contracts PASS; kernel build and runtime swap activation remain BLOCKED.
- Qualcomm legacy `sepolicy.mk` enables neverallow bypass for userdebug/eng;
  the inherited device override remains **false after that include**. Fixture
  GNU Make evaluation PASS for user, userdebug and eng. This is not policy compile
  or Android Kati validation.
- Host tool compile executed:
  `gcc -Wall -O2 dtbtool/dtbtool.c -o /tmp/a33f-evidence/dtbToolOppo` — PASS, exit 0.
  Invoking `--help` printed usage but exited 255 (FAILED exit-status check); no
  behavior change was made to this historical CLI. **No real DTB was compiled or
  packed**, and no previous successful packaging was relabelled as a new result.

External source archives and compiler output were temporary inspection artifacts,
not committed blobs or an Android checkout. Saved pins and commands permit
retrieval again; no large artifacts were added to Git.

## 5. HAL/init and repository static checks

- 290 tracked files in inherited baseline. Relevant product/build/policy/init,
  module definitions, HAL config and historical documentation were inspected;
  all 40 tracked XML files were syntax-parsed, and local product copy sources
  checked. This is **not** a claim of exhaustive semantic review of every file.
- `sensors/Android.mk` builds vendor `sensors.$(TARGET_BOARD_PLATFORM)` under `hw`;
  product packages `sensors.msm8916`; `_hals.conf` agrees. PASS source contract;
  HAL loading and sensor calibration NOT-TESTED.
- Light BP module, init RC executable and product package agree on
  `android.hardware.light@2.0-service.a6000`. Identifier retained intentionally.
  Service class/user/group inspected in local RC; runtime functionality NOT-TESTED.
- Power module is `power.msm8916`; the a6000 power executable file-context entry
  has no corresponding local service implementation in the inspected definitions.
  It is a remaining stale-label lead, not evidence that the service exists. No
  speculative service rename or new allow rule was introduced.
- Fstab installation (`rootdir/Android.mk`) and `swapon_all /vendor/etc/fstab.qcom`
  agree. ZRAM uses LZO; unsupported Zswap/KSM writes remain removed.
- XML parsing does not validate VINTF contracts, HAL versions, permissions,
  service executables, vendor shared-library dependencies or schema correctness.
- Full per-service linkage/domain/lifecycle verification and binary ABI audit
  for audio, camera, GNSS, RIL, USB, thermal and other hardware remain NOT-TESTED.
  Broad historical app/system policy permissions also require compiler/security
  review; passing the source tests does not approve those rules.

## 6. Executed validation and logs

```sh
python3 -m unittest discover -s tests -v
git diff --check
gcc -Wall -O2 dtbtool/dtbtool.c -o /tmp/a33f-evidence/dtbToolOppo
```

| Exact check | Status / actual output |
|---|---|
| Before-fix source regression run | FAILED, `Ran 12 tests`, `FAILED (failures=6)` (two gate subtest failures) |
| After-fix source regression run, including new checkout test | PASS, `Ran 13 tests`, `OK` |
| GNU Make local property-map comparison | PASS, 97 -> 92 entries, 92 unique values unchanged |
| XML syntax (40 tracked XML files) | PASS, no parse errors |
| Local product copy sources | PASS, no missing source reported |
| Vendor tree copy references | PASS, 492 references, 0 missing |
| Neverallow include-order fixture | PASS, false for all three build variants |
| Diff whitespace check | PASS, exit 0, no diagnostics |
| Host DTB tool compilation | PASS, exit 0 |
| DTB tool help exit check | FAILED, usage displayed but exit 255 |

Committed source-test logs:
- [`validation/2026-12-02-before-fixes.txt`](validation/2026-12-02-before-fixes.txt)
- [`validation/2026-12-02-source-tests.txt`](validation/2026-12-02-source-tests.txt)

The tests are explicitly **host-only source contracts**: GNU Make stubs/fixtures
are not Android's full product inheritance, Kati, Soong or SELinux compiler.
No result in this section establishes ROM bootability.

## 7. Blockers, progress by workstream and next execution

| Workstream | Status | Exact outstanding requirement |
|---|---|---|
| Repository reconstruction | PASS for published refs/ancestry | historical unpublished work cannot be recovered from listed refs |
| Source remediation | FIXED-SOURCE | continue full build-driven audit; fixes are not exhaustive |
| Product identity | FIXED-SOURCE | external manifest path; stock property/recovery identity evidence |
| Vendor integration | FIXED-SOURCE for gate alignment | binary ABI/provenance, full build and device tests |
| Kernel configuration | BLOCKED for effective config/build | full kernel checkout and compatible cross-toolchain |
| DTB compatibility | BLOCKED | real DTB generation/packing; bootloader/stock DTB board evidence |
| SELinux source integration | FIXED-SOURCE | additional policy issues may remain |
| SELinux compilation / neverallow | BLOCKED | complete Android 10 policy inputs/build tools |
| Full ROM compilation | BLOCKED | complete LineageOS source/build workspace and dependencies |
| Hardware boot | BLOCKED | confirmed handset, stock backup/recovery plan, explicit authorization |
| Runtime functionality | BLOCKED | built ROM, authorized handset tests and captured logs |
| Stability | NOT-TESTED | sustained runtime testing after basic boot/functionality |

`build/envsetup.sh`, `.repo`, kernel/vendor checkouts and Android prebuilts are not
present in this standalone repository workspace. `repo`, `adb`, `checkpolicy`,
`secilc`, and `aarch64-linux-gnu-gcc` were not found on PATH; GNU Make and host GCC
are available. Proprietary binaries are not locally synced. No physical handset
was connected or tested. Therefore a full Android build was not attempted or
reported successful. Network access is limited to allowed GitHub/package hosts;
a normal complete Android sync may need a separate unrestricted build host.

On a suitably provisioned **full LineageOS 17.1 workspace**, after reviewing/syncing
its manifest with this repository at `device/oppo/A33f` and all dependencies:

```sh
# Run from that Android workspace root, not this standalone checkout.
test -f build/envsetup.sh || exit 1
test -f device/oppo/A33f/BoardConfig.mk || exit 1
test -f device/qcom/sepolicy-legacy/sepolicy.mk || exit 1
test -f vendor/oppo/A33f/A33f-vendor.mk || exit 1
test -f kernel/oppo/msm8939/arch/arm64/configs/lineageos_a37f_defconfig || exit 1
mkdir -p validation-logs
set -eo pipefail
source build/envsetup.sh
lunch lineage_A33-userdebug
m selinux_policy 2>&1 | tee validation-logs/selinux-policy.log
# Stop on actual errors, fix with evidence, rerun; do not bypass neverallow.
m bootimage recoveryimage 2>&1 | tee validation-logs/boot-recovery.log
m bacon 2>&1 | tee validation-logs/rom.log
```

These are **next-host instructions, NOT executed build results**. Use build-host
fail-fast handling (or check each status) before continuing after any failed step.
Capture effective policy inputs, generated kernel config, toolchain revisions,
DTB artifacts/header IDs, image sizes and artifact checksums. Never fix a compile
failure with permissive SELinux or disabled neverallow checks.

Before any physical-device operation obtain explicit user authorization. With
that authorization, collect stock model/device/fingerprint, SoC/board identifiers,
bootloader/partition information and stock boot/DTB evidence; compare to selected
kernel/vendor sources. Then test recovery/kernel/system boot, `getenforce`, AVCs,
display/touch, audio/mic, cameras/flash, SIM/radio/data, GNSS, all sensors, Wi-Fi,
Bluetooth, USB, charging/battery, storage/SD, suspend, thermal behavior, reboots
and sustained stability. None of those hardware tests has been performed here.
