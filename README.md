# douyin-video-reader

让 AI Agent 快速读懂一条抖音视频的 Skill：**免登录、免 Cookie、免签名**下载公开视频，再抽关键帧 + 中文转录，几十秒读完一条长视频。

> 实测（2026-12-27）：10 分 43 秒的视频完整下载（720p），26 秒处理完，抽出 117 张关键帧 + 全文中文转录。

## 为什么做这个

想让 Agent 读抖音链接时，现成工具都卡住了：

- **f2** 匿名模式被抖音边缘网关挡了，返回 403
- **yt-dlp** 下抖音需要登录 Cookie——不想把自己的账号 Cookie 交给工具
- 在线解析站要过第三方服务器，还带广告

所以自己写了一条公开通道：

```
分享文案 / 短链 / 长链
  → 解析出视频 id
  → iesdouyin 分享页（移动端 UA）提取 play_addr
  → aweme.snssdk.com 直链下载（无水印）
  → 关键帧 + SenseVoice 中文转录 → Agent 速读
```

全程不碰任何账号，不需要 `a_bogus` 签名。

## 快速开始

只需要 Python 3.9+ 和 `requests`：

```bash
pip install requests
python scripts/download_douyin.py "8.28 复制打开抖音，看看【xxx的作品】... https://v.douyin.com/xxxx/" -o downloads
```

输入可以是：整段分享文案、`v.douyin.com` 短链、`douyin.com/video/<id>` 长链、或裸视频 id。

可选 `--ratio 540p|720p|1080p`（默认 720p）。

输出是 JSON：视频 id、作者、文案、文件路径、大小、时长。

## 作为 Agent Skill 使用

把本目录放进你的 Agent 的 skills 目录即可（`SKILL.md` 已按 Agent Skill 格式写好）。Agent 收到抖音分享链接时会自动：下载 → 抽关键帧 → 转录 → 总结。

速读环节推荐搭配 [video-understanding-skill](https://github.com/CommitStrip/video-understanding-skill)（离线 SenseVoice 中文转录 + 语义关键帧，不需要 API key）；也可以换成你自己的抽帧/转录流水线，下载脚本本身是独立的。

## 边界与说明

- 只支持**公开视频**，不登录、不带 Cookie、不绕过任何付费/私密内容
- 定位是**个人阅读与总结**：请勿批量抓取、去水印搬运或再分发他人作品，版权归原作者
- 这是公开分享页通道，抖音随时可能调整风控；如果分享页不再渲染 `play_addr`，脚本会明确报错而不是瞎猜，到时请改走浏览器观看
- 下载速度取决于网络，长视频请给足超时

## License

MIT
