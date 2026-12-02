# C7 SELinux Remediation — MSM8916 / LineageOS 17.1

Historical integration report, updated with a source-status correction on 2026-12-02.
Original branch: `phase2/c7-sepolicy-integration`

The confirmed target is now **OPPO A33f**. See
[`docs/A33F_REMEDIATION_2026-12-02.md`](docs/A33F_REMEDIATION_2026-12-02.md)
for current branch evidence, additional stale-type cleanup, and validation limits.
Scope: source and dependency verification. No Android build host or target handset was available for policy compilation or runtime AVC testing.

## Status

**The missing Qualcomm policy checkout dependency is now explicitly declared. Source integration and stale-rule cleanup are applied. C7 is not build-verified and must not be marked 100% complete yet.**

## 1. Correct Qualcomm policy integration and checkout

The target BoardConfig sets `TARGET_BOARD_PLATFORM := msm8916`.

The correct upstream source is:
- Repository: `LineageOS/android_device_qcom_sepolicy`
- Revision: `lineage-17.1-legacy`
- Checkout path: `device/qcom/sepolicy-legacy`

The official LineageOS 17.1 `default.xml` was inspected. It does **not** declare this project, so relying on the base manifest alone would leave the BoardConfig include path absent. The earlier audit statement that the base manifest automatically checks it out was incorrect.

This branch now adds an explicit entry to `lineage.dependencies`:

```json
{
  "remote": "github",
  "repository": "LineageOS/android_device_qcom_sepolicy",
  "target_path": "device/qcom/sepolicy-legacy",
  "revision": "lineage-17.1-legacy"
}
```

The upstream repository and exact revision were verified to contain `sepolicy.mk`, `common/`, and `msm8916/`. Its makefile adds the common, SSG, platform, legacy-common, and public/private policy directories.

`BoardConfig.mk` includes:

```make
include device/qcom/sepolicy-legacy/sepolicy.mk
SELINUX_IGNORE_NEVERALLOWS := false
BOARD_SEPOLICY_DIRS += \
    $(PLATFORM_PATH)/sepolicy
```

The legacy makefile enables `SELINUX_IGNORE_NEVERALLOWS := true` for userdebug/eng builds. The device BoardConfig explicitly overrides it to `false` immediately after the include. The dependency declaration and BoardConfig path now agree.

## 2. Qualcomm symbols checked against legacy policy

The local rules use Qualcomm domains/types including `qmuxd`, `qmuxd_socket`, `location_data_file`, `sysfs_graphics`, `netmgrd`, `rmt_storage`, `wcnss_service`, `thermal-engine`, `thermal_device`, `battery_data_device`, `fm_radio_device`, and `sysfs_spmi_dev`.

The legacy Qualcomm sources were inspected:
- `common/file.te` declares `qmuxd_socket`, `location_data_file`, `sysfs_graphics`, `firmware_file`, `persist_file`, and other common types.
- `common/qmuxd.te` declares the `qmuxd` domain.
- `common/netmgrd.te`, `common/rmt_storage.te`, `common/wcnss_service.te`, and `common/thermal-engine.te` declare corresponding daemon policy.
- `common/device.te` declares device types including `thermal_device`, `battery_data_device`, and `fm_radio_device`.
- `common/sensors.te` provides Qualcomm sensors policy.

This source-check resolves the previously suspected missing-source dependency for the inspected symbols. It is not a substitute for compiling the complete merged policy.

## 2A. Cross-layer type ownership check

A follow-up check confirmed that the local light HAL rules do not rely on an undefined `sysfs_leds` type:
- Android 10 / LineageOS 17.1 platform policy declares `sysfs_leds` in `android_system_sepolicy/public/file.te`.
- The same platform policy's `public/hal_light.te` grants the standard `hal_light` access to this type.
- Qualcomm legacy `common/file.te` declares `sysfs_graphics`, which is referenced by the local light HAL rule.

Therefore, `sysfs_leds` is platform-owned, while `sysfs_graphics` is Qualcomm-common-owned. No duplicate local type declaration or broad permission was added. This is source-level ownership verification only; it does not establish successful compilation of the complete merged policy.

## 3. Duplicate type declarations

The Qualcomm legacy `common/file.te` owns `firmware_file` and `persist_file`.
The temporary directory `sepolicy_tmp/` and its duplicate type/context files were
subsequently removed by commits `506ea42`, `1404267` and `d06b6b4`; they are not
current policy inputs. Firmware/persist contexts are supplied by the legacy
Qualcomm policy. The local `sepolicy` directory remains enabled.

The 2026-12-02 follow-up also removed three remaining `proc_touchpanel` allow
rules from `sepolicy/system_server.te` and `sepolicy/vold.te`. Commit `0d1a231`
had already removed that type's declaration. No replacement declaration or broad
permissions were added. Complete policy compilation is still blocked on the
missing Android build workspace.

## 4. DT2W references removed because the selected kernel does not implement the node

The device init script previously attempted to chmod/chown `/sys/android_touch/doubletap2wake`, and local policy declared `proc_touchpanel` plus an allow rule and file-context label for `/sys/android_touch`.

The selected kernel repository/branch (`yashraj22/kernel_oppo_A37f:lineage-17.1`) was inspected through its recursive Git tree. It contains no `doubletap2wake`, `sweep2wake`, or `android_touch` implementation. Therefore, the device tree was configuring a sysfs node that the selected kernel source does not create.

This branch:
- removes DT2W `chown`/`chmod` commands from `rootdir/etc/init.qcom.rc`;
- removes the `proc_touchpanel` type declaration;
- removes DT2W-specific `hal_power_default` allow rules;
- removes the `/sys/android_touch` file-context label.

This does **not** add DT2W support. DT2W requires a real kernel implementation and is a separate kernel feature task.

## 5. Current source status

| Item | Result |
|---|---|
| Correct MSM8916 legacy policy repository and revision | **Verified** |
| Explicit dependency checkout path | **Added** |
| BoardConfig include and checkout path agree | **Verified in source** |
| Neverallow bypass override | **Applied** |
| Duplicate Qualcomm firmware/persist types and duplicate file-context entries | **Removed locally** |
| Referenced Qualcomm domains/types | **Source-checked for inspected rules** |
| Unsupported DT2W init and SELinux references | **Removed** |
| Complete Android 10 SELinux policy compile | **Not run** |
| Neverallow compiler validation | **Not run** |
| Target-device AVC / enforcing boot test | **Not run** |

## 6. Required validation before C7 can be closed

1. Sync device dependencies and verify the checkout exists at `device/qcom/sepolicy-legacy` at revision `lineage-17.1-legacy`.
2. Run the target product SELinux policy build with `SELINUX_IGNORE_NEVERALLOWS=false`; retain the complete build log and effective policy input list.
3. Resolve actual duplicate declarations, undefined symbols, neverallow violations, and file-context regex errors reported by the compiler. Do not add broad allow rules to silence errors.
4. Build and, only with explicit flashing/boot authorization, boot the ROM on confirmed **OPPO A33f** hardware in enforcing mode.
5. Capture AVC denials from boot and exercise GNSS, sensors, lights, power, Wi-Fi, modem/radio and storage. Add only narrowly justified rules based on real denials.
6. Confirm `getenforce` reports `Enforcing` and no neverallow bypass is active.

## 7. Limitations

No full Android source checkout/build environment, SELinux policy compiler run, target device boot, or runtime AVC log was available in this task. Accordingly, this report records source changes and source-level checks only. C7 remains **partially remediated, pending compile and hardware validation**.
