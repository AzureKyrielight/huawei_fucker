import builtins
from types import SimpleNamespace

import config


def test_interactive_settings_are_removed_on_cleanup(monkeypatch, capsys):
    answers = iter(["qwen3.8-flash", "https://llm.example/v1"])
    monkeypatch.setattr(config, "getpass", lambda prompt: "fake-test-key")
    monkeypatch.setattr(builtins, "input", lambda prompt: next(answers))
    monkeypatch.setattr(
        config.sys,
        "stdin",
        SimpleNamespace(isatty=lambda: True)
    )

    config.Settings.configure_interactively()

    assert config.Settings.LLM_API_KEY == "fake-test-key"
    assert config.Settings.LLM_MODEL_ID == "qwen3.8-flash"
    assert config.Settings.LLM_BASE_URL == "https://llm.example/v1"
    assert config.os.environ["LLM_API_KEY"] == "fake-test-key"
    assert "fake-test-key" not in capsys.readouterr().out

    config.Settings.clear_runtime_config()

    assert config.Settings.LLM_API_KEY is None
    assert "LLM_API_KEY" not in config.os.environ
    assert "LLM_MODEL_ID" not in config.os.environ
    assert "LLM_BASE_URL" not in config.os.environ
