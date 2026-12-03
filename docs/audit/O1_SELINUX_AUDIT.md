# O1 SELinux Reconciliation Audit — device_oppo_a33 (2026-12-02)

Static reconciliation only. The policy **compile** (checkpolicy/checkfc/vintf) is BLOCKED —
no Android build environment exists in the sandbox. `SELINUX_IGNORE_NEVERALLOWS := false` is
enforced and no permissive mode is used anywhere in the tree.

## Sources checked

- Device policy: `sepolicy/` (36 `.te` + `file_contexts`)
- `LineageOS/android_device_qcom_sepolicy` `lineage-17.1-legacy`: `common`, `ssg`, `msm8916`,
  `legacy-common` (the dirs `sepolicy.mk` adds to `BOARD_SEPOLICY_DIRS`)
- `LineageOS/android_system_sepolicy` lineage-17.1: `public/`, `private/`, `vendor/`,
  `prebuilts/`

## Findings and actions

### 1. Duplicate type declarations
- Within device sepolicy: none.
- Same-name types declared by both the device dir and legacy/platform: none. This matters
  because Q's `build_policy` (`$(sort $(wildcard ...))`) concatenates **all** files from
  `BOARD_VENDOR_SEPOLICY_DIRS` — the device tree's same-basename files (`init_shell.te`,
  `sensors.te`, `hal_light_default.te`, …) only produce duplicate `allow` rules (harmless,
  deduplicated by checkpolicy), never duplicate `type` statements.

### 2. Undefined symbol scan
- Every token in device `.te` rules was resolved against platform/legacy type, attribute,
  macro, class and permission definitions.
- **One true undefined reference existed:** `qemu_hw_mainkeys_prop` in `sepolicy/priv_app.te`.
  No tree (device/legacy/platform) declares it and nothing sets `ro.qemu.hw.mainkeys`.
  → rule removed (D-O1-03); the remaining four rules of `priv_app.te` reference only
  defined types (`vendor_file`, `sysfs`, `device`, `proc_stat`).

### 3. Redundant rule
- `set_prop(qti_init_shell, radio_prop)` duplicated
  `sepolicy-legacy/common/init_shell.te` (~line 236); `gsm.` → `radio_prop` mapping comes from
  `system/sepolicy/private/property_contexts`. Device-side duplicate removed (D-O1-04); the
  `set_baseband` flow remains authorised (label + legacy grant).

### 4. file_contexts reconciliation
- All keys unique; no conflicting label vs legacy/platform for the same key.
- Every label type resolves:
  - legacy: `sensors_exec`, `sensors_data_file`, `camera_socket`, `smd_device`,
    `persist_block_device`, `qti_init_shell_exec`
  - platform public: `sysfs_leds` (`public/file.te:90`), `sysfs`
  - platform vendor: `hal_light_default_exec`, `hal_usb_default_exec` (both declared in
    `system/sepolicy/vendor/*_default.te`)
- The light and usb HIDL services are in-tree `cc_binary`s
  (`hardware_interface/light/Android.bp`, `usb/Android.bp`) with
  `relative_install_path: "hw"` + `proprietary: true` → installed at
  `/system/vendor/bin/hw/…`, so their labels are correct and were kept (an interim removal
  during this audit was reverted after verifying the binaries are packaged in `device.mk`).

### 5. Property contexts
- The device dir ships **no** `property_contexts` — correct: all device props
  (`gsm.*` → `radio_prop`, `radio.*`/`persist.radio.*` legacy types, `persist.camera.*`,
  `vendor.*` QTI props) are covered by platform/legacy property_contexts; no device prop
  falls outside those prefixes.

### 6. neverallow / permissive posture
- BoardConfig includes `sepolicy-legacy/sepolicy.mk` and then sets
  `SELINUX_IGNORE_NEVERALLOWS := false` (line 181), overriding the legacy file's userdebug
  `true`. No `permissive` domains are declared in device sepolicy.
- neverallow violation detection itself needs the compile → BLOCKED.

## Compile status

| Step | Status |
|---|---|
| Static type/macro/class resolution | PASS |
| file_contexts key/label reconciliation | PASS |
| `m4` union of device + legacy + platform dirs | PASS (no duplicate `type` statements) |
| `SELINUX_IGNORE_NEVERALLOWS := false` enforced | PASS |
| checkpolicy / checkfc / secilc compile | BLOCKED (no build env) |
| CIL upgrade / SHA256 mapping generation | BLOCKED (same) |
| Runtime denials audit | BLOCKED (no device) |
