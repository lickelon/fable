import unittest
from unittest.mock import patch

from fable.cli import main


class CliTest(unittest.TestCase):
    def test_no_args_prints_help(self):
        with patch("sys.stdout") as stdout:
            code = main([])

        self.assertEqual(code, 0)
        self.assertTrue(stdout.write.called)


if __name__ == "__main__":
    unittest.main()
