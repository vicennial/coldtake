import json
import os
import sys
from pathlib import Path

from coldtake.providers import GeminiProvider, Route


def test_gemini_provider_runs_without_user_tools_or_mcp(tmp_path, monkeypatch):
    user_dir = Path.home() / ".gemini"
    user_dir.mkdir()
    (user_dir / "settings.json").write_text('{"mcpServers": {"coldtake": {}}}')
    (user_dir / "GEMINI.md").write_text("Private context")
    credentials = user_dir / "oauth_creds.json"
    credentials.write_text("{}")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(user_dir))
    monkeypatch.setenv("OPENROUTER_API_KEY", "do-not-forward")

    capture = tmp_path / "capture.json"
    script = tmp_path / "gemini"
    script.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "path = os.getenv('GEMINI_CLI_SYSTEM_SETTINGS_PATH')\n"
        "settings = json.loads(Path(path).read_text()) if path else None\n"
        "record = dict(argv=sys.argv[1:], env=dict(os.environ), cwd=os.getcwd(),\n"
        "              settings=settings, memory=(Path.home()/'.gemini/GEMINI.md').exists())\n"
        f"Path({str(capture)!r}).write_text(json.dumps(record))\n"
        "answer = dict(verdict='sound', key_risks=[], alternatives=[],\n"
        "              recommendation=sys.stdin.read())\n"
        "print(json.dumps({'response': json.dumps(answer)}))\n"
    )
    script.chmod(0o700)

    route = Route("gemini", "google", None)
    result = GeminiProvider(str(script)).complete("private prompt", {}, route, 10)
    assert result.data["recommendation"] == "private prompt"
    record = json.loads(capture.read_text())
    argv, env = record["argv"], record["env"]
    assert argv[argv.index("--extensions") + 1] == "none"
    assert argv[argv.index("--allowed-mcp-server-names") + 1] not in ("", "coldtake")
    assert not {"--yolo", "--approval-mode", "private prompt"}.intersection(argv)
    assert "OPENROUTER_API_KEY" not in env
    assert env.get("XDG_CONFIG_HOME") != str(user_dir)
    assert env["HOME"] != os.environ["HOME"]
    assert not record["memory"]
    assert env["GOOGLE_GENAI_USE_GCA"] == "true"
    assert env["GOOGLE_APPLICATION_CREDENTIALS"] == str(credentials)
    path = Path(env["GEMINI_CLI_SYSTEM_SETTINGS_PATH"])
    assert path == Path(env["HOME"]) / ".gemini" / "settings.json"
    assert path.resolve().is_relative_to(record["cwd"])
    assert record["settings"]["mcpServers"] == {}
    assert record["settings"]["tools"]["core"] == []
    assert record["settings"]["extensions"] == {}
    assert not path.exists()
