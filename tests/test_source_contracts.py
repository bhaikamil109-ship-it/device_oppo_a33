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
        self.assertNotIn("/sys/module/zswap/", init)
        self.assertNotIn("/sys/kernel/mm/ksm/", init)
        self.assertIn("/dev/block/zram0", read("rootdir/etc/fstab.qcom"))
        self.assertEqual(read("configs/sensors/_hals.conf").strip(), "sensors.msm8916.so")
        self.assertIn("LOCAL_MODULE := sensors.$(TARGET_BOARD_PLATFORM)", read("sensors/Android.mk"))


if __name__ == "__main__":
    unittest.main()
