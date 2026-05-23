#!/bin/bash
# Sci-Hub 文献下载脚本 v2.1
# 
# 用法:
#   bash scihub_download.sh "10.1038/s41570-020-0196-x"              # DOI 下载
#   bash scihub_download.sh "Protocells and RNA Self-Replication"    # 标题搜索下载
#
# 输出命名: {年份}-{标题}.pdf

set -e

INPUT="${1:-}"
OUTDIR="${2:-downloads/papers}"

if [ -z "$INPUT" ]; then
    echo "用法: $0 <DOI|标题> [输出目录]"
    echo "  DOI:  $0 10.1038/s41570-020-0196-x"
    echo "  标题: $0 'Protocells and RNA Self-Replication'"
    exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUTDIR="$ROOT/$OUTDIR"
mkdir -p "$OUTDIR"

MIRROR="https://www.tesble.com"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# ============================================================
# PubMed 搜索 Python 脚本
# ============================================================
pubmed_search() {
    local MODE="$1"   # "doi" or "title"
    local QUERY="$2"
    python3 -c "
import urllib.request, urllib.parse, json, sys, re

mode = '$MODE'
query = '''$QUERY'''

if mode == 'doi':
    params = {'db': 'pubmed', 'term': query + '[doi]', 'retmax': 1, 'retmode': 'json'}
else:
    params = {'db': 'pubmed', 'term': query, 'retmax': 5, 'retmode': 'json'}

url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?' + urllib.parse.urlencode(params)
req = urllib.request.Request(url, headers={'User-Agent': '$UA'})
with urllib.request.urlopen(req, timeout=15) as resp:
    result = json.loads(resp.read())
pmids = result.get('esearchresult', {}).get('idlist', [])

if not pmids:
    print('NO_RESULTS')
    sys.exit(0)

# Get summaries for all PMIDs
params2 = {'db': 'pubmed', 'id': ','.join(pmids), 'retmode': 'json'}
url2 = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?' + urllib.parse.urlencode(params2)
req2 = urllib.request.Request(url2, headers={'User-Agent': '$UA'})
with urllib.request.urlopen(req2, timeout=15) as resp:
    summary = json.loads(resp.read())

papers = []
for pmid in pmids:
    paper = summary['result'][pmid]
    doi_raw = paper.get('elocationid', '')
    doi = doi_raw.replace('doi:', '').strip() if doi_raw.startswith('doi:') else doi_raw.strip()
    title = paper.get('title', '')
    pubdate = paper.get('pubdate', '')
    year_match = re.search(r'\b(19|20)\d{2}\b', pubdate)
    year = year_match.group(0) if year_match else '????'
    papers.append({'pmid': pmid, 'doi': doi, 'title': title, 'year': year})

if mode == 'title' and len(papers) > 1:
    # 选择标题与查询词重叠最多的结果
    query_words = set(query.lower().split())
    def overlap(p):
        title_words = set(p['title'].lower().split())
        return len(query_words & title_words)
    papers.sort(key=overlap, reverse=True)

best = papers[0]
if not best['doi']:
    print('NO_DOI')
    sys.exit(0)

print(best['doi'] + '|||' + best['title'] + '|||' + best['year'])
"
}

# ============================================================
# 文件名清理
# ============================================================
sanitize_filename() {
    local RAW="$1"
    # 1. 删除换行符
    # 2. 英文冒号 → 中文冒号
    # 3. 删除末尾句号
    # 4. 替换文件名非法字符
    # 5. 合并连续下划线、去除首尾下划线
    # 6. 截断到 80 字符
    echo "$RAW" \
        | tr -d '\n\r' \
        | sed 's/:/：/g' \
        | sed 's/[.]$//' \
        | tr '/\\*?"<>|' '_' \
        | sed 's/__*/_/g' \
        | sed 's/_$//' \
        | head -c 80
}

# ============================================================
# 主流程
# ============================================================
DOI=""
TITLE=""
YEAR=""

if echo "$INPUT" | grep -qE '^10\.[0-9]{4,}/'; then
    # === DOI 模式 ===
    DOI="$INPUT"
    echo ">>> 识别为 DOI: $DOI"
    echo ">>> 查询 PubMed 获取标题..."
    META=$(pubmed_search "doi" "$DOI")
else
    # === 标题模式 ===
    echo ">>> 识别为标题，PubMed 搜索中..."
    echo "    $INPUT"
    META=$(pubmed_search "title" "$INPUT")
fi

if [ "$META" = "NO_RESULTS" ]; then
    echo "!!! PubMed 无搜索结果"
    exit 2
fi
if [ "$META" = "NO_DOI" ]; then
    echo "!!! PubMed 结果无 DOI"
    exit 3
fi

DOI=$(echo "$META" | awk -F'\\|\\|\\|' '{print $1}')
TITLE=$(echo "$META" | awk -F'\\|\\|\\|' '{print $2}')
YEAR=$(echo "$META" | awk -F'\\|\\|\\|' '{print $3}')

echo "    DOI:   $DOI"
echo "    Title: $TITLE"
echo "    Year:  $YEAR"

# === Sci-Hub 下载 ===
PAGE_URL="${MIRROR}/${DOI}"
echo ">>> 访问 Sci-Hub: $PAGE_URL"

PDF_URL=$(curl -sL -A "$UA" "$PAGE_URL" 2>/dev/null | grep -oP '<embed[^>]*src="\K[^"]+\.pdf[^"]*' | head -1)

if [ -z "$PDF_URL" ]; then
    PDF_URL=$(curl -sL -A "$UA" "$PAGE_URL" 2>/dev/null | grep -oP "location\.href\s*=\s*'\K[^']+\.pdf[^']*" | head -1)
fi

if [ -z "$PDF_URL" ]; then
    PDF_URL=$(curl -sL -A "$UA" "$PAGE_URL" 2>/dev/null | grep -oP "https?://[^\"' ]+${DOI}[^\"' ]*\.pdf[^\"' ]*" | head -1)
fi

if [ -z "$PDF_URL" ]; then
    echo "!!! 未能从 Sci-Hub 提取 PDF 链接（可能未收录）"
    exit 4
fi

# 修复 JSON 转义
PDF_URL=$(echo "$PDF_URL" | sed 's/\\\//\//g')
echo ">>> PDF 直链: $PDF_URL"

# === 生成文件名 ===
if [ -n "$YEAR" ] && [ -n "$TITLE" ] && [ "$YEAR" != "????" ]; then
    SAFE_TITLE=$(sanitize_filename "$TITLE")
    FILENAME="${YEAR}-${SAFE_TITLE}.pdf"
else
    SAFE_DOI=$(echo "$DOI" | tr '/' '_')
    FILENAME="DOI_${SAFE_DOI}.pdf"
fi

echo ">>> 文件名: $FILENAME"

# === 下载 ===
if [ -f "$OUTDIR/$FILENAME" ]; then
    echo ">>> 文件已存在，跳过下载"
else
    echo ">>> 下载中..."
    curl -sL -o "$OUTDIR/$FILENAME" -A "$UA" "$PDF_URL"
    
    if [ -f "$OUTDIR/$FILENAME" ] && [ "$(head -c 5 "$OUTDIR/$FILENAME" 2>/dev/null)" = "%PDF-" ]; then
        SIZE=$(ls -lh "$OUTDIR/$FILENAME" | awk '{print $5}')
        echo ">>> ✅ 下载成功: $OUTDIR/$FILENAME ($SIZE)"
    else
        echo "!!! 下载失败或文件不是有效 PDF"
        rm -f "$OUTDIR/$FILENAME"
        exit 5
    fi
fi
