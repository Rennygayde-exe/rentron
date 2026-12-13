"""Free-space check and image pruning helpers used by the release scripts."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"
HELPER = DEPLOY / "image_hygiene.sh"
REPO = "ghcr.io/themilitaryhub/rentron"
A, B, C, D = ("a" * 40, "b" * 40, "c" * 40, "d" * 40)


@unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("bash"), "requires Linux Bash")
class ImageHygieneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.log = self.dir / "docker.log"

    def tearDown(self):
        self.tmp.cleanup()

    def fake_docker(self, images, in_use=()):
        listing = "\\n".join(images)
        busy = " ".join(in_use)
        script = self.dir / "docker"
        script.write_text(
            "#!/bin/bash\n"
            f'echo "$*" >> "{self.log}"\n'
            'if [ "$1" = images ]; then printf "' + listing + '\\n"; exit 0; fi\n'
            'if [ "$1" = rmi ]; then\n'
            f'  for b in {busy}; do [ "$2" = "$b" ] && exit 1; done\n'
            "  exit 0\n"
            "fi\n"
            "exit 0\n",
            encoding="utf-8",
        )
        script.chmod(0o755)

    def run_bash(self, snippet, **env):
        return subprocess.run(
            ["bash", "-c", f'set -Eeuo pipefail; source "{HELPER}"; {snippet}'],
            env={**os.environ, "PATH": f"{self.dir}:{os.environ['PATH']}", **env},
            capture_output=True, text=True, check=False,
        )

    def docker_calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_prune_keeps_current_and_previous_and_ignores_other_images(self):
        self.fake_docker([
            f"{REPO}:dev-sha-{A}", f"{REPO}:dev-sha-{B}", f"{REPO}:dev-sha-{C}",
            f"{REPO}:sha-{D}", f"{REPO}:latest", "ghcr.io/other/app:sha-" + A,
        ])
        result = self.run_bash(f'prune_rentron_images "{REPO}:dev-sha-{A}" "{REPO}:dev-sha-{B}"')
        self.assertEqual(result.returncode, 0, result.stderr)
        removed = sorted(c.split()[1] for c in self.docker_calls() if c.startswith("rmi"))
        self.assertEqual(removed, [f"{REPO}:dev-sha-{C}", f"{REPO}:sha-{D}"])
        self.assertFalse(any("-f" in c.split() or "--force" in c for c in self.docker_calls()))
        self.assertIn("removed 2", result.stdout)

    def test_prune_tolerates_images_in_use(self):
        self.fake_docker([f"{REPO}:sha-{A}", f"{REPO}:sha-{C}"], in_use=[f"{REPO}:sha-{C}"])
        result = self.run_bash(f'prune_rentron_images "{REPO}:sha-{A}"; echo after')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("removed 0", result.stdout)
        self.assertIn("1 still in use", result.stdout)
        self.assertIn("after", result.stdout)

    def test_prune_uses_configured_docker_command(self):
        wrapper = self.dir / "fakesudo"
        wrapper.write_text(f'#!/bin/bash\necho "sudo $*" >> "{self.log}"\nexec "$@"\n', encoding="utf-8")
        wrapper.chmod(0o755)
        self.fake_docker([f"{REPO}:sha-{C}"])
        result = self.run_bash("prune_rentron_images", RENTRON_DOCKER="fakesudo docker")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"sudo docker rmi {REPO}:sha-{C}", self.docker_calls())

    def test_free_space_check_passes_and_fails_clearly(self):
        ok = self.run_bash("require_free_space 0", RENTRON_DOCKER_DATA_PATHS=str(self.dir))
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        short = self.run_bash("require_free_space 999999", RENTRON_DOCKER_DATA_PATHS=str(self.dir))
        self.assertNotEqual(short.returncode, 0)
        self.assertIn("Not enough disk space", short.stdout)
        bad = self.run_bash("require_free_space lots", RENTRON_DOCKER_DATA_PATHS=str(self.dir))
        self.assertNotEqual(bad.returncode, 0)

    def test_release_scripts_check_space_before_pull_and_prune_after_health(self):
        for name, healthy in (("release.sh", "Rentron is healthy"),
                              ("release-dev.sh", "Development bot is healthy")):
            text = (DEPLOY / name).read_text(encoding="utf-8")
            self.assertIn("image_hygiene.sh", text)
            self.assertLess(text.index("require_free_space"), text.index("docker pull"), name)
            self.assertLess(text.index(healthy), text.index('prune_rentron_images "$image" "$old_image"'), name)


if __name__ == "__main__":
    unittest.main()
