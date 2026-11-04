import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv
from pathlib import Path


@unittest.skipUnless(os.name == "nt", "Windows batch launcher")
class LauncherTests(unittest.TestCase):
    def test_environment_precedence_anchored_directory_and_exit_status(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "project with spaces"
            project.mkdir()
            outside = Path(temporary) / "another directory"
            outside.mkdir()
            launcher = project / "run_app.bat"
            shutil.copyfile(Path(__file__).resolve().parents[1] / "run_app.bat", launcher)
            (project / "app.py").write_text(
                "import json, os, sys\n"
                "print('LAUNCHER_RESULT=' + json.dumps({'executable': sys.executable, 'cwd': os.getcwd()}))\n"
                "raise SystemExit(int(os.environ.get('LAUNCHER_TEST_EXIT', '0')))\n",
                encoding="utf-8",
            )
            builder = venv.EnvBuilder(with_pip=False, symlinks=False)
            builder.create(project / ".venv")
            builder.create(project / "venv")
            comspec = os.environ.get("COMSPEC", "cmd.exe")

            def run_launcher(exit_code):
                environment = dict(os.environ, LAUNCHER_TEST_EXIT=str(exit_code))
                result = subprocess.run(
                    f'"{comspec}" /d /s /c ""{launcher}""',
                    cwd=outside, env=environment, input="\n", text=True,
                    capture_output=True, timeout=30,
                )
                payload = next(line.removeprefix("LAUNCHER_RESULT=")
                               for line in result.stdout.splitlines()
                               if line.startswith("LAUNCHER_RESULT="))
                return result.returncode, json.loads(payload)

            exit_code, payload = run_launcher(37)
            self.assertEqual(exit_code, 37)
            self.assertEqual(Path(payload["executable"]), project / "venv" / "Scripts" / "python.exe")
            self.assertEqual(Path(payload["cwd"]), project)

            # Disable only the fixture redirectors, never the real project environment.
            (project / "venv" / "Scripts" / "python.exe").rename(project / "venv" / "Scripts" / "disabled.exe")
            exit_code, payload = run_launcher(0)
            self.assertEqual(exit_code, 0)
            self.assertEqual(Path(payload["executable"]), project / ".venv" / "Scripts" / "python.exe")

            (project / ".venv" / "Scripts" / "python.exe").rename(project / ".venv" / "Scripts" / "disabled.exe")
            exit_code, payload = run_launcher(0)
            self.assertEqual(exit_code, 0)
            self.assertEqual(Path(payload["executable"]), Path(shutil.which("python")))


if __name__ == "__main__":
    unittest.main()
