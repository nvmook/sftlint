import json
import unittest

from sftlint import lint


def row(*pairs):
    return json.dumps({"messages": [{"role": r, "content": c} for r, c in pairs]})


class LintTest(unittest.TestCase):
    def problems(self, *lines):
        return " | ".join(p for _, p in lint(lines)[1])

    def test_valid(self):
        self.assertEqual(self.problems(row(("user", "привет"), ("assistant", "привет"))), "")

    def test_bad_json(self):
        self.assertIn("битый JSON", self.problems("{oops"))

    def test_duplicate(self):
        line = row(("user", "a"), ("assistant", "b"))
        self.assertIn("дубликат строки 1", self.problems(line, line))

    def test_broken_code(self):
        line = row(("user", "код"), ("assistant", "```python\ndef f(:\n```"))
        self.assertIn("ошибка в Python-коде", self.problems(line))

    def test_roles(self):
        self.assertIn("подряд", self.problems(row(("user", "a"), ("user", "b"))))


if __name__ == "__main__":
    unittest.main()
