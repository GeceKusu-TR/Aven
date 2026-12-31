import json

from aven.developer_mode import DeveloperWorkspace


def test_new_projects_include_reusable_avenius_scaffold(tmp_path):
    workspace = DeveloperWorkspace(tmp_path / "rebuild")

    workspace.init_project("with-avenius")
    project = tmp_path / "rebuild" / "projects" / "with-avenius"

    assert (project / "avenius_engine.py").is_file()
    assert (project / "avenius.py").is_file()
    assert (project / "requirements-avenius.txt").is_file()
    assert (project / "AVENIUS.md").is_file()
    assert (project / "knowledge_base.json").read_text(encoding="utf-8") == "[]\n"
    manifest = json.loads((project / "project.json").read_text(encoding="utf-8"))
    assert manifest["assistant_engine"] == "avenius"


def test_project_init_preserves_existing_knowledge_base(tmp_path):
    workspace = DeveloperWorkspace(tmp_path / "rebuild")
    workspace.init_project("custom")
    project = tmp_path / "rebuild" / "projects" / "custom"
    knowledge = project / "knowledge_base.json"
    knowledge.write_text("custom data\n", encoding="utf-8")

    workspace.init_project("custom")

    assert knowledge.read_text(encoding="utf-8") == "custom data\n"
