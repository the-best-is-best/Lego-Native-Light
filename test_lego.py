"""Run offline checks against a locally built ZIP."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from build_lego import EXE_SHA256, NOTICE_SHA256, ZIP_SHA256, check, verify_modules


class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check(cls.archive, ZIP_SHA256)
        notice = Path(__file__).with_name("NOTICE.txt")
        check(notice, NOTICE_SHA256)
        cls.notices = notice.read_bytes()

    def test_help(self):
        with tempfile.TemporaryDirectory() as folder, ZipFile(self.archive) as archive:
            self.assertEqual(archive.namelist(), ["LICENSE", "lego.exe"])
            self.assertIn(archive.read("LICENSE"), self.notices)
            exe = Path(archive.extract("lego.exe", folder))
            check(exe, EXE_SHA256)
            dns = subprocess.check_output([exe, "dnshelp"], text=True, timeout=20)
            self.assertRegex(dns, r"Supported DNS providers:\s+More information:")
            help_text = subprocess.check_output([exe, "run", "--help"], text=True, timeout=20)
            for flag in ("--http ", "--pfx ", "--pfx.format ", "LEGO_PFX_PASSWORD", "RSA3072", "SHA256"):
                self.assertIn(flag, help_text)

    def test_notices(self):
        head, *parts = re.split(rb"^===== \[(\d+)\] =====\n", self.notices, flags=re.M)
        bodies = dict(zip(parts[::2], parts[1::2]))
        refs = re.findall(rb"^\[(\d+)\] .+ \| ([a-f0-9]{64})$", head, re.M)
        self.assertEqual(set(bodies), {key for key, _ in refs})
        for key, digest in refs:
            self.assertIn(digest, [hashlib.sha256(bodies[key][:-n]).hexdigest().encode() for n in (1, 2, 3, 4)])
        self.assertIn(ZIP_SHA256.encode(), head)
        self.assertIn(EXE_SHA256.encode(), head)
        self.assertNotIn(b"alibabacloud-go/", head)

    def test_reject_changed_module(self):
        metadata = ZipFile(self.archive).read("lego.exe")
        start = metadata.index(b"mod\tgithub.com/go-acme/lego/v5\t")
        end = metadata.index(b"build\tGOOS=windows", start)
        info = metadata[start:end].decode()
        notices = self.notices.decode()
        verify_modules(info, notices)
        with self.assertRaises(ValueError):
            verify_modules(info.replace("dep\t", "dep\tother/", 1), notices)
        with self.assertRaises(ValueError):
            verify_modules(info.replace("lego_dnslight", "other"), notices)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    PackageTests.archive = parser.parse_args().archive
    unittest.main(argv=[__file__])
