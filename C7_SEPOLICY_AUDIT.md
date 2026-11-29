# C7 SELinux Audit — phase2/c7-sepolicy-integration

Date: 2026-11-29
Scope: source-level audit only. No Android 10 policy compile log or device AVC log was available.

## Result

**C7 remains BLOCKED, but the confirmed integration defects have been corrected at source level.** The LineageOS 17.1 manifest provides a dedicated `device/qcom/sepolicy-legacy` checkout for legacy Qualcomm platforms. Because this target is MSM8916, `BoardConfig.mk` now includes the legacy makefile rather than the newer generic Qualcomm makefile. The legacy makefile enables `SELINUX_IGNORE_NEVERALLOWS` for userdebug/eng builds, so this device explicitly sets it to `false` after the include. Duplicate local firmware/persist type declarations have also been removed. A successful policy compile and runtime validation are still required.

No allow-rule permissions were broadened or removed in this pass; the existing DT2W allow rules were retained. No permissive mode or neverallow bypass was restored.

## Evidence

### Device policy wiring

`BoardConfig.mk` currently adds only:

```make
BOARD_SEPOLICY_DIRS += \
    $(PLATFORM_PATH)/sepolicy \
    $(PLATFORM_PATH)/sepolicy_tmp
```

It did not include `device/qcom/sepolicy/sepolicy.mk`. This was corrected on `phase2/c7-sepolicy-integration` by including the Qualcomm `sepolicy.mk` before local device policy directories.

The device's `lineage.dependencies` lists the kernel and OPPO vendor repositories, but not a Qualcomm sepolicy repository. The LineageOS 17.1 manifest's `snippets/lineage.xml` checks out `LineageOS/android_device_qcom_sepolicy` twice: the generic branch at `device/qcom/sepolicy`, and `lineage-17.1-legacy` at `device/qcom/sepolicy-legacy`. The latter is the correct policy source for MSM8916. The OPPO vendor repository's generated `A33/BoardConfigVendor.mk` contains no policy integration.

### Local rules reference Qualcomm symbols

- `sepolicy/hal_gnss_default.te`: `location_data_file`, `qmuxd`, `qmuxd_socket`.
- `sepolicy/hal_light_default.te`: `sysfs_leds`, `sysfs_graphics`.
- `sepolicy/hal_power_default.te`: `proc_touchpanel`.

The LineageOS 17.1 legacy Qualcomm common policy source was checked directly: `common/file.te` defines `qmuxd_socket`, `location_data_file`, `sysfs_graphics`, `firmware_file`, and `persist_file`; `common/qmuxd.te` defines the `qmuxd` domain. The Android 10 platform public policy defines `sysfs_leds`. The legacy makefile adds the `msm8916` platform directory, which exists in that branch. These source checks resolve the named symbols used by the inspected GNSS/light rules, but do not replace a complete policy compile.

### DT2W sysfs path

`rootdir/etc/init.qcom.rc` contains `chown system system /sys/android_touch/doubletap2wake` and `chmod 0660 /sys/android_touch/doubletap2wake`. `sepolicy/file.te` declares `proc_touchpanel` as `fs_type, sysfs_type`. The original `file_contexts` labeled only the leaf node, while `hal_power_default.te` also grants directory search on that type. The source fix now labels `/sys/android_touch(/.*)?`, covering the parent directory and descendants. The comment in `hal_power_default.te` was corrected to identify the DT2W sysfs node rather than `/proc/touchpanel`.

The inspected kernel touchscreen implementations create `/proc/touchpanel/...` entries, but the available source scan did not establish the implementation that creates `/sys/android_touch/doubletap2wake`. Therefore, device runtime existence and actual AVC behavior remain unverified; no claim of successful DT2W operation is made.

### Temporary policy directory

`sepolicy_tmp` contains `file.te` and `file_contexts`. Qualcomm common `file.te` owns the `firmware_file` and `persist_file` declarations. On this branch, the duplicate local type declarations have been removed while the `/firmware` and `/persist` file-context labels remain. This is a source-level correction; the policy compiler must confirm it.

### Upstream integration pattern

The legacy LineageOS 17.1 Qualcomm `sepolicy.mk` adds `common`, `ssg`, `msm8916`, `legacy-common`, and platform public/private policy directories. Its debug-build stanza sets `SELINUX_IGNORE_NEVERALLOWS := true`; this device overrides that value to `false` immediately after including the makefile, preserving the C4 neverallow-enforcement requirement.

References:
- https://github.com/LineageOS/android_device_qcom_sepolicy/blob/lineage-17.1-legacy/sepolicy.mk
- https://github.com/LineageOS/android_device_qcom_sepolicy/tree/lineage-17.1-legacy/common
- https://github.com/LineageOS/android_system_sepolicy/tree/lineage-17.1/public

## Findings

| Finding | Status | Evidence / reason |
|---|---|---|
| Qualcomm legacy policy integration | **SOURCE FIX APPLIED** | Manifest checks out `device/qcom/sepolicy-legacy`; `BoardConfig.mk` includes its makefile for MSM8916. The legacy debug neverallow bypass is explicitly overridden to `false`. Policy compile pending. |
| Named Qualcomm/platform symbols | **SOURCE AUDIT PASSED FOR INSPECTED RULES** | `qmuxd`, `qmuxd_socket`, `location_data_file`, `sysfs_graphics`, `sysfs_leds`, `firmware_file`, and `persist_file` declarations were located in the expected legacy Qualcomm or Android platform policy sources. Full compile remains pending. |
| `sepolicy_tmp` duplicate type risk | **SOURCE FIX APPLIED** | Duplicate local `firmware_file` and `persist_file` declarations removed; local file_contexts retained. Compiler confirmation pending. |
| DT2W sysfs labeling | **SOURCE FIX APPLIED / NODE CHECK PENDING** | `rootdir/etc/init.qcom.rc` sets owner/mode on `/sys/android_touch/doubletap2wake`; `sepolicy/file.te` declares `proc_touchpanel` with `sysfs_type`; `file_contexts` now labels `/sys/android_touch(/.*)?` so the directory and node receive the same type. Kernel runtime node existence still needs device verification. |
| Allow-rule correctness | **NOT VALIDATED** | No compiler output or AVC evidence supports changing permissions. |
| Enforcing / neverallow compliance | **NOT VALIDATED** | No successful Android 10 policy build with neverallow checks is available. |

## Safe next steps

1. Confirm the exact ROM manifest used for the build matches LineageOS 17.1 default manifest and includes `snippets/lineage.xml`.
2. Run the Android 10 SELinux policy build in enforcing mode with neverallow checks; inspect the effective `vendor_sepolicy.conf` input and compiler output.
3. Verify `/sys/android_touch/doubletap2wake` exists on the target kernel/device and inspect its actual SELinux label and AVCs.
4. Fix only errors emitted by the policy compiler, then test AVCs on the target device.

## Limitations

No full ROM build, SELinux policy compile, device boot, or runtime AVC test was run. This is a source audit, not a declaration that C7 is complete. The unavailable Freebuff C6–C10 branch has not been independently diffed.
