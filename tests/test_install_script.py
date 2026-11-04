import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(os.name == "nt", "Windows PowerShell installer")
class InstallScriptTests(unittest.TestCase):
    def test_installer_creates_and_reuses_project_environment_without_global_install(self):
        powershell = shutil.which("pwsh") or shutil.which("powershell")
        if not powershell:
            self.skipTest("PowerShell is unavailable")
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "project with spaces"
            project.mkdir()
            installer = project / "install.ps1"
            shutil.copyfile(Path(__file__).resolve().parents[1] / "install.ps1", installer)
            (project / "requirements.txt").write_text("# Empty offline fixture\n", encoding="utf-8")
            ffmpeg = project / "vendor" / "ffmpeg" / "bin" / "ffmpeg.exe"
            ffmpeg.parent.mkdir(parents=True)
            ffmpeg.touch()
            outside = Path(temporary) / "different working directory"
            outside.mkdir()
            environment = dict(os.environ, PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                               PIP_CONFIG_FILE=os.devnull)
            environment.pop("PYTHONHOME", None)
            environment.pop("PYTHONPATH", None)
            environment["PATH"] = os.pathsep.join([
                str(Path(sys.executable).parent), str(Path(sys._base_executable).parent),
                os.environ.get("PATH", ""),
            ])

            def run_installer():
                return subprocess.run(
                    [powershell, "-NoProfile", "-NonInteractive", "-File", str(installer)],
                    cwd=outside, env=environment, capture_output=True, text=True, timeout=60,
                )

            def reported_python(output):
                prefix = "Using Python: "
                return Path(next(line[len(prefix):] for line in output.splitlines()
                                 if line.startswith(prefix)))

            result = run_installer()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            selected = project / "venv" / "Scripts" / "python.exe"
            self.assertTrue(selected.is_file())
            self.assertTrue(reported_python(result.stdout).samefile(selected))

            # Once created, the selected environment must work without PATH Python.
            environment["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
            result = run_installer()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(reported_python(result.stdout).samefile(selected))


if __name__ == "__main__":
    unittest.main()
