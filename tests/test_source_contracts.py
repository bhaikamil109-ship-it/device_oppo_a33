"""Host-only source regression checks; NOT Android build/runtime validation.

Run: python3 -m unittest discover -s tests -v
No dependencies, vendor blobs, connected phone, or Android checkout required.
"""
import collections
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def make_eval(source, cwd=ROOT):
    return subprocess.check_output(
        ["make", "--no-print-directory", "-s", "-f", "-", "source-contract"],
        input=source, text=True, cwd=cwd, stderr=subprocess.STDOUT,
    ).strip()


class SourceContracts(unittest.TestCase):
    def test_product_identity(self):
        result = make_eval(
            f"include {ROOT}/lineage_A33.mk\n"
            "source-contract:\n"
            "\t@echo '$(PRODUCT_DEVICE)|$(PRODUCT_MODEL)|$(PRODUCT_NAME)|$(TARGET_OTA_ASSERT_DEVICE)'\n"
        )
        # The lunch/product name remains a legacy build alias, not a hardware claim.
        self.assertEqual(result, "A33f|A33f|lineage_A33|A33f")

    def test_device_makefiles_enabled_for_a33f_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "marker.mk"
            marker.write_text("SOURCE_MODULES_INCLUDED := yes\n")
            for device, expected in (("A33f", "yes"), ("A33", ""), ("A33fw", "")):
                with self.subTest(device=device):
                    result = make_eval(
                        f"TARGET_DEVICE := {device}\n"
                        f"my-dir = {ROOT}\n"
                        f"all-makefiles-under = {marker}\n"
                        f"include {ROOT}/Android.mk\n"
                        "source-contract:\n\t@echo '$(SOURCE_MODULES_INCLUDED)'\n"
                    )
                    self.assertEqual(result, expected)

    def test_a33f_checkout_and_board_discovery(self):
        # Android 10 core/board_config.mk searches */TARGET_DEVICE/BoardConfig.mk.
        # Exercise that search against the documented checkout layout, not a phone.
        self.assertRegex(read("BoardConfig.mk"), r"(?m)^PLATFORM_PATH := device/oppo/A33f$")
        self.assertIn("inherit-product, device/oppo/A33f/device.mk", read("lineage_A33.mk"))
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "device/oppo/A33f"
            checkout.parent.mkdir(parents=True)
            checkout.symlink_to(ROOT, target_is_directory=True)
            found = subprocess.check_output(
                ["find", "-L", "device", "-maxdepth", "4", "-path", "*/A33f/BoardConfig.mk"],
                cwd=tmp, text=True,
            ).splitlines()
            self.assertEqual(found, ["device/oppo/A33f/BoardConfig.mk"])
            self.assertTrue((checkout / "device.mk").is_file())

    def test_vendor_identity_paths(self):
        self.assertIn("vendor/oppo/A33f/BoardConfigVendor.mk", read("BoardConfig.mk"))
        self.assertIn("vendor/oppo/A33f/A33f-vendor.mk", read("device.mk"))
        for script in ("extract-files.sh", "setup-makefiles.sh"):
            self.assertRegex(read(script), r"(?m)^DEVICE=A33f$")

    def test_legacy_policy_dependency(self):
        deps = json.loads(read("lineage.dependencies"))
        paths = [dep["target_path"] for dep in deps]
        self.assertEqual(len(paths), len(set(paths)))
        legacy = next(dep for dep in deps if dep["target_path"] == "device/qcom/sepolicy-legacy")
        self.assertEqual(legacy["repository"], "LineageOS/android_device_qcom_sepolicy")
        self.assertEqual(legacy["revision"], "lineage-17.1-legacy")
        self.assertFalse((ROOT / "sepolicy_tmp").exists())

    def test_neverallow_override_after_legacy_include(self):
        # A deliberately unsafe upstream fixture checks effective include ordering.
        # This is GNU Make evaluation, NOT SELinux compilation or Android Kati.
        with tempfile.TemporaryDirectory() as tmp:
            policy = Path(tmp) / "device/qcom/sepolicy-legacy/sepolicy.mk"
            policy.parent.mkdir(parents=True)
            policy.write_text("SELINUX_IGNORE_NEVERALLOWS := true\n")
            for variant in ("user", "userdebug", "eng"):
                with self.subTest(variant=variant):
                    result = make_eval(
                        f"TARGET_BUILD_VARIANT := {variant}\n"
                        f"include {ROOT}/BoardConfig.mk\n"
                        "source-contract:\n\t@echo '$(SELINUX_IGNORE_NEVERALLOWS)'\n",
                        cwd=tmp,
                    )
                    self.assertEqual(result, "false")
        self.assertNotIn("androidboot.selinux=permissive", read("BoardConfig.mk"))

    def test_removed_touchpanel_type_has_no_references(self):
        for path in (ROOT / "sepolicy").iterdir():
            if path.is_file():
                self.assertNotRegex(path.read_text(), r"\bproc_touchpanel\b", str(path))

    def test_no_duplicate_product_properties(self):
        props = re.findall(r"^\s*([\w.]+)=([^\s\\]+)", read("device.mk"), re.M)
        counts = collections.Counter(key for key, value in props)
        self.assertEqual({key: n for key, n in counts.items() if n > 1}, {})

    def test_single_sound_monitor_assignment(self):
        self.assertEqual(len(re.findall(
            r"(?m)^AUDIO_FEATURE_ENABLED_SND_MONITOR\s*:=", read("BoardConfig.mk")
        )), 1)

    def test_local_product_copy_sources_exist(self):
        paths = re.findall(r"\$\(LOCAL_PATH\)/([^\s:]+):", read("device.mk"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file())

    def test_xml_well_formedness(self):
        # Syntax only: does not validate VINTF schemas or runtime HAL availability.
        for path in sorted(ROOT.rglob("*.xml")):
            if ".git" not in path.parts:
                with self.subTest(path=str(path.relative_to(ROOT))):
                    ET.parse(path)

    def test_shell_syntax(self):
        for script in ("extract-files.sh", "setup-makefiles.sh"):
            subprocess.run(["bash", "-n", str(ROOT / script)], check=True)

    def test_swap_and_sensor_contracts(self):
        init = read("rootdir/etc/init.target.rc")
        self.assertIn("swapon_all /vendor/etc/fstab.qcom", init)
        self.assertIn("write /sys/block/zram0/comp_algorithm lzo", init)
        # 1 GB device: zram = 50% of RAM, zram-tuned swappiness, no zswap/ksm
        self.assertIn("zramsize=536870912", read("rootdir/etc/fstab.qcom"))
        self.assertIn("write /proc/sys/vm/swappiness 100", init)
        self.assertNotIn("write /proc/sys/vm/swappiness 35", init)
        self.assertNotIn("/sys/module/zswap/", init)
        self.assertNotIn("/sys/kernel/mm/ksm/", init)
        self.assertIn("/dev/block/zram0", read("rootdir/etc/fstab.qcom"))
        self.assertEqual(read("configs/sensors/_hals.conf").strip(), "sensors.msm8916.so")
        self.assertIn("LOCAL_MODULE := sensors.$(TARGET_BOARD_PLATFORM)", read("sensors/Android.mk"))

    def test_fstab_first_stage_mount_contract(self):
        # Android 10 first-stage init mounts /system only from entries with the
        # first_stage_mount flag read from the boot ramdisk (no DT fstab on this
        # device, /vendor is not mounted yet at that point).
        fstab = read("rootdir/etc/fstab.qcom")
        self.assertRegex(fstab, r"(?m)^/dev/block/bootdevice/by-name/system\s+/system\s+ext4\s+\S+\s+wait,first_stage_mount$")
        self.assertNotRegex(fstab, r"(?m)^/dev/block/bootdevice/by-name/system\s+/system\s+ext4\s+\S+\s+wait,recoveryonly$")
        self.assertIn(
            "$(LOCAL_PATH)/rootdir/etc/fstab.qcom:$(TARGET_COPY_OUT_RAMDISK)/fstab.qcom",
            read("device.mk"),
        )

    def test_kernel_dtb_contract(self):
        # LineageOS 17.1 (Android 10) has no BOARD_KERNEL_SEPARATED_DT or
        # dtbTool support; the DTB must be appended to the kernel image.
        board = read("BoardConfig.mk")
        self.assertRegex(board, r"(?m)^BOARD_KERNEL_IMAGE_NAME\s*:=\s*Image\.gz-dtb$")
        self.assertNotRegex(board, r"(?m)^BOARD_KERNEL_SEPARATED_DT\b")
        self.assertNotRegex(board, r"(?m)^TARGET_CUSTOM_DTBTOOL\b")

    def test_sensors_service_packaged(self):
        self.assertIn("android.hardware.sensors@1.0-service", read("device.mk"))

    def test_no_unprovidable_modules(self):
        # These PRODUCT_PACKAGES entries have no source module in the platform
        # and no blob entry in the declared vendor dependency set.
        device_mk = read("device.mk")
        for missing in ("libbt-vendor", "libcnefeatureconfig", "librmnetctl", "keystore.msm8916"):
            self.assertNotRegex(device_mk, r"(?m)^\s+%s\s*\\?$" % re.escape(missing), missing)

    def test_set_baseband_contract(self):
        # /vendor/bin/sh does not exist on Android 10; init must exec the
        # labeled script directly so it transitions to qti_init_shell.
        init = read("rootdir/etc/init.qcom.rc")
        self.assertIn("service set_baseband /system/vendor/bin/set_baseband.sh", init)
        self.assertNotIn("/vendor/bin/sh", init)
        self.assertIn("#!/system/bin/sh", read("rootdir/etc/set_baseband.sh"))
        self.assertIn("/system/vendor/bin/set_baseband\\.sh", read("sepolicy/file_contexts"))
        # O1: gsm.* maps to radio_prop and sepolicy-legacy common/init_shell.te
        # already grants set_prop(qti_init_shell, radio_prop); the device-side
        # duplicate rule was removed, so it must stay absent.
        te = re.sub(r"#.*$", "", read("sepolicy/init_shell.te"), flags=re.M)
        self.assertNotIn("set_prop(qti_init_shell, radio_prop)", te)

    def test_thermal_engine_service(self):
        self.assertIn("service thermal-engine /system/vendor/bin/thermal-engine", read("rootdir/etc/init.qcom.rc"))

    def test_dead_boardconfig_vars_removed(self):
        board = read("BoardConfig.mk")
        for dead in ("TARGET_INIT_VENDOR_LIB", "TARGET_PLATFORM_DEVICE_BASE", "DEVICE_MATRIX_FILE"):
            self.assertNotRegex(board, r"(?m)^%s\s*[:?+]?=" % re.escape(dead), dead)

    def test_ueventd_no_duplicate_entries(self):
        entries = re.findall(r"(?m)^(/dev/\S+)\s", read("rootdir/etc/ueventd.qcom.rc"))
        self.assertEqual({e: n for e, n in collections.Counter(entries).items() if n > 1}, {})

    # ---- O1 re-audit (2026-12-02): regression contracts for newly fixed
    # defects; see docs/audit/O1_DEFECT_REGISTER.md ----

    def test_dalvik_heap_static_1gb_profile(self):
        # Q init never calls vendor_load_properties(), so the 1 GB branch of
        # the removed libinit_msm8916 must be replicated statically. Hardware
        # ground truth (user-confirmed): the A33f unit is a 1 GB RAM device,
        # so is2GB() (totalram > 1 GiB) is false and the CAF 1 GB profile
        # applies: 128m/256m/512k, bg_apps_limit 9.
        mk = read("device.mk")
        for prop, value in (("dalvik.vm.heapstartsize", "16m"),
                            ("dalvik.vm.heapgrowthlimit", "128m"),
                            ("dalvik.vm.heapsize", "256m"),
                            ("dalvik.vm.heaptargetutilization", "0.75"),
                            ("dalvik.vm.heapminfree", "512k"),
                            ("dalvik.vm.heapmaxfree", "8m"),
                            ("ro.vendor.qti.sys.fw.bg_apps_limit", "9")):
            self.assertRegex(mk, r"(?m)^\s*%s=%s\s*\\?$" % (re.escape(prop), re.escape(value)), prop)

    def test_libinit_msm8916_not_packaged(self):
        mk = re.sub(r"#.*$", "", read("device.mk"), flags=re.M)
        self.assertNotRegex(mk, r"(?m)^\s+libinit_msm8916\s*(\\|$)")
        # source retained for reference only
        self.assertTrue((ROOT / "init/init_msm8916.cpp").exists())

    def test_media_hal_repos_pinned_to_caf_msm8916(self):
        deps = json.loads(read("lineage.dependencies"))
        by_path = {d["target_path"]: d for d in deps}
        for path, repo in (("hardware/qcom/audio", "LineageOS/android_hardware_qcom_audio"),
                           ("hardware/qcom/display", "LineageOS/android_hardware_qcom_display"),
                           ("hardware/qcom/media", "LineageOS/android_hardware_qcom_media")):
            self.assertEqual(by_path[path]["revision"], "lineage-17.1-caf-msm8916", path)
            self.assertEqual(by_path[path]["repository"], repo, path)
        # the OMX set survives (all buildable on the caf branch)
        mk = read("device.mk")
        for module in ("libOmxCore", "libOmxVdec", "libOmxVdecHevc",
                       "libOmxSwVencHevc", "libOmxVenc", "libOmxVidcCommon",
                       "libstagefrighthw"):
            self.assertRegex(mk, r"(?m)^\s+%s\s*\\?\s*$" % re.escape(module), module)

    def test_no_module_blob_install_collisions(self):
        # The rvvishal vendor makefile copies these prebuilts into the same
        # install paths the source modules would take; packaging both is a
        # fatal duplicate-install build error (O1 full-project scan).
        mk = re.sub(r"#.*$", "", read("device.mk"), flags=re.M)
        for module in ("libmm-omxcore", "libwcnss_qmi"):
            self.assertNotRegex(mk, r"(?m)^\s+%s\s*(\\|$)" % re.escape(module), module)

    def test_extra_lineage_dependency_repos(self):
        deps = json.loads(read("lineage.dependencies"))
        pairs = {(d["repository"], d.get("revision")) for d in deps}
        self.assertIn(("LineageOS/android_packages_apps_FMRadio", "lineage-17.1"), pairs)
        self.assertIn(("LineageOS/android_hardware_lineage_interfaces", "lineage-17.1"), pairs)

    def test_file_contexts_matches_packaged_hidl_services(self):
        ctx = read("sepolicy/file_contexts")
        self.assertIn("/system/vendor/bin/hw/android\\.hardware\\.light@2\\.0-service", ctx)
        self.assertIn("/system/vendor/bin/hw/android\\.hardware\\.usb@1\\.0-service", ctx)
        self.assertIn("/system/vendor/bin/set_baseband\\.sh", ctx)
        # undefined prop type must stay out of device policy
        self.assertNotIn("qemu_hw_mainkeys_prop", read("sepolicy/priv_app.te"))

    def test_init_shell_radio_prop_left_to_legacy(self):
        te = re.sub(r"#.*$", "", read("sepolicy/init_shell.te"), flags=re.M)
        self.assertNotIn("set_prop(qti_init_shell, radio_prop)", te)
        self.assertIn("sepolicy-legacy", read("sepolicy/init_shell.te"))

    def test_dead_files_and_foreign_branding_removed(self):
        self.assertFalse((ROOT / "apns-conf.xml").exists())
        self.assertFalse((ROOT / "overlay/packages/apps/Settings/res/values/ancient_strings.xml").exists())
        bdroid = read("bluetooth/bdroid_buildcfg.h")
        self.assertIn('BTM_DEF_LOCAL_NAME   "OPPO A33f"', bdroid)
        self.assertNotIn("Kraft-A6000", bdroid)
        self.assertIn("OPPO A33f", read("overlay/frameworks/base/core/res/res/values/strings.xml"))

    # ---- O1 post-merge scan round 2 (2026-12-02) ----

    def test_rild_provided_by_platform_inheritance(self):
        # AOSP Q telephony_vendor.mk carries PRODUCT_PACKAGES := rild; it is
        # reached through full_base_telephony.mk -> telephony.mk, so the
        # device must keep inheriting full_base_telephony.mk and must NOT
        # re-declare rild (D-O1-14 closed as a false positive).
        self.assertIn("inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk",
                      read("lineage_A33.mk"))

    def test_unprovidable_qti_hal_entries_trimmed(self):
        # cryptfshw service source was deleted upstream, perf/iop are never
        # declared by official msm8916-common, and the vendor tree ships no
        # service binaries for any of them (D-O1-15/D-O1-16).
        root = ET.fromstring(read("manifest.xml"))
        names = [h.findtext("name") for h in root.iter("hal")]
        for banned in ("vendor.qti.hardware.cryptfshw", "vendor.qti.hardware.perf", "vendor.qti.hardware.iop"):
            self.assertNotIn(banned, names, banned)
        self.assertNotRegex(re.sub(r"#.*$", "", read("device.mk"), flags=re.M),
                            r"(?m)^\s+vendor\.qti\.hardware\.cryptfshw@1\.0-base\s*(\\|$)")

    def test_alt_vendor_blob_supplement(self):
        # D-O1-17: 9 of the 34 missing blobs are recovered from
        # ZChrySA/proprietary_vendor_oppo_a33f (vendor/oppo-alt).
        deps = json.loads(read("lineage.dependencies"))
        alt = [d for d in deps if d["repository"] == "ZChrySA/proprietary_vendor_oppo_a33f"]
        self.assertEqual(len(alt), 1)
        self.assertEqual(alt[0]["target_path"], "vendor/oppo-alt")
        mk = read("device.mk")
        for src in ("bin/btnvtool", "bin/hci_qcomm_init",
                    "etc/firmware/cpp_firmware_v1_1_1.fw",
                    "etc/firmware/cpp_firmware_v1_1_6.fw",
                    "etc/firmware/cpp_firmware_v1_2_0.fw",
                    "vendor/lib/libHevcSwDecoder.so",
                    "vendor/lib/libmmcamera2_q3a_core.so",
                    "vendor/lib/libwvdrm_L3.so",
                    "vendor/lib/libWVStreamControlAPI_L3.so"):
            self.assertIn("vendor/oppo-alt/proprietary/%s:" % src, mk, src)
        # the blob that would collide with the source-built module stays out
        self.assertNotIn("oppo-alt/proprietary/lib/libOmxVdecHevc.so", mk)


if __name__ == "__main__":
    unittest.main()
