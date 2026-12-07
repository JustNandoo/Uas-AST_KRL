"""Uji HTTP dan sesi WebSocket entrypoint tanpa membuka port lokal.

Jalankan: .venv/bin/python tests/check_asgi.py
"""

import asyncio
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asgi import app
from streamlit.proto.BackMsg_pb2 import BackMsg
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg


HOST = b"lintas-krl.example.vercel.app"


async def http_get(path):
    incoming = asyncio.Queue()
    await incoming.put({"type": "http.request", "body": b"", "more_body": False})
    messages = []

    async def send(message):
        messages.append(message)

    await app(
        {
            "type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1", "method": "GET", "scheme": "https",
            "path": path, "raw_path": path.encode(), "query_string": b"",
            "root_path": "", "headers": [(b"host", HOST)],
            "client": ("127.0.0.1", 12345), "server": (HOST.decode(), 443),
        }, incoming.get, send,
    )
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    assert status == 200, (path, status, body[:200])
    return body


async def websocket_session():
    incoming, outgoing = asyncio.Queue(), asyncio.Queue()
    await incoming.put({"type": "websocket.connect"})
    task = asyncio.create_task(app(
        {
            "type": "websocket", "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1", "scheme": "wss", "path": "/_stcore/stream",
            "raw_path": b"/_stcore/stream", "query_string": b"", "root_path": "",
            "headers": [(b"host", HOST), (b"origin", b"https://" + HOST),
                        (b"sec-websocket-protocol", b"streamlit")],
            "subprotocols": ["streamlit"], "client": ("127.0.0.1", 12345),
            "server": (HOST.decode(), 443),
        }, incoming.get, outgoing.put,
    ))
    try:
        accepted = await asyncio.wait_for(outgoing.get(), 15)
        assert accepted["type"] == "websocket.accept", accepted
        navigation_id = None
        for page, title in [(None, ""), ("Data", ""), ("Eksplorasi", ""),
                            ("Pemodelan", ""),
                            ("Evaluasi", "Seberapa dekat prediksi dengan aktual?"),
                            ("Forecasting", "Forecasting penumpang"),
                            ("Peta & rute", "Peta dan rute KRL"),
                            ("Sensitivitas", ""), ("Kesimpulan", "")]:
            back = BackMsg()
            back.rerun_script.query_string = ""
            if page:
                widget = back.rerun_script.widget_states.widgets.add()
                widget.id = navigation_id
                widget.string_value = page
            await incoming.put({"type": "websocket.receive", "bytes": back.SerializeToString()})
            count, page_text, errors, saw_plot, downloads = 0, [], [], False, []
            while True:
                event = await asyncio.wait_for(outgoing.get(), 90)
                assert event["type"] == "websocket.send", event
                msg = ForwardMsg.FromString(event["bytes"])
                count += 1
                if msg.WhichOneof("type") == "delta" and msg.delta.HasField("new_element"):
                    element = msg.delta.new_element
                    kind = element.WhichOneof("type")
                    if kind == "exception":
                        errors.append(element.exception.message)
                    if kind == "radio" and element.radio.label == "Navigasi":
                        navigation_id = element.radio.id
                    if kind == "heading":
                        page_text.append(element.heading.body)
                    if kind == "plotly_chart":
                        saw_plot = True
                    if kind == "download_button":
                        downloads.append(element.download_button.url)
                if msg.WhichOneof("type") == "script_finished":
                    assert msg.script_finished == ForwardMsg.FINISHED_SUCCESSFULLY, msg
                    assert not errors, errors
                    assert count > 10, count
                    if title:
                        assert title in page_text, page_text
                        if page != "Peta & rute":
                            assert saw_plot, f"Grafik tidak terkirim untuk {page}"
                    assert navigation_id, "Widget navigasi tidak terkirim"
                    for url in downloads:
                        assert await http_get(url), f"Unduhan kosong: {url}"
                    print(f"PASS WebSocket: {page or 'Ringkasan'} ({count} pesan)", flush=True)
                    break
    finally:
        await incoming.put({"type": "websocket.disconnect", "code": 1000})
        await asyncio.wait_for(task, 15)


async def main():
    incoming, outgoing = asyncio.Queue(), asyncio.Queue()
    lifespan = asyncio.create_task(app(
        {"type": "lifespan", "asgi": {"version": "3.0"}}, incoming.get, outgoing.put,
    ))
    await incoming.put({"type": "lifespan.startup"})
    event = await asyncio.wait_for(outgoing.get(), 15)
    assert event["type"] == "lifespan.startup.complete", event
    try:
        assert await http_get("/_stcore/health") == b"ok"
        index = (await http_get("/")).decode()
        assets = re.findall(r'(?:src|href)="\./(static/[^\"]+\.(?:js|css))"', index)
        assert assets, "Aset frontend tidak ditemukan di index.html"
        for asset in assets:
            assert len(await http_get("/" + asset)) > 0, asset
        print(f"PASS HTTP: /, /_stcore/health, {len(assets)} aset JS/CSS", flush=True)
        await websocket_session()
    finally:
        await incoming.put({"type": "lifespan.shutdown"})
        event = await asyncio.wait_for(outgoing.get(), 15)
        assert event["type"] == "lifespan.shutdown.complete", event
        await lifespan


if __name__ == "__main__":
    asyncio.run(main())
