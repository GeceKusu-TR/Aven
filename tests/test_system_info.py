from aven.system_info import collect_system_info, render_system_info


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
