# O1 Validation Matrix — device_oppo_a33 (2026-12-02)

Status vocabulary (O1 rule set): `PASS` = reproduced this session on host evidence;
`FIXED-SOURCE` = corrected in source and re-verified by test/inspection (build/device
verification still BLOCKED); `REPORTED-PASS` = claimed by an earlier session report and
documented, not re-reproduced this session; `BLOCKED` = impossible without build
environment / hardware / missing artifacts; `FAILED` = verified as not provided;
`NOT-TESTED` = would require the blocked environments.

Host evidence: `python3 -m unittest discover -s tests` → **28 tests, OK** (2026-12-02).

| # | Claim | Status | Evidence / test |
|---|---|---|---|
| V-01 | Product identity A33f (device/model/name/OTA assert) | PASS | `test_product_identity` (make-eval of `lineage_A33.mk`) |
| V-02 | Device makefiles gated to A33f only | PASS | `test_device_makefiles_enabled_for_a33f_only` |
| V-03 | Board discovery layout (`PLATFORM_PATH`, inherit chain) | PASS | `test_a33f_checkout_and_board_discovery` |
| V-04 | Vendor identity paths preserved (A33f vendor tree refs) | PASS | `test_vendor_identity_paths` |
| V-05 | Legacy sepolicy dependency + include order | PASS | `test_legacy_policy_dependency` |
| V-06 | `SELINUX_IGNORE_NEVERALLOWS := false` set after legacy include | PASS | `test_neverallow_override_after_legacy_include`; BoardConfig.mk:181 |
| V-07 | fstab /system `wait,first_stage_mount` + ramdisk fstab copy | FIXED-SOURCE | `test_fstab_first_stage_mount_contract` (boot-time behaviour BLOCKED, needs device) |
| V-08 | Kernel `Image.gz-dtb` contract, no separated DT / dtbTool path | FIXED-SOURCE | `test_kernel_dtb_contract`; `vendor/lineage build/tasks/kernel.mk` `$(error)` requirement re-read |
| V-09 | Dead board vars removed (TARGET_INIT_VENDOR_LIB etc.) | FIXED-SOURCE | `test_dead_boardconfig_vars_removed` |
| V-10 | sensors@1.0-impl + service + sensors.msm8916 packaged | FIXED-SOURCE | `test_sensors_service_packaged` |
| V-11 | set_baseband direct exec + shebang + qti_init_shell_exec label | FIXED-SOURCE | `test_set_baseband_contract` |
| V-12 | thermal-engine service defined | FIXED-SOURCE | `test_thermal_engine_service` |
| V-13 | ueventd no duplicate /dev entries | FIXED-SOURCE | `test_ueventd_no_duplicate_entries` |
| V-14 | Removed modules (libbt-vendor/keystore.msm8916/librmnetctl/libcnefeatureconfig) stay unreferenced | FIXED-SOURCE | grep clean across device.mk/lineage_A33.mk/BoardConfig/rc files |
| V-15 | libinit_msm8916 dead on Q (zero vendor_load_properties call sites) | PASS | `LineageOS/android_system_core` lineage-17.1 read this session (vendor_init weak stub) |
| V-16 | libinit_msm8916 unpackaged; static 1 GB dalvik block present (D-O1-18) | FIXED-SOURCE | `test_libinit_msm8916_not_packaged`, `test_dalvik_heap_static_1gb_profile` |
| V-17 | Audio/display/media provider chain pinned to `lineage-17.1-caf-msm8916` | FIXED-SOURCE | `test_media_hal_repos_pinned_to_caf_msm8916`; branch module listings fetched this session |
| V-18 | Full 12-module OMX set buildable on caf branch | FIXED-SOURCE | mm-core/mm-video-v4l2/vidc module names read from `lineage-17.1-caf-msm8916` |
| V-19 | FMRadio + lineage interfaces repos added at `lineage-17.1` | FIXED-SOURCE | `test_extra_lineage_dependency_repos` |
| V-20 | file_contexts labels cover packaged HIDL services (light/usb/set_baseband) | FIXED-SOURCE | `test_file_contexts_matches_packaged_hidl_services`; bp `relative_install_path: "hw"` verified |
| V-21 | Device sepolicy has no undefined type references | PASS | static scan (types/attrs/macros/classes/perms) — only undefined symbol was `qemu_hw_mainkeys_prop`, now removed |
| V-22 | No duplicate type declarations device↔legacy↔platform | PASS | static scan over all `.te` files of device + sepolicy-legacy + system_sepolicy |
| V-23 | file_contexts keys unique and non-conflicting with legacy/platform | PASS | static scan (exact-key + per-label comparison) |
| V-24 | SELinux policy **compiles** (checkpolicy/vintf) | BLOCKED | no Android build environment in sandbox |
| V-25 | VINTF manifest/matrix assembly passes | BLOCKED | requires build; manifest↔packages mapping verified statically |
| V-26 | Blob inventory reproduced (247 entries, 34 missing) | PASS | `docs/audit/vendor_blob_inventory.csv` + `vendor_blob_missing.txt` regenerated this session |
| V-27 | Bluetooth 1.0 HAL provider exists | FAILED | `hardware/qcom/bt` lineage-17.1 has no msm8916 dir; blobs absent (D-O1-08) |
| V-28 | Camera per-sensor support blobs present | FAILED | 26 camera rows MISSING (D-O1-09) |
| V-29 | Widevine L3 / perfd / EAP-proxy blobs present | FAILED | MISSING rows (D-O1-10) |
| V-30 | A33f unit RAM size | PASS (user-confirmed) | owner reports the physical device is **1 GB RAM / 16 GB storage** (A33f/Neo 7); 1 GB profile applied (D-O1-18) |
| V-31 | Kernel board-ID 15399 / A37f board name in kernel sources | REPORTED-PASS | verified in an earlier session against `yashraj22/kernel_oppo_A37f` (tarball no longer in sandbox); recorded in C7/G0 docs |
| V-32 | Boot-image offsets match stock A33f `boot.img` | BLOCKED | needs the real boot.img (unpack) or device; BoardConfig values documented in `O1_BOARD_BOOT_AUDIT.md` |
| V-33 | Kernel builds from `yashraj22/kernel_oppo_A37f` with pinned config | BLOCKED | no build environment; defconfig/module flags verified statically |
| V-34 | Device boots with phase-3 + O1 fixes | BLOCKED | no device |
| V-35 | Host regression suite green | PASS | 32/32 tests OK (21 before O1 → 28 → 29 → 32 through scan rounds) |
| V-36 | PR #2 open, mergeable, **not merged** | PASS | `gh pr view` state OPEN/MERGEABLE; merged on 2026-12-03 with explicit approval (`d526ee7`) |
| V-37 | No module/blob duplicate-install collisions | PASS (post-fix) | full scan of 92 packaged modules vs 492 vendor copy dests; `test_no_module_blob_install_collisions` (D-O1-12) |
| V-38 | rc service binaries all have providers | PASS | 13/13 services: 10 blob copy rules + set_baseband/charger/wcnss_service modules (scan S-07) |
| V-39 | `manifest.xml` schema-valid (Q libvintf XSD) | PASS | lxml XMLSchema validation against AOSP-era `hal_manifest.xsd` |
| V-40 | `compatibility_matrix.xml` schema-valid | PASS | lxml XMLSchema validation |
| V-41 | SELinux macro layer fully resolved | PASS | every macro invoked by device `.te` defined in platform/legacy macro files (scan S-04) |
| V-42 | file_contexts regexes compile / config.fs structure | PASS | scan S-05/S-06 |
| V-43 | `rild` daemon packaged | PASS | platform-provided: AOSP Q `telephony_vendor.mk` `PRODUCT_PACKAGES := rild`, inherited via `full_base_telephony.mk` chain; `test_rild_provided_by_platform_inheritance` (D-O1-14 closed as false positive) |
| V-44 | Blob recovery from alternate public trees | FIXED-SOURCE (9/34) | `vendor/oppo-alt` supplement added; coverage 222/247 (90%); 24 blobs remain unobtainable (D-O1-17) |
| V-45 | Manifest declares only provided QTI HALs | FIXED-SOURCE | cryptfshw/perf/iop trimmed; `test_unprovidable_qti_hal_entries_trimmed` (D-O1-15/16) |
| V-46 | Memory profile matches the physical device (1 GB) | FIXED-SOURCE | 1 GB dalvik branch + zram 512 MB + swappiness 100; `test_dalvik_heap_static_1gb_profile`, `test_swap_and_sensor_contracts`; on-device stability NOT-TESTED (D-O1-18) |

## Explicit non-claims

- No claim is made that an Android build, SELinux compile, VINTF assembly, OTA packaging, or
  device boot has been performed — every such row is BLOCKED/NOT-TESTED/FAILED, never PASS.
- `PASS` above is limited to host-reproducible source contracts and this-session reproduction
  of historical git/branch claims.
