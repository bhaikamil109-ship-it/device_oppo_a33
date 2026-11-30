# C7 SELinux Remediation — MSM8916 / LineageOS 17.1

Updated: 2026-11-30
Branch: `phase2/c7-sepolicy-integration`
Scope: repository/source verification. No Android build host or target handset was available for policy compilation or runtime AVC testing.

## Status

**Source integration and stale-rule cleanup applied. C7 is not build-verified and must not be marked 100% complete yet.**

## 1. Correct Qualcomm policy integration

The target BoardConfig sets `TARGET_BOARD_PLATFORM := msm8916`. The LineageOS 17.1 manifest snippet checks out the legacy Qualcomm policy project at `device/qcom/sepolicy-legacy`, branch `lineage-17.1-legacy`.

`BoardConfig.mk` now includes:

```make
include device/qcom/sepolicy-legacy/sepolicy.mk
SELINUX_IGNORE_NEVERALLOWS := false
BOARD_SEPOLICY_DIRS += \
    $(PLATFORM_PATH)/sepolicy \
    $(PLATFORM_PATH)/sepolicy_tmp
```

This is the legacy makefile, not the newer generic Qualcomm makefile. The upstream legacy makefile adds `common`, `ssg`, `$(TARGET_BOARD_PLATFORM)`, `legacy-common`, and platform public/private policy. It enables `SELINUX_IGNORE_NEVERALLOWS := true` for userdebug/eng, so this device explicitly overrides that setting to `false` immediately after the include.

The manifest and upstream makefile were read directly from the LineageOS 17.1 sources. The device's `lineage.dependencies` does not need a duplicate project entry for the manifest-provided checkout.

## 2. Qualcomm symbols checked against legacy policy

The local rules use Qualcomm domains/types including `qmuxd`, `qmuxd_socket`, `location_data_file`, `sysfs_graphics`, `netmgrd`, `rmt_storage`, `wcnss_service`, `thermal-engine`, `thermal_device`, `battery_data_device`, `fm_radio_device`, and `sysfs_spmi_dev`.

The legacy Qualcomm sources were inspected:
- `common/file.te` declares `qmuxd_socket`, `location_data_file`, `sysfs_graphics`, `firmware_file`, `persist_file`, and other common types.
- `common/qmuxd.te` declares the `qmuxd` domain.
- `common/netmgrd.te`, `common/rmt_storage.te`, `common/wcnss_service.te`, and `common/thermal-engine.te` declare the corresponding daemon domains and rules.
- `common/device.te` declares device types including `thermal_device`, `battery_data_device`, and `fm_radio_device`.
- `common/sensors.te` provides the Qualcomm sensors domain and associated policy.

This resolves the previously suspected missing-source dependency for the inspected symbols. It is not a substitute for compiling the complete merged policy.

## 3. Duplicate type declarations

The Qualcomm legacy `common/file.te` owns `firmware_file` and `persist_file`. The duplicate declarations were removed from `sepolicy_tmp/file.te`; the file now documents that ownership. Local `sepolicy_tmp/file_contexts` remains in place for the device's firmware and persist paths.

## 4. DT2W references removed because the selected kernel does not implement the node

The device init script previously attempted to chmod/chown `/sys/android_touch/doubletap2wake`, and local policy declared `proc_touchpanel` plus an allow rule and file-context label for `/sys/android_touch`.

The selected kernel repository/branch (`yashraj22/kernel_oppo_A37f:lineage-17.1`) was inspected through its complete recursive Git tree. It contains no `doubletap2wake`, `sweep2wake`, or `android_touch` implementation. Therefore, the device tree was configuring a sysfs node that the selected kernel source does not create.

To remove this unsupported, misleading configuration, this branch:
- removes the DT2W `chown`/`chmod` commands from `rootdir/etc/init.qcom.rc`;
- removes the `proc_touchpanel` type declaration;
- removes the DT2W-specific `hal_power_default` allow rules;
- removes the `/sys/android_touch` file-context label.

This does **not** add DT2W support. DT2W requires a real kernel implementation and should be considered a separate kernel feature task.

## 5. Current source status

| Item | Result |
|---|---|
| MSM8916 legacy Qualcomm policy path | **Applied** |
| LineageOS manifest checkout path | **Verified** |
| Neverallow bypass override | **Applied** |
| Duplicate Qualcomm firmware/persist types | **Removed locally** |
| Referenced Qualcomm domains/types | **Source-checked for the inspected rules** |
| Unsupported DT2W init and SELinux references | **Removed** |
| Complete Android 10 SELinux policy compile | **Not run** |
| Neverallow compiler validation | **Not run** |
| Target-device AVC / enforcing boot test | **Not run** |

## 6. Required validation before C7 can be closed

1. Sync the exact LineageOS 17.1 manifest, including `device/qcom/sepolicy-legacy` at `lineage-17.1-legacy`.
2. Run the target product's SELinux policy build with `SELINUX_IGNORE_NEVERALLOWS=false`; retain the complete build log and effective policy input list.
3. Resolve any actual duplicate declarations, undefined symbols, neverallow violations, and file-context regex errors reported by the compiler. Do not add broad allow rules to silence errors.
4. Build and boot the ROM on the target A33 hardware in enforcing mode.
5. Capture AVC denials from boot and exercise GNSS, sensors, lights, power, Wi-Fi, modem/radio and storage. Add only narrowly justified rules based on real denials.
6. Confirm `getenforce` reports `Enforcing` and that no neverallow bypass is active.

## 7. Limitations

No full Android source checkout/build environment, SELinux policy compiler run, target device boot, or runtime AVC log was available in this task. Accordingly, this report records source changes and source-level checks only. C7 remains **partially remediated, pending compile and hardware validation**.
