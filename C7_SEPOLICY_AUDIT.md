# C7 SELinux Audit — phase2/g0-verified-fixes

Date: 2026-11-29
Scope: source-level audit only. No Android 10 policy compile log or device AVC log was available.

## Result

**C7 remains BLOCKED, but the confirmed integration defect has been corrected at source level.** The LineageOS 17.1 default manifest checks out `LineageOS/android_device_qcom_sepolicy` at `device/qcom/sepolicy`; this device's BoardConfig was not including its `sepolicy.mk`. The integration is now added on the dedicated branch. The two duplicate local type declarations have also been replaced with a comment because Qualcomm common policy owns those types. A successful policy compile and runtime validation are still required.

No allow rules were added or removed. No permissive mode or neverallow bypass was restored.

## Evidence

### Device policy wiring

`BoardConfig.mk` currently adds only:

```make
BOARD_SEPOLICY_DIRS += \
    $(PLATFORM_PATH)/sepolicy \
    $(PLATFORM_PATH)/sepolicy_tmp
```

It did not include `device/qcom/sepolicy/sepolicy.mk`. This was corrected on `phase2/c7-sepolicy-integration` by including the Qualcomm `sepolicy.mk` before local device policy directories.

The device's `lineage.dependencies` lists the kernel and OPPO vendor repositories, but not a Qualcomm sepolicy repository. However, the LineageOS 17.1 default manifest's `snippets/lineage.xml` explicitly checks out `LineageOS/android_device_qcom_sepolicy` at `device/qcom/sepolicy`. The OPPO vendor repository's generated `A33/BoardConfigVendor.mk` contains no policy integration.

### Local rules reference Qualcomm symbols

- `sepolicy/hal_gnss_default.te`: `location_data_file`, `qmuxd`, `qmuxd_socket`.
- `sepolicy/hal_light_default.te`: `sysfs_leds`, `sysfs_graphics`.
- `sepolicy/hal_power_default.te`: `proc_touchpanel`.

The LineageOS 17.1 Qualcomm common policy source defines `qmuxd_socket`, `location_data_file`, and `sysfs_graphics` in `generic/vendor/common/file.te`, and provides the corresponding Qualcomm HAL/daemon policy. This indicates the device rules expect Qualcomm common policy to be part of the build.

### Temporary policy directory

`sepolicy_tmp` contains only:
- `file.te`: `firmware_file` and `persist_file` declarations.
- `file_contexts`: labels for `/firmware` and `/persist`.

It does not define the Qualcomm symbols used by the device rules. Qualcomm common `file.te` also declares `firmware_file` and `persist_file`. If both directories are compiled into one policy, duplicate type declarations are a risk. The actual collision cannot be confirmed without the effective build input list.

### Upstream integration pattern

LineageOS 17.1's Qualcomm `sepolicy.mk` adds generic Qualcomm public/private and vendor-common policy directories, plus platform-specific policy directories. Comparable Qualcomm Lineage device trees include this makefile from BoardConfig before adding local device policy.

References:
- https://github.com/LineageOS/android_device_qcom_sepolicy/blob/lineage-17.1/sepolicy.mk
- https://github.com/LineageOS/android_device_qcom_sepolicy/tree/lineage-17.1/generic/vendor/common
- https://github.com/LineageOS/android_system_sepolicy/tree/lineage-17.1/public

## Findings

| Finding | Status | Evidence / reason |
|---|---|---|
| Qualcomm common policy integration | **SOURCE FIX APPLIED** | LineageOS 17.1 manifest checks out the repo; `BoardConfig.mk` now includes `device/qcom/sepolicy/sepolicy.mk` before local dirs. Policy compile still pending. |
| Qualcomm symbol resolution | **BLOCKER** | Device rules use Qualcomm types/domains supplied by common policy. Effective policy input list is unknown. |
| `sepolicy_tmp` duplicate type risk | **SOURCE FIX APPLIED** | Duplicate local `firmware_file` and `persist_file` declarations removed; local file_contexts retained. Compiler confirmation pending. |
| `proc_touchpanel` | **UNRESOLVED** | Its actual node, type declaration, and file_contexts label have not been verified. |
| Allow-rule correctness | **NOT VALIDATED** | No compiler output or AVC evidence supports changing permissions. |
| Enforcing / neverallow compliance | **NOT VALIDATED** | No successful Android 10 policy build with neverallow checks is available. |

## Safe next steps

1. Confirm the exact ROM manifest used for the build matches LineageOS 17.1 default manifest and includes `snippets/lineage.xml`.
2. Run the Android 10 SELinux policy build in enforcing mode with neverallow checks; inspect the effective `vendor_sepolicy.conf` input and compiler output.
3. Trace `proc_touchpanel` to a real kernel node and actual path; add only a narrow type and file_contexts rule if evidence requires it.
4. Fix only errors emitted by the policy compiler, then test AVCs on the target device.

## Limitations

No full ROM build, SELinux policy compile, device boot, or runtime AVC test was run. This is a source audit, not a declaration that C7 is complete. The unavailable Freebuff C6–C10 branch has not been independently diffed.
