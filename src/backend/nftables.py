"""Generate nftables rules for local Steam Deck traffic."""

from __future__ import annotations

from typing import Any

from .command import intercept_ports
from .constants import (
    DESYNC_MARK,
    NFT_TABLE,
    QNUM,
    TCP_PKT_IN,
    TCP_PKT_OUT,
    UDP_PKT_IN,
    UDP_PKT_OUT,
)


def _ports(value: str) -> str:
    return ", ".join(part.strip() for part in value.split(",") if part.strip())


def render_nftables(config: dict[str, Any]) -> str:
    tcp, udp = intercept_ports(config)
    tcp_set = _ports(tcp)
    udp_set = _ports(udp)
    mark = DESYNC_MARK
    return f"""table inet {NFT_TABLE} {{
	chain output {{
		type filter hook output priority 0; policy accept;
		meta mark & {mark} == {mark} return
		tcp dport {{ {tcp_set} }} ct original packets 1-{TCP_PKT_OUT} queue num {QNUM} bypass
		udp dport {{ {udp_set} }} ct original packets 1-{UDP_PKT_OUT} queue num {QNUM} bypass
		tcp dport {{ {tcp_set} }} tcp flags fin,rst queue num {QNUM} bypass
	}}

	chain input {{
		type filter hook input priority 0; policy accept;
		tcp sport {{ {tcp_set} }} ct reply packets 1-{TCP_PKT_IN} queue num {QNUM} bypass
		udp sport {{ {udp_set} }} ct reply packets 1-{UDP_PKT_IN} queue num {QNUM} bypass
		tcp sport {{ {tcp_set} }} tcp flags syn,ack queue num {QNUM} bypass
		tcp sport {{ {tcp_set} }} tcp flags fin,rst queue num {QNUM} bypass
	}}

	chain postdefrag {{
		type filter hook output priority -401; policy accept;
		meta mark & {mark} == {mark} notrack
	}}
}}
"""


def delete_table_command() -> list[str]:
    return ["nft", "delete", "table", "inet", NFT_TABLE]
