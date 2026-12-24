<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="profile/assets/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="profile/assets/hero-light.svg" />
    <img src="profile/assets/hero-dark.svg" width="100%" alt="Flowstrap" />
  </picture>
</div>

# Flowstrap / .github

此仓库用于托管 [Flowstrap](https://github.com/Flowstrap) GitHub 组织的公共主页与自动生成的深浅色 SVG 卡片。

## 结构

- [`profile/README.md`](profile/README.md)：组织主页入口，按访问者系统主题自动切换深浅色卡片。
- [`profile/assets/`](profile/assets/)：由脚本生成的 Material 3 Expressive 风格 SVG 卡片（含深色 / 浅色两套）。
- [`scripts/generate_org_profile.py`](scripts/generate_org_profile.py)：基于 Python 标准库，从 GitHub API 读取组织仓库、Star / Fork、最新版本标签与语言占比并重新生成卡片。
- [`.github/workflows/refresh.yml`](.github/workflows/refresh.yml)：每 6 小时自动运行一次，支持在 Actions 页面手动触发。

## 本地运行

```bash
# 使用真实 GitHub API（推荐提供 GITHUB_TOKEN 以避免匿名限流）
python scripts/generate_org_profile.py

# 离线使用示例数据预览排版
python scripts/generate_org_profile.py --offline
```

## 相关仓库

- [Flowstrap/Flowstrap](https://github.com/Flowstrap/Flowstrap) — Windows 桌面端（Tauri 2 / Rust）
- [Flowstrap/Flowstrap-Mobile](https://github.com/Flowstrap/Flowstrap-Mobile) — Android 移动端（Jetpack Compose / Kotlin）
