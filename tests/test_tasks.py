from pathlib import Path

from aven.tasks import TaskRunner


def test_unknown_task_is_rejected_without_side_effect(tmp_path):
    opened = []
    runner = TaskRunner(opener=opened.append)

    response = runner.propose("program çalıştır kötü-komut")

    assert "izin verilen" in response.lower()
    assert opened == []
    assert runner.has_pending is False


def test_directory_task_requires_approval(tmp_path):
    opened = []
    runner = TaskRunner(opener=opened.append)
    folder = tmp_path / "workspace"
    folder.mkdir()

    proposal = runner.propose(f"klasör aç {folder}")

    assert "onay" in proposal.lower()
    assert opened == []
    assert runner.approve() == f"Klasör açılıyor: {folder.resolve()}"
    assert opened == [folder.resolve()]


def test_reject_clears_pending_directory_task(tmp_path):
    runner = TaskRunner(opener=lambda path: None)
    folder = tmp_path / "workspace"
    folder.mkdir()
    runner.propose(f"klasör aç {folder}")

    response = runner.reject()

    assert "iptal" in response.lower()
    assert runner.has_pending is False


def test_directory_task_rejects_file_and_missing_path(tmp_path):
    runner = TaskRunner(opener=lambda path: None)

    assert "klasör" in runner.propose(f"klasör aç {tmp_path / 'missing'}").lower()
    file_path = tmp_path / "file.txt"
    file_path.write_text("x", encoding="utf-8")
    assert "klasör" in runner.propose(f"klasör aç {file_path}").lower()
    assert runner.has_pending is False
