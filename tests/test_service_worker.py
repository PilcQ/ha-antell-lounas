"""Sovelluksen muistin (sw.js) testit Nodella: hidas verkko ei saa viivyttää muistissa olevaa listaa."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest

SW = Path(__file__).parents[1] / "app/public/sw.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node puuttuu")

STUBS = """
globalThis.self = { addEventListener() {} };
const store = new Map();
const cache = {
  match: async (r) => store.get(r.url)?.clone(),
  put: async (r, resp) => { store.set(r.url, resp); },
};
globalThis.caches = { open: async () => cache };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const get = async (url, mode) => {
  const start = Date.now();
  const resp = await networkFirst({ url, mode: "cors", cache: mode }, () => {});
  return { text: await resp.text(), cached: resp.headers.has("X-From-Cache"), ms: Date.now() - start };
};
"""


def js(body: str):
    script = f"{STUBS}\n{SW.read_text()}\n(async () => {{ {body} }})().then((r) => {{ console.log(JSON.stringify(r)); process.exit(0); }});"
    out = subprocess.run([NODE, "-"], input=script, capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


def test_slow_network_shows_the_cached_copy_soon():
    first, second = js("""
        store.set("a", new Response("vanha")); store.set("b", new Response("vanha"));
        globalThis.fetch = () => new Promise(() => {});
        return [await get("a"), await get("b")];
    """)
    assert first["text"] == second["text"] == "vanha" and first["cached"] and second["cached"]
    assert first["ms"] < 4000
    assert second["ms"] < 1000  # odotukset eivät kerry


def test_working_network_wins_and_late_answer_is_saved():
    fresh, late, saved = js("""
        store.set("a", new Response("vanha")); store.set("b", new Response("vanha"));
        globalThis.fetch = async () => new Response("uusi");
        const fresh = await get("a");
        globalThis.fetch = async () => { await wait(2800); return new Response("uusi"); };
        const late = await get("b");
        await wait(600);
        return [fresh, late, await store.get("b").text()];
    """)
    assert fresh["text"] == "uusi" and not fresh["cached"]
    assert late["text"] == "vanha" and saved == "uusi"


def test_retry_waits_for_the_network():
    assert js("""
        store.set("a", new Response("vanha"));
        globalThis.fetch = async () => { await wait(2800); return new Response("uusi"); };
        return (await get("a", "reload")).text;
    """) == "uusi"


def test_errors_use_the_cache_and_missing_files_wait_for_the_network():
    assert js("""
        store.set("a", new Response("vanha"));
        globalThis.fetch = async () => { throw new TypeError("poikki"); };
        const offline = (await get("a")).text;
        globalThis.fetch = async () => new Response("virhe", { status: 503 });
        const broken = (await get("a")).text;
        globalThis.fetch = async () => { await wait(3000); return new Response("uusi"); };
        return [offline, broken, (await get("c")).text];
    """) == ["vanha", "vanha", "uusi"]
