# Indonesian TV playlist

`siaran_indonesia.m3u8` is generated daily by GitHub Actions at 02:15 UTC
(09:15 WIB). It keeps selected Indonesian national, local TVRI, news, and
entertainment/sports channels from the public IPTV-org Indonesia listing only
when their stream is hosted by an approved broadcaster/provider domain and
returns a valid HLS playlist. Unavailable streams are skipped; if the source
fails or every stream is unavailable, the job fails without replacing the
last working playlist.

The playlist includes channels that may broadcast football or other sports
when rights and schedules allow. It does not provide a direct MotoGP stream;
MotoGP VideoPass is the official viewing option:
<https://www.motogp.com/en/video/video_pass>.

Run the same process locally with `python generate_playlist.py`. The
generator uses only the Python standard library.
