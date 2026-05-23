---
name: scihub
description: "Download academic papers (PDF) from Sci-Hub by DOI or title. Use scripts/scihub_download.sh with configurable mirrors."
---
# Sci-Hub 文献下载 Skill

## 触发条件

当用户需要下载学术文献 PDF 时触发。关键词包括：
- "下载文献"、"下载论文"、"下载这篇"、"帮我找这篇"
- DOI 号（如 `10.1038/s41570-020-0196-x`）
- 文献标题（如 "From self-replication to replicator systems..."）
- "scihub"、"sci-hub"

## 使用方式

### 一键下载（DOI 或标题均可）

```bash
bash scripts/scihub_download.sh "<DOI|标题>"
```

**DOI 下载：**
```bash
bash scripts/scihub_download.sh "10.1038/s41570-020-0196-x"
# → 自动查 PubMed 获取标题 → 命名: 2020-From self-replication to replicator systems en route to de novo life.pdf
```

**标题搜索下载：**
```bash
bash scripts/scihub_download.sh "From self-replication to replicator systems en route to de novo life"
# → PubMed 搜索 → 获取 DOI → Sci-Hub 下载 → 同上命名
```

**输出目录：** `downloads/papers/`（可通过第二个参数自定义）

### 文件命名规则

文件名格式：`{年份}-{标题}.pdf`

清理规则（按顺序执行）：
1. 删除换行符（`\n`、`\r`）
2. 英文冒号 `:` → 中文冒号 `：`
3. 删除末尾句号
4. 替换文件名非法字符（`/ \ * ? " < > |`）为下划线
5. 合并连续下划线、去除首尾下划线
6. 超过 80 字符自动截断
7. 若无法获取元数据，回退为 `DOI_{DOI}.pdf`

## 工作流程

```
输入（DOI 或标题）
     │
     ├─ DOI? ──→ PubMed 按 DOI 精确查询 ────┐
     │                                       │
     └─ 标题? ──→ PubMed ESearch (前5个)     │
                    → 选标题与查询词重叠最多的 │
                    → ESummary → DOI + 标题 + 年份
                                             │
                    Sci-Hub 页面 ←────────────┘
                    (tesble.com/{DOI})
                         │
                    提取 PDF 直链
                    (embed / location.href / 通用正则)
                         │
                    curl 下载 → 验证 %PDF- 头 → 完成
```

> 标题搜索使用**重叠词数**排序（非 PubMed 默认时间排序），确保匹配到真正相关的论文。

## API 依赖（无需浏览器）

| API | 端点 | 用途 |
|-----|------|------|
| PubMed ESearch | `eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi` | 标题/DOI → PMID |
| PubMed ESummary | `eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi` | PMID → DOI/标题/年份 |
| Sci-Hub 镜像 | `tesble.com/{DOI}` | DOI → PDF 直链 |

## 依赖

- `curl`（系统自带）
- `python3`（系统自带，用于 PubMed JSON API 调用）
- 无需浏览器、无需第三方 Python 包

## 已知 Sci-Hub 镜像

| 镜像 | URL 格式 | 状态 |
|------|----------|------|
| tesble.com | `https://www.tesble.com/{DOI}` | ✅ 2026-05-15 可用 |

## 更换 Sci-Hub 镜像

编辑 `scripts/scihub_download.sh`，修改 `MIRROR` 变量：

```bash
MIRROR="https://sci-hub.se"  # 或其他可用域名
```

## 注意事项

1. **Sci-Hub 收录范围**：较新论文（<1年）或冷门期刊可能未被收录，此时需等待或换渠道
2. **标题搜索精度**：取 PubMed 前 5 个结果，按标题与查询词的重叠词数排序选最佳匹配。宽泛标题（如 "CRISPR review"）可能仍需人工确认
3. **API 限速**：PubMed E-utilities 每秒不超过 3 次请求（无 API key 时），脚本已内置单次请求无需担心
4. **文件名安全**：标题中的特殊字符会自动清理，超长标题会截断

## 相关文件

| 文件 | 用途 |
|------|------|
| `scripts/scihub_download.sh` | 主脚本（bash + 内嵌 Python） |
| `downloads/papers/` | 下载的文献 PDF 存放目录 |
