from unittest.mock import patch

import pytest

from api_clients import GoogleClient
from server.core.wildlife_preflight import REQUIRED_BEATS


@pytest.mark.parametrize(
    ("format_name", "length_rule"),
    [
        ("15-second Reel", "30–40 spoken words maximum"),
        ("3-3.5-minute", "450–520 spoken words"),
        ("8-minute documentary", "1,000–1,200 spoken words"),
    ],
)
def test_wildlife_prompt_keeps_five_beats_and_requested_narrator(format_name, length_rule):
    client = GoogleClient.__new__(GoogleClient)
    with patch.object(client, "_generate_text", return_value="script draft") as generate:
        result = client.generate_podcast_script(
            "A documented African wildlife encounter",
            "Only supplied, verifiable research.",
            {
                "WILDLIFE_PRODUCTION_MODE": True,
                "WILDLIFE_VIDEO_LENGTH": format_name,
            },
        )

    assert result == "script draft"
    prompt = generate.call_args.args[0]
    assert "natural, clear, unhurried narration" in prompt
    assert "passionate wildlife storyteller around 45 years old" in prompt
    assert "Pronounce scientific names carefully" in prompt
    assert "Never invent an encounter" in prompt
    assert length_rule in prompt
    for beat in REQUIRED_BEATS:
        assert beat in prompt
    assert prompt.count("Facebook Title/Hook Options") == 1
    assert "exactly three high-curiosity title/thumbnail options" in prompt
    assert "For the 8-minute documentary only" in prompt
    assert "[ASSET: UNASSIGNED] [SOURCE IN: UNASSIGNED]" in prompt
    assert "Never invent asset IDs or source in-points" in prompt
    assert "Do not alter the five-beat story" in prompt
