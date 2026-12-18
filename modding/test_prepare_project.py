# GPL-3.0-or-later. Host-only tests; no game data or Unity installation needed.
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("prepare_project", Path(__file__).with_name("prepare_project.py"))
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.project = self.root / "project"
        for sub in ("Assets", "Packages", "ProjectSettings"):
            (self.project / sub).mkdir(parents=True)
        (self.project / "Packages/manifest.json").write_text('{"dependencies":{}}')
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: " + prep.VERSION)
        for sub in ("converter/TemplateProject/Assets/Editor", "converter/TemplateProject/Assets/TemplateScripts"):
            d = self.repo / sub
            d.mkdir(parents=True)
            (d / "example.cs").write_text("// fixture")

    def test_template_copies_sources_and_marks_workspace(self):
        prep.prepare(self.repo, self.project, "template")
        self.assertTrue((self.project / "Assets/Editor/example.cs").is_file())
        self.assertEqual(json.loads((self.project / ".ori-mod-workspace.json").read_text())["kind"], "template")
        with self.assertRaises(ValueError):
            prep.prepare(self.repo, self.project, "template")

    def test_collision_prevents_copy(self):
        (self.project / "Assets/Editor").mkdir()
        with self.assertRaises(ValueError):
            prep.prepare(self.repo, self.project, "template")
        self.assertFalse((self.project / "Assets/TemplateScripts").exists())

    def test_wrong_version_rejected(self):
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.65f1")
        with self.assertRaises(ValueError):
            prep.prepare(self.repo, self.project, "template")

    def test_runtime_stages_dependencies(self):
        paths = [
            "converter/HybridClrSpike/Assets/Boot/Boot.cs",
            "converter/HybridClrSpike/Assets/Editor/HclrBuild.cs",
            "converter/HybridClrSpike/Assets/Hot/Hot.cs",
            "unity/Assets/OriPort/Platform/Runtime.cs",
            "unity/Assets/OriPort/Compat/Sub/Compat.cs",
            "unity/Assets/OriPort/Android/java/com/example/App.java",
            "unity/Assets/OriPort/Android/AndroidManifest.xml",
            "unity/Assets/OriPort/Android/icon/icon.png",
        ]
        for rel in paths:
            path = self.repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture")
        prep.prepare(self.repo, self.project, "runtime")
        self.assertTrue((self.project / "Assets/OriPortCompat/Sub/Compat.cs").is_file())
        self.assertTrue((self.project / "Assets/OriPortRuntime/OriPort.Runtime.asmdef").is_file())
        self.assertEqual(json.loads((self.project / "Packages/manifest.json").read_text())["dependencies"]["com.code-philosophy.hybridclr"], prep.HYBRID)
        self.assertFalse((self.project / "Assets/StreamingAssets/game").exists())


if __name__ == "__main__":
    unittest.main()
