import json

from aven.device_profile import DeviceProfileStore


def test_device_profile_uses_conservative_defaults_for_low_cpu_device(tmp_path, monkeypatch):
    monkeypatch.setattr("aven.device_profile.os.cpu_count", lambda: 2)
    monkeypatch.setattr("aven.device_profile.platform.system", lambda: "Linux")
    monkeypatch.setattr("aven.device_profile.platform.machine", lambda: "aarch64")

    path = tmp_path / "device_profile.json"
    profile = DeviceProfileStore(path).load_or_create()

    assert profile.tier == "low"
    assert profile.cpu_cores == 2
    assert profile.search_max_results == 3
    assert profile.cache_age_seconds == 12 * 60 * 60
    assert profile.localhost_enabled is True
    assert json.loads(path.read_text(encoding="utf-8"))["tier"] == "low"


def test_device_profile_preserves_saved_values_and_toggles_localhost(tmp_path, monkeypatch):
    monkeypatch.setattr("aven.device_profile.os.cpu_count", lambda: 12)
    path = tmp_path / "device_profile.json"
    store = DeviceProfileStore(path)

    first = store.load_or_create()
    toggled = store.toggle_localhost()
    loaded = store.load_or_create()

    assert first.tier == "high"
    assert toggled.localhost_enabled is False
    assert loaded.localhost_enabled is False
    assert loaded.search_max_results == first.search_max_results
