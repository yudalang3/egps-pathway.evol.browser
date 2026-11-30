# GitHub Actions 自动打包部署笔记

## 问题

推送远端并上传 4 份新版 eGPS2 ZIP，按需触发 yytree-cross-platform.yml 完成 ARM64 macOS 与 Linux 远端 CI 复验。===这个可以自动在 GitHub 上自动帮你打包部署吗？

---

## 回答

**完全可以。** 而且你现有的脚本和 CI 骨架已经完成了 80%，只差把“重打包 → 复验 → 发布 Release”串成一条自动流水线。

### 1. 现状：已经自动化了什么、只差哪一环
你现在的 [yytree-cross-platform.yml](.github/workflows/yytree-cross-platform.yml) 已经能在 GitHub 上自动完成：
- 在 `windows-latest`、`ubuntu-latest`、`macos-15`（ARM64）三平台自动构建并跑 `R CMD check`；
- 自动编译新版 `egps-pathway.browser-0.0.1.jar` 并跑 `ModernTreeExamplesTest`；
- 自动下载各平台 eGPS2 ZIP，跑 `validate_yytree_runtime.R`、`check_license_compliance.py --egps-zip`，并上传运行日志作为 CI Artifact。

**目前唯一需要人工介入的环节**是：你需要手工把 4 份 ZIP 上传并把下载链接填进 `workflow_dispatch`。

---

### 2. 两条全自动方案（按改造成本由低到高）

#### 方案 A：云端自动重打包 + 三平台复验 + 自动发 Release（推荐，最快落地）
因为各平台的 JRE、`eGPS_64bit.exe`、macOS `.app` 骨架平时几乎不变，变化的主要是自研模块 JAR 和许可文件：
1. **一次性准备**：把今天这 4 份已经净化、核验通过的 ZIP 上传一次到 GitHub Release 作为基线（例如 `v2.2.0-base`）。
2. **新增一个 Release Workflow（推 tag 如 `v2.2.1` 或手动一键触发）**：
   - **Job 1（打包）**：在 `ubuntu-latest` 上拉取本仓（及按需拉取 `EvolGenLab/eGPS_2.0`），用 JDK 25 自动编译最新 JAR，下载 4 份基线 ZIP，直接调用仓里现成的 [repackage_egps_release_zips.py](scripts/repackage_egps_release_zips.py) 自动重打 4 份新版 ZIP，并顺手构建 `yytree` 源码包/Windows 包；
   - **Job 2（三平台自动复验）**：把 Job 1 产出的 4 份 ZIP 通过 Workflow Artifact 直接传给 `windows-latest`、`ubuntu-latest`、`macos-15` 三个 runner，自动跑完 `validate_yytree_runtime.R` + `check_license_compliance.py --egps-zip`（不再需要手填 URL）；
   - **Job 3（自动发布）**：三平台全绿后，用 `softprops/action-gh-release`（或 `gh release create`）自动创建/更新 GitHub Release，附带 4 份平台 ZIP、`yytree` 安装包和 `SHA256SUMS.txt`。

**优点**：无需在 CI 里折腾 Windows `.exe` 壳和 macOS `.app` 打包工具链，改动很小；以后只要 `git push --tags`，全部自动出包、验收、上架。

#### 方案 B：100% 从源码零基线全量构建（最彻底，适合后续演进）
在 `EvolGenLab/eGPS_2.0`（或发布主仓）的 Actions 里：
1. 用 `actions/checkout` 跨仓拉齐 3 个公开仓库（`EvolGenLab/eGPS_2.0`、`egps-pathway.evol.browser`、`egps-mutationPre`）——公开仓库无需额外 Token；
2. Maven 构建 `egps-base` 并拉齐第三方依赖 JAR，再编译 `egps-shell` 与所有插件模块 JAR；
3. CI 按平台自动下载 Eclipse Temurin 25 JRE（或 `jlink` 裁剪），结合仓库里维护的启动脚本与 `.app`/`.exe` 骨架拼装 4 份 ZIP，再跑三平台复验并发布 Release。

**优点**：彻底摆脱“基线 ZIP”，100% 从源码可复现；**成本**：需要把原本在本地维护的 `.exe`/`.app` 启动壳与多仓编译脚本整理进 CI。

---

### 3. 落地时的 3 个小注意点
- **文件大小完全没问题**：GitHub Release 单文件上限 2 GB，你这 4 份 ZIP 最大才 ~147 MB，很轻松；
- **跨仓权限**：如果由 `egps-pathway.evol.browser` 触发并把 Release 发到 `EvolGenLab/eGPS_2.0`（跨仓库写 Release），需要配一个 Fine-grained PAT Secret；如果就在同一个仓库发 Release，内置 `GITHUB_TOKEN` 即可直接用；
- **免费额度**：公开（Public）仓库的 GitHub Actions（包括 `macos-15` ARM64 runner）默认免费，非常适合用来持续做三平台复验和自动发版。

等你准备做“第 4 步”时，只需说一声选方案 A 还是方案 B，就可以直接帮你把对应的 `.github/workflows/` 写好并接通。
