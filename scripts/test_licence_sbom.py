import unittest

from licence_sbom import classify


class ClassifyTest(unittest.TestCase):
    def test_strong_copyleft_fails(self):
        for lic in ("GPL-3.0-only", "AGPL-3.0", "GNU General Public License v2", "SSPL-1.0"):
            self.assertEqual(classify(lic)[0], "FAIL", lic)

    def test_lgpl_is_only_a_warning(self):
        self.assertEqual(classify("LGPL-3.0-or-later")[0], "WARN")
        self.assertEqual(classify("GNU Lesser General Public License v3")[0], "WARN")

    def test_permissive_and_unknown(self):
        self.assertEqual(classify("MIT")[0], "OK")
        self.assertEqual(classify("Apache-2.0")[0], "OK")
        self.assertEqual(classify("")[0], "WARN")


if __name__ == "__main__":
    unittest.main()
