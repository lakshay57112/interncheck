import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.net import UnsafeURL, safe_fetch_text

client = TestClient(app)


def test_health_and_samples():
    assert client.get("/api/health").json()["ok"] is True
    ids = [s["id"] for s in client.get("/api/samples").json()]
    assert ids == ["kit-fee", "fake-brand", "real-offer"]


@pytest.mark.parametrize("sample,level", [("kit-fee", "high"), ("fake-brand", "high"), ("real-offer", "low")])
def test_samples_give_expected_levels(sample, level):
    body = client.post("/api/check/json", data={"sample_id": sample}).json()
    assert body["verdict"]["level"] == level
    assert body["verdict"]["drafts"]["complaint"]


def test_stream_emits_timeline_then_verdict():
    with client.stream("POST", "/api/check", data={"text": "Pay a registration fee of Rs 999 to join our internship."}) as r:
        events = [json.loads(line[6:]) for line in r.iter_lines() if line.startswith("data: ")]
    types = [e["type"] for e in events]
    assert "step" in types and types[-1] == "verdict"
    agents = {e.get("agent") for e in events if e["type"] == "step"}
    assert {"intake", "forensics", "domain", "registry", "reputation", "judge", "critic"} <= agents


def test_empty_input_returns_error_event():
    body = client.post("/api/check/json", data={"text": "  "}).json()
    assert body["type"] == "error"


def test_reports_feed_future_checks():
    offer = "Selected at Fakeco Careers Pvt Ltd. Pay ₹1,500 joining fee to fakeco.pay@ybl now."
    first = client.post("/api/check/json", data={"text": offer}).json()
    assert "COMMUNITY_REPORTS" not in [s["code"] for s in first["verdict"]["signals"]]
    forged = client.post("/api/report", json={"facts": first["facts"], "report_token": "nope"})
    assert forged.status_code == 403
    assert client.post("/api/report", json={"facts": first["facts"], "report_token": first["report_token"]}).json()["ok"]
    second = client.post("/api/check/json", data={"text": offer}).json()
    assert "COMMUNITY_REPORTS" in [s["code"] for s in second["verdict"]["signals"]]


def test_bad_upload_type_rejected():
    r = client.post("/api/check/json", data={"text": "x"}, files={"files": ("a.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 415


@pytest.mark.parametrize("url", ["http://127.0.0.1:8000/", "http://localhost/admin", "http://169.254.169.254/latest"])
def test_link_fetcher_blocks_private_addresses(url):
    with pytest.raises(UnsafeURL):
        asyncio.run(safe_fetch_text(url))
