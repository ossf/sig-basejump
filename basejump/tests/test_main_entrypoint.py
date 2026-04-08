"""Regression tests for top-level launcher execution.

Short description:
    Verifies that running `python main.py -h` from repository root works end-to-end.

Inputs:
    - None
Outputs:
    - unittest assertions
CalledBy:
    - pytest
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


class MainEntrypointRegressionTests(unittest.TestCase):
    """Guards for repository-root launcher invocation behavior."""

    def test_python_main_py_help_exits_cleanly(self) -> None:
        """Ensure `python main.py -h` launches and exits successfully.

        Short description:
            Executes the real launcher in a subprocess to confirm import
            resolution and argparse help behavior remain valid.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """

        repo_root = Path(__file__).resolve().parents[2]
        command = [sys.executable, "main.py", "-h"]

        result = subprocess.run(
            command,
            cwd=repo_root,
            text=True,
            capture_output=True,
            timeout=20,
            check=False,
        )

        combined_output = f"{result.stdout}\n{result.stderr}"
        self.assertEqual(
            result.returncode,
            0,
            msg=(
                "Expected `python main.py -h` to exit cleanly. "
                f"Return code: {result.returncode}\nOutput:\n{combined_output}"
            ),
        )
        self.assertIn("--repo", combined_output)

    def test_python_main_py_no_args_wizard_exits_cleanly(self) -> None:
        """Ensure `python main.py` launches wizard and exits with option 3.

        Short description:
            Executes the real launcher in a subprocess and feeds wizard menu
            input to verify default no-arg behavior remains usable.

        Inputs:
            - None
        Outputs:
            - None
        CalledBy:
            - unittest runner
        """

        repo_root = Path(__file__).resolve().parents[2]
        command = [sys.executable, "main.py"]

        result = subprocess.run(
            command,
            cwd=repo_root,
            input="3\n",
            text=True,
            capture_output=True,
            timeout=20,
            check=False,
        )

        combined_output = f"{result.stdout}\n{result.stderr}"
        self.assertEqual(
            result.returncode,
            0,
            msg=(
                "Expected `python main.py` to exit cleanly via wizard option 3. "
                f"Return code: {result.returncode}\nOutput:\n{combined_output}"
            ),
        )
        self.assertIn("Select scan mode", combined_output)


if __name__ == "__main__":
    unittest.main()
