import unittest
from unittest.mock import patch

from generate_playlist import Stream, build_playlist, is_allowed, parse_m3u


class PlaylistTests(unittest.TestCase):
    def test_parser_keeps_channel_options_and_url(self):
        entries = parse_m3u(
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-id="MetroTV.id@SD",Metro TV\n'
            '#EXTVLCOPT:http-referrer=https://medcom.id/\n'
            'https://edge.medcom.id/live/playlist.m3u8\n'
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].channel_id, "MetroTV.id@SD")
        self.assertEqual(entries[0].options, ["#EXTVLCOPT:http-referrer=https://medcom.id/"])

    def test_only_approved_channel_hosts_are_allowed(self):
        self.assertTrue(is_allowed(Stream(
            '#EXTINF:-1 tvg-id="TVRI.id@JawaTimur",TVRI Jawa Timur', [],
            "https://ott-balancer.tvri.go.id/live/eds/Jatim/hls/Jatim.m3u8",
        )))
        self.assertFalse(is_allowed(Stream(
            '#EXTINF:-1 tvg-id="RCTI.id@HD",RCTI HD', [],
            "https://unofficial.example/rcti.m3u8",
        )))

    @patch("generate_playlist.is_live_hls", return_value=(True, "ok"))
    def test_build_keeps_healthy_official_channels_only(self, _health_check):
        source = (
            '#EXTM3U\n'
            '#EXTINF:-1 tvg-id="MetroTV.id@SD",Metro TV\n'
            'https://edge.medcom.id/live/playlist.m3u8\n'
            '#EXTINF:-1 tvg-id="RCTI.id@HD",RCTI HD\n'
            'https://unofficial.example/rcti.m3u8\n'
        )
        output = build_playlist(source)
        self.assertIn("Metro TV", output)
        self.assertNotIn("RCTI HD", output)
        self.assertIn("motogp.com/en/video/video_pass", output)

    @patch("generate_playlist.is_live_hls", return_value=(False, "HTTP 404"))
    def test_fails_instead_of_writing_an_empty_playlist(self, _health_check):
        source = (
            '#EXTINF:-1 tvg-id="MetroTV.id@SD",Metro TV\n'
            'https://edge.medcom.id/live/playlist.m3u8\n'
        )
        with self.assertRaisesRegex(RuntimeError, "no eligible streams passed"):
            build_playlist(source)


if __name__ == "__main__":
    unittest.main()
