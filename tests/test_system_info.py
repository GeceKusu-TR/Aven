from aven.banner import render_startup_panel
from aven.system_info import (
    collect_startup_capabilities,
    collect_system_info,
    render_system_info,
)


def test_system_snapshot_exposes_portable_runtime_fields():
    info = collect_system_info()

    assert info.platform
    assert info.python
    assert info.terminal
    assert info.cpu
    assert info.web
    assert not hasattr(info, "model")


def test_system_snapshot_render_omits_model_label():
    rendered = render_system_info(collect_system_info(), version="5.0", color=False)

    assert "Aven 5.0" in rendered
    assert "Web:" in rendered
    assert "Model:" not in rendered


def test_startup_capabilities_report_real_local_components():
    capabilities = collect_startup_capabilities(
        command_finder=lambda command: "termux" in command
    )

    labels = {capability.label for capability in capabilities}
    assert {"Yerel hafıza", "Ağ & arama", "Ses motoru", "Güvenlik kalkanı"} <= labels
    assert all(capability.state for capability in capabilities)
    audio = next(capability for capability in capabilities if capability.label == "Ses motoru")
    assert audio.state == "HAZIR"


def test_startup_panel_surfaces_capabilities_without_fake_model_status():
    panel = render_startup_panel(version="6.0", color=False, terminal_width=100)

    assert "Aven 6.0" in panel
    assert "YEREL HAFIZA" in panel
    assert "AĞ & ARAMA" in panel
    assert "GÜVENLİK KALKANI" in panel
    assert "100% // HAZIR" in panel
    assert "Model:" not in panel
