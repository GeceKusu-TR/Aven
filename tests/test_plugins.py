import json

import pytest

from aven.plugins import PluginError, PluginRegistry


def test_plugin_registry_loads_metadata_without_importing_code(tmp_path):
    manifest = tmp_path / "net-check.json"
    manifest.write_text(
        json.dumps(
            {
                "name": "net-check",
                "version": "1.0",
                "capabilities": ["netops"],
                "commands": ["dns-check"],
                "providers": ["dns"],
                "description": "NetOps ölçümleri",
            }
        ),
        encoding="utf-8",
    )

    plugins = PluginRegistry(tmp_path).discover()

    assert plugins[0].name == "net-check"
    assert plugins[0].capabilities == ("netops",)
    assert plugins[0].commands == ("dns-check",)
    assert plugins[0].providers == ("dns",)


def test_plugin_registry_rejects_unknown_capabilities(tmp_path):
    (tmp_path / "unsafe.json").write_text(
        json.dumps(
            {
                "name": "unsafe",
                "version": "1.0",
                "capabilities": ["shell"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(PluginError, match="izin"):
        PluginRegistry(tmp_path).discover()
