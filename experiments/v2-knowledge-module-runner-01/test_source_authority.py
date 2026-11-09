import json
import os

import pytest

import config


def test_source_authority_is_host_bound_and_absolute(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    config_file = tmp_path / "knowledge.json"
    config_file.write_text(json.dumps({"source_authorities": {"host-a": {"root": str(root)}}}))
    os.chmod(config_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(config_file))
    cfg = config.load()
    assert config.source_authority(cfg, "host-a")["root"] == str(root.resolve())
    assert config.source_authority(cfg, "host-b") is None
    with pytest.raises(config.ConfigError, match="host mismatch"):
        config.source_authority(cfg, "host-b", root_override=root, host_override="host-a")


def test_source_authority_manifest_cannot_escape_root(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "manifest.json"
    outside.write_text('{"batches": []}')
    config_file = tmp_path / "knowledge.json"
    config_file.write_text(json.dumps({"source_authorities": {"host-a": {
        "root": str(root), "import_manifest": str(outside)}}}))
    os.chmod(config_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(config_file))
    with pytest.raises(config.ConfigError, match="inside its authorized root"):
        config.source_authority(config.load(), "host-a")


def test_source_authority_cli_pair_and_manifest_override(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    manifest = root / "manifest.json"
    manifest.write_text('{"batches": []}')
    cfg = {"default_host": "host-a"}
    result = config.source_authority(cfg, "host-a", root_override=root, host_override="host-a",
        manifest_override=str(manifest))
    path_result = config.source_authority(cfg, "host-a", root_override=root, host_override="host-a",
        manifest_override=manifest)
    assert result["root"] == str(root.resolve())
    assert path_result["root"] == str(root.resolve()) and path_result["import_manifest"] == manifest
    with pytest.raises(config.ConfigError, match="supplied together"):
        config.source_authority(cfg, "host-a", root_override=root)
