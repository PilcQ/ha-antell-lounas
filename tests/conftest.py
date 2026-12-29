import asyncio
import functools
import importlib
import importlib.util

import pytest

if importlib.util.find_spec("pytest_homeassistant_custom_component"):
    pytest_plugins = "pytest_homeassistant_custom_component"


# Slow parsing that must run in an executor thread, never in Home Assistant's event loop.
# Add every new parser here as "module used from.function".
PARSERS = [
    "custom_components.antell_lounas.api.parse_cities",
    "custom_components.antell_lounas.api.parse_menu_html",
    "custom_components.antell_lounas.parser.BeautifulSoup",
]


def _only_outside_event_loop(func, name):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return func(*args, **kwargs)
        raise AssertionError(f"{name} ran in the event loop; use an executor job")

    return wrapper


@pytest.fixture(autouse=True)
def no_parsing_in_event_loop(monkeypatch):
    """Fail every test in which a parser blocks the event loop."""
    for name in PARSERS:
        module, _, attribute = name.rpartition(".")
        owner = importlib.import_module(module)
        guarded = _only_outside_event_loop(getattr(owner, attribute), name)
        monkeypatch.setattr(owner, attribute, guarded)


@pytest.fixture(autouse=True)
def no_response_decoding_in_event_loop(monkeypatch):
    """Fail every test that decodes a response with response.text() or response.json().

    Both run in the event loop: read the bytes and decode them in an executor job.
    """

    if not importlib.util.find_spec("pytest_homeassistant_custom_component"):
        return
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMockResponse,
    )

    async def fail(*args, **kwargs):
        raise AssertionError("response decoded in the event loop; use response.read()")

    monkeypatch.setattr(AiohttpClientMockResponse, "text", fail)
    monkeypatch.setattr(AiohttpClientMockResponse, "json", fail)
