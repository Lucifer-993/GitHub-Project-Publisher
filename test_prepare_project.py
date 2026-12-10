import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_project


class PrepareProjectTests(unittest.TestCase):
    def test_preview_finds_missing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text("print('hello')\n", encoding="utf-8")
            report = prepare_project.inspect_project(root, "MIT")
            missing = {item["path"] for item in report["missing"]}
            self.assertIn("README.md", missing)
            self.assertIn("LICENSE", missing)

    def test_secret_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "settings.py").write_text(
                'api_key = "secret-value-that-is-long"\n',
                encoding="utf-8",
            )
            report = prepare_project.inspect_project(root, "MIT")
            self.assertTrue(report["findings"])

    def test_mit_license_is_generated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prepare_project.create_selected_files(root, "MIT", "Example Owner", "2026")
            license_text = (root / "LICENSE").read_text(encoding="utf-8")
            self.assertIn("MIT License", license_text)
            self.assertIn("Example Owner", license_text)

    def test_project_detection_and_github_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
            detected = prepare_project.detect_project(root)
            prepare_project.create_github_files(root, "Demo", "Demo project", ["python"], True)
            self.assertIn("Python", detected["languages"])
            self.assertTrue((root / ".github" / "workflows" / "validate.yml").exists())
            self.assertTrue((root / "README.md").exists())


if __name__ == "__main__":
    unittest.main()
