from __future__ import annotations

import asyncio
import json

import pytest

from nova.jiuwen.sdk_probe import probe_sdk, write_probe
from nova.jiuwen.team_runtime import run_team_roundtrip


def test_probe_is_machine_readable_and_never_exposes_key_values(tmp_path, monkeypatch):
    monkeypatch.setenv("NOVA_LLM_API_KEY", "test-sentinel-not-a-credential")
    report = probe_sdk()
    encoded = json.dumps(report)

    assert report["python"]["supported"] is True
    assert "NOVA_LLM_API_KEY" in report["credentials"]["configured_names"]
    assert "test-sentinel-not-a-credential" not in encoded
    assert report["credentials"]["api_key_values_logged"] is False

    target = write_probe(report, tmp_path / "probe.json")
    assert json.loads(target.read_text(encoding="utf-8"))["schema_version"] == "1.1"


def test_installed_sdk_has_expected_contract_and_real_p2p_roundtrip():
    report = probe_sdk()
    if not report["openjiuwen"]["installed"]:
        pytest.skip("openJiuwen is optional in the offline development profile")
    assert report["openjiuwen"]["version"] == "0.1.18"
    assert report["openjiuwen"]["sdk_contract_ok"] is True
    result = asyncio.run(run_team_roundtrip())
    assert result["status"] == "PASS"
    assert result["route"] == ["director", "literature_scout", "evidence_auditor"]
    assert result["model_called"] is False
