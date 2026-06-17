# wx-channels-skill

Claude skill and standalone CLI for downloading WeChat Channels videos from `https://weixin.qq.com/sph/...` share links.

## Install / run

No third-party dependencies. Requires Python 3.10+.

```bash
python3 scripts/wx_channels_download.py --url "https://weixin.qq.com/sph/A9znfitafp"
```

Optional installable CLI:

```bash
python3 -m pip install -e .
wx-channels-download --url "https://weixin.qq.com/sph/A9znfitafp"
```

## Options

```text
--url <url>          WeChat Channels share URL, e.g. https://weixin.qq.com/sph/xxx
--output <path>      Output mp4 path. Defaults to ~/Downloads/<description>.mp4
--quality <value>    h264 or h265. Default: h264
--parser <url>       Parser endpoint. Default: https://sph.litao.workers.dev/api/fetch_video_profile
--json               Print parsed metadata as JSON after download
--dry-run            Resolve the video URL but do not download
--help               Show help
```

## Skill usage

`SKILL.md` describes how Claude should use the bundled CLI when a user pastes a 视频号 share link.

## Verification

```bash
python3 -m unittest discover -s test
python3 scripts/wx_channels_download.py --help
python3 scripts/wx_channels_download.py --url "https://weixin.qq.com/sph/A9znfitafp" --output ./sample.mp4
```

## Limits

The CLI depends on a parser endpoint that can resolve the WeChat Channels share link to a direct video URL. It does not install certificates, change proxies, or automate WeChat Desktop. Parser failures usually mean the share link expired, the parser cookie expired, Tencent changed the endpoint, or the content is restricted.
