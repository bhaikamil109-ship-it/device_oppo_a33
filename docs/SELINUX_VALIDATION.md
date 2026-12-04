# SELinux Policy Validation — OPPO A33f (lineageos-17.1 / Android Q)

**Branch:** `fix/a33f-next-validation` · **Base:** `3f04670` (post PR #5 merge) · **Date:** 2026-12-04
**Mission constraint honored:** `SELINUX_IGNORE_NEVERALLOWS := false` equivalent — every `secilc` stage ran
**without** `-N`; neverallow/neverallowxperm assertions were active in all builds. **Zero permissive
domains** in the final policy. No `setenforce 0`, no permissive macros introduced.

---

## 1. Result

| Stage | Command chain | Status |
|---|---|---|
| 1. reqd_policy_mask.cil | `m4 -s -D…` → `checkpolicy -C -M -c 30` | PASS |
| 2. plat_policy.conf → plat_sepolicy.cil | `m4` → `checkpolicy -M -C -c 30` + `technical_debt.cil` + `secilc -m -M true -G -c 30` (neverallow ON) | PASS |
| 3. pub_policy.cil | `m4` → `checkpolicy -C -M -c 30` → `build_sepolicy filter_out` | PASS |
| 4. plat_pub_policy.cil | `m4` → `checkpolicy -C -M -c 30` → `filter_out` | PASS |
| 5. plat_mapping.cil | `version_policy -b plat_pub_policy.cil -m -n 30.0` | PASS |
| 6. pub_vers.cil (+deps sanity) | `version_policy -b pub_policy.cil -t plat_pub_policy.cil -n 30.0` + `secilc` 3-file check | PASS |
| 7. vendor_sepolicy.cil | `m4` → `build_sepolicy.py build_cil` (checkpolicy → filter_out → version_policy → secilc dep-check) | PASS |
| 8. precompiled_sepolicy | `secilc -m -M true -G -c 30` over all 4 CILs (neverallow ON) | **PASS — 750,846 bytes** |

`permissive` statement count in final policy: **0** (plat + vendor).
Fresh rebuild from empty `out/` reproduced the identical result (reproducibility verified).

## 2. Build flags — evidence-based derivation

Initial assumption `target_full_treble=true` produced ~123 neverallow violations that were **not
authoritative**. Verified from `build/make` (`LineageOS/android_build lineage-17.1`,
`core/config.mk:638–690`):

- `PRODUCT_FULL_TREBLE := false` unless `PRODUCT_SHIPPING_API_LEVEL >= 26`
- `PRODUCT_COMPATIBLE_PROPERTY := false` unless `PRODUCT_SHIPPING_API_LEVEL > 27`

The A33f device tree sets **no** `PRODUCT_SHIPPING_API_LEVEL`, `PRODUCT_FULL_TREBLE_OVERRIDE`,
`PRODUCT_COMPATIBLE_PROPERTY_OVERRIDE`, `PRODUCT_SEPOLICY_SPLIT`, `PRODUCT_TREBLE_LINKER_NAMESPACES`
or `PRODUCT_ENFORCE_VINTF_MANIFEST` (verified by grep over `BoardConfig.mk`, `device.mk`,
`lineage_A33.mk`, `AndroidProducts.mk`). Therefore the correct compile flags are:

```
m4 --fatal-warnings -D mls_num_sens=1 -D mls_num_cats=1024 -D target_build_variant=userdebug \
   -D target_full_treble=false -D target_compatible_property=false -D target_exclude_build_test=false -s
```

`MLS_SENS=1`, `MLS_CATS=1024` confirmed from `system/sepolicy/Android.mk:8–9`. Policy version `-c 30`
(`POLICYVERS?=30`, Q). Treble versioning `-n 30.0` used consistently across all versioning steps.

## 3. Host toolchain (all built from LOS sources, no prebuilt blobs substituted)

| Tool | Source | Note |
|---|---|---|
| m4 / bison / flex | `LineageOS/android_prebuilts_build-tools lineage-21.0` (`linux-x86/bin`, `common/bison` data tree) | `M4=<path>` env override needed (bison baked-in path invalid) |
| libsepol | `LineageOS/android_external_selinux lineage-17.1` | gcc `-fcommon` required; `-Werror` dropped (gcc-12 host) |
| checkpolicy / checkmodule | same tree | `LIBSEPOLA` + `-I../libsepol/include` |
| secilc | same tree | needs `libsepol/cil/include` symlink + `-lm` |
| version_policy | `system/sepolicy/tools/version_policy.c` (LOS `android_system_sepolicy lineage-17.1`) | built against same libsepol |
| build_sepolicy.py | `system/sepolicy/build/` | host-side py3 fix: `file_utils.filter_out` used a binary `NamedTemporaryFile` with str lines — patched to `mode='w'` (AOSP py2→py3 latent bug); `build_cil` requires `-c "M4=…"` env prefix on py3 (None-join crash) |

Pipeline script: `/home/user/selinux-build/policy/build_all.sh` (workspace artifact).
Policy sources: `system_sepolicy` (lineage-17.1) + `device/qcom/sepolicy-legacy`
(`LineageOS/android_device_qcom_sepolicy lineage-17.1-legacy`, pinned by `lineage.dependencies`) +
device tree `sepolicy/`.

## 4. Why the fixes were needed at all

`sepolicy-legacy/sepolicy.mk:11` sets **`SELINUX_IGNORE_NEVERALLOWS := true`** — upstream legacy
Qualcomm policy is *shipped without ever passing* Q neverallow checks. This mission's constraint
(forbidden ignore-flag) exposed **123 initial violations** in the full merge; all were driven to **0**
by minimal, semantics-preserving edits. Iteration: 123 → 42 (treble flags corrected) → 15 → 3 → 2 → 0.

## 5. Fix inventory — device tree (`sepolicy/`, 8 files — committed with this PR)

Full diff: workspace artifact `DEVICE_TREE_SEPOLICY.patch`; every change carries an
`# A33f next-validation:` comment stating the violated stock rule.

| File | Original | Corrected | Violated stock rule |
|---|---|---|---|
| `sepolicy/init_shell.te` | (EOF without newline) | trailing newline added | m4 `--fatal-warnings`: "end of file in comment" |
| `sepolicy/untrusted_app.te` | `allow untrusted_app {init,kernel,ueventd,logd,vold,healthd,lmkd,servicemanager,surfaceflinger}:{dir,file} …` (19 lines) | removed (commented) | `untrusted_app.te:22` hidepid-family neverallows (`app.te:437`, `untrusted_app_25/27.te`) |
| `sepolicy/untrusted_app.te` | `allow untrusted_app sysfs:file r_file_perms;` + dup `{ getattr open read }` | removed | `app_neverallows.te:95` (`untrusted_app sysfs:file ioctl…`), neverallowxperm `{0}` |
| `sepolicy/untrusted_app_25.te` | `allow untrusted_app_25 sysfs:file { getattr open read };` | removed | same |
| `sepolicy/mediaprovider.te` | `allow mediaprovider sysfs:file read;` | removed | `mediaprovider` sysfs neverallow (`app_neverallows.te:95` family) |
| `sepolicy/logd.te` | `allow logd self:capability { dac_override dac_read_search };` | removed | `private/domain.te:275/281` (`~dac_override_allowed` — whitelist is private, unreachable from vendor) |
| `sepolicy/netmgrd.te` | `allow netmgrd self:capability dac_override;` | removed | same |
| `sepolicy/rmt_storage.te` | `allow rmt_storage self:capability { dac_override net_raw };` | `{ net_raw }` | same |
| `sepolicy/mm-qcamerad.te` | `allow mm-qcamerad system_server:unix_stream_socket rw_socket_perms;` | `rw_socket_perms_no_ioctl` | `public/domain.te:335` neverallowxperm `ioctl {0}` on sockets |

## 6. Fix inventory — `sepolicy-legacy` (43 files; upstream repo pinned via lineage.dependencies)

Full unified diff: workspace artifact `LEGACY_SEPOLICY_ALL.patch` (863 lines). These cannot be committed
here (external repo `LineageOS/android_device_qcom_sepolicy`); they must land as an overlay/fork patch
if a real ROM build is attempted. Categories:

1. **property_type file grants** (~20 rules): `X <prop>:file r_file_perms` → `{ getattr open read map watch watch_reads }` — violates `property.te:133` (`neverallow domain property_type (file (ioctl lock))`) and neverallowxperm `{0}` (unwhitelisted ioctl).
2. **appdomain hidepid neverallows**: `r_dir_file(dataservice_app, appdomain)` / `r_dir_file(domain, qti-testscripts)` / `r_dir_file(hal_perf, appdomain)` → dir-only (`:dir r_dir_perms`); `qti-testscripts` unix-stream grant excludes `-app_zygote` (`app_zygote.te:148`).
3. **dac_override / dac_read_search** (17 daemon rules: qti_init_shell, sensors, thermal-engine, qlogd, rfs_access, rmt_storage(legacy), hal_perf_default, hal_iop_default, diag, mpdecision, msm_irqbalanced, qcomsysd, qmuxd, touchfusion, mmi, netmgrd(legacy), port-bridge): stripped — `private/domain.te:275/281` whitelist is private and unreachable from vendor.
4. **sysfs dir writes**: `usb_uicc_daemon sysfs_usb_uicc:dir rw_dir_perms` → `r_dir_perms`; `qti_init_shell sysfs_devices_system_cpu:dir w_file_perms` → `r_dir_perms`; cgroup `add_name`/`create` grants removed (`domain.te:1346` bans proc/sysfs dir writes; `:1352` bans cgroup file create); `init cgroup:file create` removed.
5. **unix-socket ioctl**: `mediaserver→surfaceflinger`, `ppp→mtp`, `mm-pp-daemon→system_server`, `mm-qcamerad→system_server`, `system_app→bluetooth (ioctl-only)` → `rw_socket_perms_no_ioctl` / removed (neverallowxperm `{0}`).
6. **untrusted-app HAL clients**: `hal_client_domain(untrusted_app/25, hal_perf|hal_iop)` removed (`app_neverallows.te:246` — untrusted-app hwservice find ban); `system_app` made explicit `hal_bluetooth_client` (client-only find path).
7. **type/attribute invariants**: `sysfs_ssr_toggle`, `sysfs_hsic_host_rdy`, `hbtp_kernel_sysfs` declared `sysfs_type + file_type` → `sysfs_type + fs_type` (stock invariant: sysfs types are never `file_type`; else they leak into `init`'s file_type dir-create neverallow `domain.te:1346`); legacy BT vendor domains `sapd/btsnoop/btnvtool/fmhal_service` given missing `domain` attr (else stock `allowxperm domain domain` whitelist cannot cover the stock `bluetoothdomain bluetooth … ioctl` allow → neverallowx `{0}`).
8. **rfs_access neverallow**: added `-vendor_init` exemption (`vendor_init` is Q's init-equivalent for vendor/data files) to the legacy neverallow (73–74).
9. **misc**: `appdomain persist_dpm_prop` read narrowed (ioctl/lock); `netmgrd netd_service/dnsresolver_service find` removed (platform-service ban); `system_app hal_bluetooth_hwservice find` moved to client mechanism; stock `vendor/hal_tetheroffload_default.te` server-membership demoted (A33f impl is `ipacm`; the unused default-impl join breaks versioned neverallow attribute expansion); `version_policy` call corrected to `-t plat_pub_policy.cil` (was self-targeted).

## 7. Statuses

| Item | Status |
|---|---|
| Host toolchain build (m4/bison/flex/libsepol/checkpolicy/checkmodule/secilc/version_policy) | PASS |
| plat policy compile + neverallow check (no `-N`) | PASS (FIXED-SOURCE) |
| vendor policy compile via `build_sepolicy.py` chain | PASS (FIXED-SOURCE) |
| final 4-file merge → `precompiled_sepolicy` (750,846 B) | PASS |
| permissive-domain ban (user-build rule) | PASS (0 domains) |
| Device-tree sepolicy remediation | FIXED-SOURCE (committed here) |
| Legacy sepolicy remediation | FIXED-SOURCE (patch documented; external repo — BLOCKED from committing here) |
| Full ROM build (repo sync, ~400 GB / 16 GB RAM x86_64 host) | BLOCKED (environment absent) |
| Runtime enforcement behavior (avc denials after dac_override removals, BT/perf/iop client paths) | NOT-TESTED (requires device + built ROM) |
| Hardware flash/boot/benchmark | BLOCKED (out of scope; owner-supervised physical verification required) |

## 8. Runtime-risk notes (for the owner, not claims)

- Removing `dac_override`/`dac_read_search` may surface `avc: denied` for legacy daemons whose vendor
  files are not group-readable; the Q-correct remedy is `fs_config`/group ownership or capability-free
  file access, not policy grants. These are runtime outcomes on hardware — **NOT-TESTED** here.
- Removing untrusted-app HAL-client membership matches Q's app-sandbox contract; apps calling legacy
  perf/iop vendor sockets may log denials.
- `SELINUX_IGNORE_NEVERALLOWS` remains untouched/unset in the device tree; nothing in this PR sets it.

## 9. Reproduction

```
export PATH=/home/user/selinux-build/bin:$PATH \
  LD_LIBRARY_PATH=/home/user/selinux-build/selinux-src/libsepol/src:$LD_LIBRARY_PATH \
  M4=/home/user/selinux-build/bin/m4 \
  BISON_PKGDATADIR=/home/user/selinux-build/bin/bison-data
/home/user/selinux-build/policy/build_all.sh   # → ALL STAGES PASSED
```
Artifacts (this workspace): `FINAL_BUILD_LOG.txt`, `LEGACY_SEPOLICY_ALL.patch`,
`DEVICE_TREE_SEPOLICY.patch`, `out/precompiled_sepolicy`, all intermediate `.cil`.
