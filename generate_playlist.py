#!/usr/bin/env python3
"""Build a curated Indonesian TV playlist from public HLS listings."""

from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from pathlib import Path


SOURCE_URL = "https://raw.githubusercontent.com/iptv-org/iptv/master/streams/id.m3u"
OUTPUT = Path(__file__).with_name("siaran_indonesia.m3u8")
USER_AGENT = "IndonesiaFreeTVPlaylist/1.0 (+https://github.com/berukbee/fetch_m3u.py)"
TIMEOUT_SECONDS = 12

# These are channels with broad Indonesian audiences; host restrictions help
# avoid adopting unofficial mirrors from the upstream community listing.
CHANNEL_HOSTS = {
    "BeritaSatu.id@SD": {"bpmedialive.com"},
    "CNNIndonesia.id@SD": {"video.detik.com"},
    "CNBCIndonesia.id@SD": {"video.detik.com"},
    "MetroTV.id@SD": {"edge.medcom.id"},
    "Moji.id@SD": {"dens.tv"},
    "TransTV.id@HD": {"live.cnbcindonesia.com"},
    "Trans7.id@HD": {"live.cnbcindonesia.com"},
    "TVRIWorld.id@SD": {"ott-balancer.tvri.go.id"},
}
TVRI_REGIONAL_ID = "TVRI.id@"
TVRI_HOST = "ott-balancer.tvri.go.id"
EXTINF_ID = re.compile(r'\btvg-id="([^"]*)"')


@dataclass
class Stream:
    info: str
    options: list[str]
    url: str

    @property
    def channel_id(self) -> str:
        match = EXTINF_ID.search(self.info)
        return match.group(1) if match else ""


def parse_m3u(text: str) -> list[Stream]:
    streams = []
    info = None
    options = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("#EXTINF:"):
            info, options = line, []
        elif line.startswith("#EXTVLCOPT:") and info:
            options.append(line)
        elif line and not line.startswith("#") and info:
            streams.append(Stream(info, options, line))
            info, options = None, []
    return streams


def is_allowed(stream: Stream) -> bool:
    parsed = urlparse(stream.url)
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    channel_id = stream.channel_id
    if channel_id.startswith(TVRI_REGIONAL_ID):
        return host == TVRI_HOST
    allowed_hosts = CHANNEL_HOSTS.get(channel_id, set())
    return any(host == allowed or host.endswith("." + allowed) for allowed in allowed_hosts)


def is_live_hls(stream: Stream) -> tuple[bool, str]:
    headers = {"User-Agent": USER_AGENT, "Range": "bytes=0-4095"}
    for option in stream.options:
        key, _, value = option.partition("=")
        if key == "#EXTVLCOPT:http-referrer":
            headers["Referer"] = value
        elif key == "#EXTVLCOPT:http-user-agent":
            headers["User-Agent"] = value
    request = Request(stream.url, headers=headers)
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(4096).lstrip(b"\xef\xbb\xbf \t\r\n")
            if response.status >= 400:
                return False, f"HTTP {response.status}"
            if not body.startswith(b"#EXTM3U"):
                return False, "response is not an HLS playlist"
            return True, "ok"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        return False, str(error)


def fetch_source() -> str:
    request = Request(SOURCE_URL, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"source returned HTTP {response.status}")
        return response.read().decode("utf-8-sig")


def build_playlist(source: str) -> str:
    candidates = [stream for stream in parse_m3u(source) if is_allowed(stream)]
    if not candidates:
        raise RuntimeError("no eligible official-channel streams found in source")

    working = []
    seen = set()
    for stream in candidates:
        if stream.url in seen:
            continue
        seen.add(stream.url)
        live, reason = is_live_hls(stream)
        if live:
            working.append(stream)
        else:
            print(f"Skipping unavailable {stream.channel_id}: {reason}", file=sys.stderr)
        time.sleep(0.1)

    if not working:
        raise RuntimeError("no eligible streams passed the HLS health check")

    lines = [
        "#EXTM3U",
        "# Links to football and MotoGP broadcasts depend on each broadcaster's rights and schedule.",
        "# MotoGP official service: https://www.motogp.com/en/video/video_pass",
    ]
    for stream in working:
        lines.append(stream.info)
        lines.extend(stream.options)
        lines.append(stream.url)
    return "\n".join(lines) + "\n"


def main() -> None:
    playlist = build_playlist(fetch_source())
    OUTPUT.write_text(playlist, encoding="utf-8")
    print(f"Wrote {sum(line.startswith('#EXTINF:') for line in playlist.splitlines())} working channels to {OUTPUT}")


if __name__ == "__main__":
    main()
