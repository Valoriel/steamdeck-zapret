"""Shared constants for Steam Deck Zapret."""

from __future__ import annotations

APP_NAME = "steamdeck-zapret"
APP_TITLE = "Steam Deck Zapret"
VERSION = "1.0.0"

FLOWSEAL_VERSION = "2.0.0"
ZAPRET2_VERSION = "v1.0.9"
ZAPRET2_TARBALL = "zapret2-v1.0.9.tar.gz"
ZAPRET2_TARBALL_URL = (
    "https://github.com/bol-van/zapret2/releases/download/v1.0.9/zapret2-v1.0.9.tar.gz"
)
ZAPRET2_TARBALL_SHA256 = "00144e38f19ad1a82e5671310fcf854f0a27a7af3a17e2038b027336eb8caac6"
NFQWS2_SHA256 = "4b2e7811b1f69968792702dc69a9b899055d42ac3195738fe2476cade6811936"
NFQWS2_ARCHIVE_PATH = "zapret2-v1.0.9/binaries/linux-x86_64/nfqws2"

FLOWSEAL_VERSION_URL = (
    "https://raw.githubusercontent.com/Flowseal/zapret-discord-youtube/main/.service/version.txt"
)
FLOWSEAL_IPSET_URL = (
    "https://raw.githubusercontent.com/Flowseal/zapret-discord-youtube/refs/heads/main/.service/ipset-service.txt"
)
FLOWSEAL_HOSTS_URL = (
    "https://raw.githubusercontent.com/Flowseal/zapret-discord-youtube/refs/heads/main/.service/hosts"
)
FLOWSEAL_RELEASE_URL = "https://github.com/Flowseal/zapret-discord-youtube/releases/latest"
ZAPRET2_RELEASE_URL = "https://github.com/bol-van/zapret2/releases/latest"

QNUM = 200
DESYNC_MARK = "0x40000000"
TCP_PKT_OUT = 20
TCP_PKT_IN = 10
UDP_PKT_OUT = 5
UDP_PKT_IN = 3

BASE_TCP_PORTS = "80,443,2053,2083,2087,2096,8443"
BASE_UDP_PORTS = "443,19294-19344,50000-50100"
DISABLED_GAME_PORT = "12"
DEFAULT_GAME_RANGE = "1024-65535"

DUMMY_IPSET = "203.0.113.113/32"
NFT_TABLE = "steamdeck_zapret"
SERVICE_NAME = "steamdeck-zapret"

GAME_MODES = ("disabled", "tcp", "udp", "all")
IPSET_MODES = ("none", "loaded", "any")
YOUTUBE_WS_MODES = ("disabled", "ws-fake", "ws-disorder", "ws-disorder2")

DEFAULT_CONFIG = {
    "strategy": "general",
    "autostart": True,
    "game_filter_mode": "disabled",
    "game_filter_tcp": DEFAULT_GAME_RANGE,
    "game_filter_udp": DEFAULT_GAME_RANGE,
    "ipset_mode": "none",
    "youtube_ws_mode": "ws-disorder",
    "check_updates": True,
}
