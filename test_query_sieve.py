import subprocess
import sys
import unittest
from pathlib import Path

from query_sieve import clean_url


ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "query_sieve.py"


class CleanUrlTests(unittest.TestCase):
    def test_removes_only_selected_keys_and_preserves_other_fields(self):
        source = "https://shop.example/item?a=1&utm_source=letter&x=%2f&a=2#details"
        self.assertEqual(
            clean_url(source, {"utm_source"}),
            "https://shop.example/item?a=1&x=%2f&a=2#details",
        )

    def test_decodes_percent_escapes_and_plus_in_key_for_matching(self):
        self.assertEqual(
            clean_url("https://example.test/?utm%5Fsource=x&keep=1", {"utm_source"}),
            "https://example.test/?keep=1",
        )
        self.assertEqual(
            clean_url("https://example.test/?campaign+id=x&keep=1", {"campaign id"}),
            "https://example.test/?keep=1",
        )

    def test_exact_case_by_default_and_optional_casefold(self):
        url = "https://example.test/?UTM_Source=1&utm_source=2"
        self.assertEqual(clean_url(url, {"utm_source"}), "https://example.test/?UTM_Source=1")
        self.assertEqual(clean_url(url, {"utm_source"}, ignore_case=True), "https://example.test/")

    def test_preserves_blank_values_duplicate_fields_and_order(self):
        self.assertEqual(
            clean_url("https://example.test/?a=&tag=one&tag=two&b=3", {"tag"}),
            "https://example.test/?a=&b=3",
        )

    def test_empty_result_query_and_fragment(self):
        self.assertEqual(
            clean_url("https://example.test/path?utm_source=x#frag", {"utm_source"}),
            "https://example.test/path#frag",
        )

    def test_malformed_utf8_key_is_kept_safely(self):
        self.assertEqual(
            clean_url("https://example.test/?%FF=x&utm_source=y", {"utm_source"}),
            "https://example.test/?%FF=x",
        )

    def test_rejects_relative_non_http_and_whitespace(self):
        for value in ("/path?utm_source=x", "ftp://example.test/?utm_source=x", "https://example.test/a b"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                clean_url(value, {"utm_source"})

    def test_rejects_invalid_port_or_authority(self):
        for value in ("https://example.test:bad/?x=1", "https://[broken/?x=1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                clean_url(value, {"x"})


class CliTests(unittest.TestCase):
    def run_cli(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], input=input_text,
            text=True, capture_output=True, check=False,
        )

    def test_cli_arguments(self):
        result = self.run_cli(
            "--remove", "utm_source", "--remove", "ref",
            "https://example.test/?a=1&utm_source=x&ref=y#top",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "https://example.test/?a=1#top\n")

    def test_cli_stdin(self):
        result = self.run_cli("--remove", "utm_source", input_text="https://example.test/?utm_source=x&ok=1\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "https://example.test/?ok=1\n")

    def test_cli_invalid_input_produces_no_partial_stdout(self):
        result = self.run_cli(
            "--remove", "utm_source", "https://example.test/?utm_source=x", "not-a-url"
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("absolute HTTP(S)", result.stderr)


if __name__ == "__main__":
    unittest.main()
