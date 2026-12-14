"""WP02-BUG-02: conservative RDFLib compatibility boundary (VS-DOC-03)."""
import unittest
from rdflib import Graph
from rdflib.plugins.parsers.notation3 import BadSyntax
from ddta_workspace.document_regions import TurtleRegion
from ddta_workspace.source_index import parse_issue
from ddta_workspace.positions import position


class ParseIssueTests(unittest.TestCase):
    """Reject unverifiable positions and preserve Unicode coordinates."""

    def test_p09_mismatched_source(self) -> None:
        """A different parser buffer cannot identify a position in this region."""
        error = BadSyntax('', 0, 'old', 1, 'reason')
        self.assertIsNone(parse_issue(error, TurtleRegion('new', 0, 3)))

    def test_p10_invalid_offsets(self) -> None:
        """Out-of-range, inconsistent, boolean and CRLF interior offsets fail closed."""
        text = 'a\r\nb'
        region = TurtleRegion(text, 0, len(text))
        for line, index in [(0, -1), (1, 5), (0, 3), (0, True), (0, 2)]:
            with self.subTest(line=line, index=index):
                self.assertIsNone(parse_issue(BadSyntax('', line, text, index, 'reason'), region))

    def test_p11_reason_and_range(self) -> None:
        """A real exception retains its reason and exact character start."""
        text = '@prefix ex: <urn:ex:> .\nex:s ex:p "è😀" ; unknown:p 1 .'
        region = TurtleRegion(text, 8, 8 + len(text))
        try:
            Graph().parse(data=text, format='turtle')
        except BadSyntax as error:
            issue = parse_issue(error, region)
        else:
            self.fail('Expected real BadSyntax')
        self.assertIsNotNone(issue)
        start = 8 + text.index('unknown:p')
        self.assertEqual(issue.span, (start, start + 1))
        self.assertIn('unknown:', issue.reason)

    def test_p12_no_usable_contract(self) -> None:
        """Unknown exceptions or incompatible argument layouts stay unlocated."""
        region = TurtleRegion('abc', 0, 3)
        self.assertIsNone(parse_issue(ValueError('unknown'), region))
        error = BadSyntax('', 0, 'abc', 1, 'reason')
        error.args = ('changed layout',)
        self.assertIsNone(parse_issue(error, region))
        self.assertIsNone(parse_issue(BadSyntax('', 0, 'abc', 1, ''), region))

    def test_p13_eof_and_unicode_range(self) -> None:
        """EOF is a point; a non-BMP character occupies two UTF-16 units."""
        text = '😀'
        region = TurtleRegion(text, 0, len(text))
        issue = parse_issue(BadSyntax('', 0, text, 0, 'reason'), region)
        self.assertEqual(issue.span, (0, 1))
        self.assertEqual(position(text, issue.span[1]), {'line': 0, 'character': 2})
        eof = parse_issue(BadSyntax('', 0, text, 1, 'reason'), region)
        self.assertEqual(eof.span, (1, 1))
