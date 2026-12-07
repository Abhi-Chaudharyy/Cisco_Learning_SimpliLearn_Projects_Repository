import json

import structlog

from app.logging_config import redact_sensitive

FAKE_TOKEN = "DEMO-DO-NOT-USE"


def test_processor_masks_sensitive_keys_case_insensitively():
    event = {
        "event": "x",
        "token": FAKE_TOKEN,
        "Password": "p",
        "API_KEY": "k",
        "Authorization": "Bearer z",
        "secret": "s",
        "device_id": "RTR-TEST",
    }

    result = redact_sensitive(None, "info", event)

    assert result["token"] == result["Password"] == result["API_KEY"] == "***"
    assert result["Authorization"] == result["secret"] == "***"
    assert result["device_id"] == "RTR-TEST"


def test_rendered_json_never_contains_fake_token(capsys):
    capsys.readouterr()
    structlog.get_logger("netpulse.test").info("redaction_demo", token=FAKE_TOKEN, device_id="RTR-TEST")

    out = capsys.readouterr().out
    record = json.loads(out.strip().splitlines()[-1])
    assert FAKE_TOKEN not in out
    assert record["token"] == "***"
    assert record["device_id"] == "RTR-TEST"
    assert record["event"] == "redaction_demo"
