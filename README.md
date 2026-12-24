# Flowstrap 组织主页仓库模板（`Flowstrap/.github`）

本目录是可直接推送到 `https://github.com/Flowstrap/.github` 的完整组织主页仓库内容。

## 目录结构

- `.github/workflows/refresh.yml`：每 6 小时及推送脚本时自动调用 GitHub API 刷新全部统计数据与深浅色 SVG（内置 `GITHUB_TOKEN`，零第三方依赖）。
- `scripts/generate_org_profile.py`：实时读取组织下所有公开仓库、Star / Fork、最新版本标签、开源协议与源码语言占比，并重新生成 `profile/assets/*.svg` 与 `profile/README.md`。
- `profile/README.md` 与 `profile/assets/`：GitHub 组织主页渲染入口与深浅色自适应 SVG 卡片。

## 发布到 GitHub 组织主页

1. 在 GitHub `Flowstrap` 组织下新建一个**公开仓库**，仓库名固定为 **`.github`**（不勾选初始化 README）。
2. 在本目录（`d:\Code\flowstrap-ui\org-profile`）执行：

```powershell
git init -b main
git add .
git commit -m "feat: 初始化 Flowstrap M3E 组织主页与自动刷新工作流"
git remote add origin https://github.com/Flowstrap/.github.git
git push -u origin main
```

3. 推送后，GitHub Actions 中的 **Refresh Organization Profile** 会自动运行一次，拉取真实组织数据并提交最新卡片；之后每 6 小时自动同步，也可在 Actions 页面随时手动触发。
