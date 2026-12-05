from aven.doctor import Doctor


def test_doctor_reports_runtime_and_web_checks(tmp_path):
    report = Doctor(
        memory_path=tmp_path / "memory.db",
        web_probe=lambda: True,
    ).run()

    assert "Python: hazır" in report
    assert "Web: hazır" in report
    assert "Hafıza: hazır" in report


def test_doctor_reports_unavailable_web_without_faking_success(tmp_path):
    report = Doctor(
        memory_path=tmp_path / "memory.db",
        web_probe=lambda: False,
    ).run()

    assert "Web: eksik" in report
