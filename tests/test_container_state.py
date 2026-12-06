import importlib.util
import shutil
import unittest
from pathlib import Path
from uuid import uuid4


def load_entrypoint():
    path = Path(__file__).resolve().parents[1] / "deploy" / "entrypoint.py"
    spec = importlib.util.spec_from_file_location("rentron_entrypoint", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ContainerStateTests(unittest.TestCase):
    def test_seeds_defaults_once_and_links_source_data_to_state(self):
        root = Path(__file__).resolve().parent / f".tmp_{uuid4().hex}"
        root.mkdir()
        try:
            app = root / "app"
            state = root / "state"
            (app / "defaults" / "data").mkdir(parents=True)
            (app / "defaults" / "data" / "role_menus.json").write_text("[]")
            (app / "responses.json").write_text('{"responses": []}')
            (app / "privacy.md").write_text("policy")

            entrypoint = load_entrypoint()
            entrypoint.prepare_state(app, state)
            self.assertEqual((state / "data" / "role_menus.json").read_text(), "[]")
            self.assertEqual((app / "data" / "role_menus.json").read_text(), "[]")
            self.assertEqual((state / "responses.json").read_text(), '{"responses": []}')
            self.assertEqual((state / "privacy.md").read_text(), "policy")

            (state / "data" / "role_menus.json").write_text("staff-edited")
            (state / "responses.json").write_text("staff-responses")
            entrypoint.prepare_state(app, state)
            self.assertEqual((state / "data" / "role_menus.json").read_text(), "staff-edited")
            self.assertEqual((state / "responses.json").read_text(), "staff-responses")
        finally:
            shutil.rmtree(root)

    def test_application_and_feedback_logs_survive_reinitialization(self):
        root = Path(__file__).resolve().parent / f".tmp_{uuid4().hex}"
        root.mkdir()
        try:
            app = root / "app"
            app.mkdir()
            state = root / "state"
            entrypoint = load_entrypoint()
            entrypoint.prepare_state(app, state)
            (app / "application_errors.log").write_text("application error")
            (app / "feedback_audit.log").write_text("feedback audit")
            entrypoint.prepare_state(app, state)
            self.assertEqual((state / "application_errors.log").read_text(), "application error")
            self.assertEqual((state / "feedback_audit.log").read_text(), "feedback audit")
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
