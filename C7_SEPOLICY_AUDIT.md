# C7 SELinux Audit — 2026-11-29

## Scope and evidence
Audited the current `phase2/g0-verified-fixes` device tree source and compared the referenced policy constructs with LineageOS 17.1 / Android 10 policy sources.

This is a source review only. No Android build environment, generated policy compiler output, `neverallow` diagnostics, or device AVC logs were available in this audit. Therefore this report does not claim that the policy compiles or boots.

## Confirmed device-tree facts

1. `BoardConfig.mk` adds both:
   - `device/oppo/A33/sepolicy`
   - `device/oppo/A33/sepolicy_tmp`

2. The `sepolicy` directory contains device rules for legacy Qualcomm services and types, including `qmuxd`, `netmgrd`, `thermal-engine`, `time_daemon`, `wcnss_service`, `mm-qcamerad`, `mpctl_socket`, `mpctl_data_file`, `qmuxd_socket`, `proc_dirty_ratio`, `sysfs_graphics`, and `sysfs_spmi_dev`.

3. `sepolicy_tmp/file.te` locally declares `firmware_file` and `persist_file`. The LineageOS 17.1 Qualcomm legacy vendor policy also declares both types in `legacy/vendor/common/file.te`. If that Qualcomm policy directory is added, these local declarations become duplicate-type conflicts and must be reconciled first.

4. The current `lineage.dependencies` lists the kernel and Oppo vendor repositories, but does not list `LineageOS/android_device_qcom_sepolicy`. The device `BoardConfig.mk` itself does not include `device/qcom/sepolicy/sepolicy.mk` or a Qualcomm legacy common policy directory. This is a likely source of missing Qualcomm domain/type definitions, but the full Android workspace manifest was not available to prove whether the repository is already synced elsewhere.

5. The LineageOS 17.1 Qualcomm policy repository has a `legacy/vendor/common` policy set containing matching legacy service/domain and type definitions, including `qmuxd`, `thermal-engine`, `mm-qcamerad`, `netmgrd`, `irsc_util`, `wcnss_service`, `firmware_file`, `persist_file`, `qmuxd_socket`, `sysfs_graphics`, and `mpctl_socket`. Its standard `sepolicy.mk` selects the generic policy for non-sdm845/sdm710 targets and does not expose an msm8916-specific directory in this branch. Do not blindly include the whole standard makefile without validating its target-path selection.

## Security review flags

- `sepolicy/untrusted_app.te` grants untrusted apps read/search access to several core service domains and files (including init, kernel, ueventd, logd, vold, healthd, servicemanager, and lmkd), plus broad sysfs reads. These rules require individual justification and Android 10 neverallow review; they must not be widened to make the build pass.
- `sepolicy/isolated_app.te` grants isolated apps write access to `app_data_file` directories. This is a high-risk rule and must be checked against Android 10 isolated-app neverallows and actual AVC evidence.
- `sepolicy/priv_app.te` grants broad `sysfs:file` read permissions and device-directory reads. These should be narrowed to concrete labels and paths where possible.
- `sepolicy/init.te` includes broad firmware-file permissions and module loading. Review against the intended vendor/system split before adding exceptions.
- The current rules include legacy labels and domains that are not part of the Android 10 platform public policy alone; they rely on the matching Qualcomm vendor policy layer.

## Safe remediation plan

1. Keep C4's removal of permissive mode and neverallow bypass. Do not reintroduce either.
2. Confirm whether `device/qcom/sepolicy` is present in the actual build manifest at revision `lineage-17.1`.
3. If absent, add the matching repository dependency and integrate only the appropriate Qualcomm legacy common policy set after checking all duplicate declarations. Do not import a target-specific directory that does not exist for msm8916.
4. Reconcile `sepolicy_tmp/file.te` with Qualcomm common definitions before integration; do not leave duplicate `firmware_file` / `persist_file` declarations.
5. Run the real Android 10 policy build and preserve the complete first failing output. Fix undefined symbols first, then resolve each neverallow violation using the relevant domain, object label, and actual access requirement.
6. Narrow high-risk app-domain rules. Do not invent allow rules or suppress neverallows.
7. Validate with enforcing-mode boot and AVC logs before declaring C7 complete.

## Current C7 status

**NOT COMPLETE — source-level audit only.**

The strongest actionable finding is a likely missing/incomplete Qualcomm legacy policy integration, with a concrete duplicate-type collision waiting if the Qualcomm legacy common policy is introduced. Security-sensitive legacy app rules also need neverallow/build validation. No source policy was changed in this audit because the correct target policy integration and its complete build context have not yet been verified.
