"""Verify preservation of the untrimmed information string."""
import unittest

from ddta_markdown import parse_text


class RawInfoTests(unittest.TestCase):
    def test_raw_and_trimmed_info(self) -> None:
        """Verification: MD-F05:V03."""
        doc = parse_text("``` yaml example  \ncontent\n```\n")
        block = doc.find_fenced_blocks(info="yaml example")[0]
        self.assertEqual(block.raw_info, " yaml example  ")
        self.assertEqual(block.info, "yaml example")
