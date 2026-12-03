import importlib


def test_android_terminal_entry_is_importable():
    module = importlib.import_module("aven.__main__")

    assert callable(module.main)
