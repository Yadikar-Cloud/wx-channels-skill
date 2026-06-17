import unittest

from scripts.wx_channels_download import sanitize_filename, select_video, validate_share_url


class WxChannelsDownloadTest(unittest.TestCase):
    def test_validate_share_url_accepts_sph_links_only(self):
        validate_share_url("https://weixin.qq.com/sph/A9znfitafp")
        with self.assertRaisesRegex(ValueError, "Expected a WeChat Channels share URL"):
            validate_share_url("https://example.com/sph/A9znfitafp")

    def test_select_video_chooses_requested_codec_with_fallback(self):
        profile = {
            "data": {
                "authorInfo": {"nickname": "author"},
                "feedInfo": {
                    "description": "desc",
                    "videoUrl": "fallback",
                    "h264VideoInfo": {"videoUrl": "h264-url"},
                    "h265VideoInfo": {"videoUrl": "h265-url"},
                },
            },
        }
        self.assertEqual(select_video(profile, "h264")["url"], "h264-url")
        self.assertEqual(select_video(profile, "h265")["url"], "h265-url")
        profile["data"]["feedInfo"]["h265VideoInfo"]["videoUrl"] = ""
        self.assertEqual(select_video(profile, "h265")["url"], "fallback")

    def test_sanitize_filename_removes_unsafe_chars_and_limits_length(self):
        unsafe = 'a/b:c*d?e"f<g>h| i' * 10
        safe = sanitize_filename(unsafe)
        self.assertFalse(any(ch in safe for ch in '\\/:*?"<>| \t\n'))
        self.assertLessEqual(len(safe), 64)


if __name__ == "__main__":
    unittest.main()
