"""YouTube WS profile injection, matching Flowseal 2.0.0."""

from __future__ import annotations

from .paths import Paths


def youtube_ws_parts(mode: str, paths: Paths) -> tuple[list[str], list[str]]:
    if mode == "disabled":
        return [], []

    options = [
        "--ipcache-hostname=1",
        f"--lua-init=@{paths.lua.as_posix()}/wssize-retry.lua",
    ]
    actions: list[str]
    if mode == "ws-fake":
        options.append("--blob=gz:0x00000000")
        actions = [
            "--lua-desync=fake:blob=gz:tcp_seq=-10000:tcp_ack=-66000:ip_id=zero:repeats=5",
            "--lua-desync=multidisorder:pos=1,midsld:ip_id=zero",
        ]
    elif mode == "ws-disorder2":
        actions = ["--lua-desync=multidisorder:pos=1,sld+2,midsld+2,endhost-3:ip_id=zero"]
    else:
        actions = ["--lua-desync=multidisorder:pos=1,midsld-1:ip_id=zero"]

    profile = [
        "--name=GooglevideoWS",
        "--filter-tcp=443",
        "--hostlist-domains=googlevideo.com",
        "--payload=all",
        "--lua-desync=wssize_first_retry",
        "--lua-desync=wssize_fixer:wsize=1:scale=1",
        "--payload=tls_client_hello",
        *actions,
        "--new",
    ]
    return options, profile
