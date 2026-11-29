# C7 SELinux Audit — phase2/g0-verified-fixes

Date: 2026-11-29
Scope: source-level audit only. No Android 10 policy compile log or device AVC log was available.

## Result

**C7 remains BLOCKED.** The local device policy references Qualcomm policy symbols, but the device repository's BoardConfig does not include the Qualcomm LineageOS policy makefile. The effective build include graph must be confirmed before policy rules can safely be changed.

No allow rules were added or removed. No permissive mode or neverallow bypass was restored.

## Evidence

### Device policy wiring

`BoardConfig.mk` currently adds only:

```make
BOARD_SEPOLICY_DIRS += \
    $(PLATFORM_PATH)/sepolicy \
    $(PLATFORM_PATH)/sepolicy_tmp
```

It does not include `device/qcom/sepolicy/sepolicy.mk`.

The device's `lineage.dependencies` lists the kernel and OPPO vendor repositories, but not a Qualcomm sepolicy repository. The OPPO vendor repository's generated `A33/BoardConfigVendor.mk` contains no policy integration. Its `A33/Android.mk` gates proprietary modules on `TARGET_DEVICE=A33f`; it does not supply Qualcomm policy.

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
| Qualcomm common policy integration | **BLOCKER** | No include in this BoardConfig; no dependency declared by this device repo. A global manifest include remains possible and must be checked. |
| Qualcomm symbol resolution | **BLOCKER** | Device rules use Qualcomm types/domains supplied by common policy. Effective policy input list is unknown. |
| `sepolicy_tmp` duplicate type risk | **UNRESOLVED** | `firmware_file` and `persist_file` overlap Qualcomm common declarations if both sources are compiled. |
| `proc_touchpanel` | **UNRESOLVED** | Its actual node, type declaration, and file_contexts label have not been verified. |
| Allow-rule correctness | **NOT VALIDATED** | No compiler output or AVC evidence supports changing permissions. |
| Enforcing / neverallow compliance | **NOT VALIDATED** | No successful Android 10 policy build with neverallow checks is available. |

## Safe next steps

1. Inspect the ROM manifest and full build include graph. Confirm whether `device/qcom/sepolicy` is checked out and whether any common BoardConfig includes its `sepolicy.mk`.
2. If absent, add the correct LineageOS 17.1 Qualcomm policy project and include its `sepolicy.mk` before local policy directories. A checkout alone does not activate policy.
3. Reconcile `sepolicy_tmp/file.te` only after confirming which source owns firmware/persist declarations and labels. Do not delete it speculatively.
4. Trace `proc_touchpanel` to a real kernel node; add only a narrow type and file_contexts rule if evidence requires it.
5. Run the Android 10 SELinux policy build in enforcing mode with neverallow checks. Fix only the errors actually emitted.

## Limitations

No full ROM build, SELinux policy compile, device boot, or runtime AVC test was run. This is a source audit, not a declaration that C7 is complete. The unavailable Freebuff C6–C10 branch has not been independently diffed.
