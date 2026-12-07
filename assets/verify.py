# -*- coding: utf-8 -*-
"""
长文转网页 · 成品校验脚本

用法:
    python verify.py <成品.html> <源.docx>
    python verify.py <成品.html> <源.docx> --no-byline

源可选：不传则跳过「图片数/干货数字」的源端比对，只做成品自检。
--no-byline：用户明确要求不署名时跳过署名检查（避免假 FAIL）。

检查项:
  1. 图片: data URI 数 = 源图片数; 零外链; 零错误 MIME
  2. 锚点: 去 base64 后 href="#" 数 = 0
  3. 干货数字: 阿拉伯数字缺失 = FAIL; 中文数字缺失 = WARN(需人工判断)
  4. 营销残留: 关键词扫描, 正文命中即失败
  5. 署名: 页脚含「本文整理自」且不含 http (--no-byline 时跳过)
  6. 交互: tab / toc-row / section / data-next 数量与章节数一致
  7. 前置入口: cb-title / cb-intro / doc-tabs / chapter-toc / toc-row 缺一不可
  8. 输出 FAIL 清单, 退出码 1 表示有失败项
"""
import sys, re, os, html as H, zipfile, xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# 营销植入：必须是「动作性短语」才命中。
# 反例：项目步骤里写「准备一个承接用户的微信号」「放上二维码」是客观描述，不能误伤。
AD_WORDS = [
    "关注我", "点赞收藏", "加群", "扫码关注", "扫码添加", "私信我",
    "精神股东", "家人们", "粉丝福利", "打赏", "点个在看",
    "链接见主页", "主页链接", "加我微信", "欢迎关注", "关注公众号",
    "点击关注", "扫描二维码关注", "进群", "加好友",
]


def strip_noise(s):
    """去掉 base64 图片数据，避免误匹配"""
    return re.sub(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+", "", s)


def plain_text(s):
    """HTML → 纯文本"""
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    return H.unescape(re.sub(r"<[^>]+>", " ", s))


def norm(s):
    return re.sub(r"\s+", "", s)


def source_info(docx_path):
    """从源 docx 提取图片数与干货 token"""
    if not docx_path or not os.path.exists(docx_path):
        return None, None, None
    z = zipfile.ZipFile(docx_path)
    media = [n for n in z.namelist() if re.match(r"word/media/image\d+\.\w+$", n)]
    root = ET.fromstring(z.read("word/document.xml"))
    texts = ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]
    # 剔除「本文作者：X」「作者：X」这类署名行，避免把作者 IP 当成干货
    texts = [t for t in texts if not re.match(r"\s*(?:本文)?作者[:：]", t)]
    full = "\n".join(texts)
    # 阿拉伯数字 + 中文单位 / 百分比（硬性，缺失即 FAIL）
    tokens = set(re.findall(r"\d+(?:\.\d+)?\s*(?:万|千|百|元|块|篇|单|家|个|天|月|小时|分钟|秒|倍|%|％)", full))
    # 中文数字 + 单位（四十万 / 八万块 / 三个月 / 二十到四十）—— 改写时常有合理变体，只报 WARN
    cn_re = r"[零〇一二三四五六七八九十百千万亿两]+[多几]?(?:万|千|百|元|块|篇|单|家|个|天|月|小时|分钟|秒|倍|%|％)"
    cn_tokens = set(re.findall(cn_re, full))
    # 过滤低信息量口语量词：一个 / 两次 / 三点 等，避免误报淹没真问题
    cn_tokens = {t for t in cn_tokens if not re.fullmatch(r"[一二三两][个次下些点回遍句]", t)}
    # 英文专名（工具/平台名），长度≥4 排除 the/and 等；纯年份与作者名不算干货
    tokens |= {t for t in re.findall(r"\b[A-Za-z][A-Za-z0-9\-]{3,}\b", full)
               if not re.fullmatch(r"(?:19|20)\d{2}", t)}
    return len(media), tokens, cn_tokens


def main():
    if len(sys.argv) < 2:
        print("用法: python verify.py <成品.html> [源.docx] [--no-byline]")
        sys.exit(2)
    html_path = sys.argv[1]
    args = [a for a in sys.argv[2:] if a != "--no-byline"]
    docx_path = args[0] if args else None
    no_byline = "--no-byline" in sys.argv

    if not os.path.exists(html_path):
        print("FAIL 成品不存在:", html_path)
        sys.exit(1)

    raw = open(html_path, encoding="utf-8").read()
    clean = strip_noise(raw)
    plain = norm(plain_text(clean))
    fails = []
    warns = []

    # 1. 图片
    n_uri = len(re.findall(r'src="data:image/', raw))
    n_ext = len(re.findall(r'src="(?!data:)[^"]+"', clean))
    n_badmime = len(re.findall(r'src="data:\.', raw))
    src_imgs, src_tokens, src_cn_tokens = source_info(docx_path)
    print("[1] 图片: data URI =", n_uri, "| 源图片 =", src_imgs if src_imgs is not None else "未提供")
    if src_imgs is not None and n_uri != src_imgs:
        fails.append("图片数不符: 成品 %d / 源 %d" % (n_uri, src_imgs))
    if n_ext:
        fails.append("存在 %d 个外部 src 引用" % n_ext)
    if n_badmime:
        fails.append("存在 %d 个错误 MIME 前缀 data:." % n_badmime)

    # 2. 锚点
    n_anchor = clean.count('href="#"')
    print("[2] 锚点 href=\"#\":", n_anchor)
    if n_anchor:
        fails.append("存在 %d 个 href=\"#\" 锚点（得到大脑会过滤）" % n_anchor)

    # 3. 干货数字
    if src_tokens:
        missing = [t for t in src_tokens if norm(t) not in plain]
        cn_missing = [t for t in src_cn_tokens if norm(t) not in plain]
        print("[3] 阿拉伯数字/专名: 共", len(src_tokens), "| 缺失", len(missing))
        print("[3b] 中文数字: 共", len(src_cn_tokens), "| 未命中", len(cn_missing))
        if missing:
            fails.append("干货缺失: " + ", ".join(sorted(missing)[:20]))
        if cn_missing:
            warns.append("中文数字未命中(需人工确认是否为合理改写): " + ", ".join(sorted(cn_missing)[:20]))
    else:
        print("[3] 干货 token: 跳过（无源文档）")

    # 4. 营销残留（只在正文区扫，排除页脚署名与脚本）
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", clean, flags=re.S)
    body_plain = norm(plain_text(body))
    hits = [w for w in AD_WORDS if norm(w) in body_plain]
    print("[4] 营销残留:", hits if hits else "无")
    if hits:
        fails.append("营销关键词残留: " + ", ".join(hits))

    # 5. 署名
    if no_byline:
        print("[5] 署名: 跳过（--no-byline，用户明确要求不署名）")
    else:
        has_by = "本文整理自" in clean
        # 页脚区域（footer 或文末 500 字）不应含 http
        tail = clean[-1500:]
        tail_plain = norm(plain_text(tail))
        has_link_in_by = "http" in tail_plain
        print("[5] 署名: 含「本文整理自」=", has_by, "| 页脚含链接=", has_link_in_by)
        if not has_by:
            fails.append("页脚缺少「本文整理自」署名")
        if has_link_in_by:
            fails.append("页脚署名带了链接（应不带链接）")

    # 6. 交互结构
    n_tab = len(re.findall(r'class="tab(?: on)?"', clean))
    n_toc = len(re.findall(r'class="toc-row', clean))
    n_sec = len(re.findall(r'<section class="bd-chapter', clean))
    n_next = clean.count("data-next=")
    print("[6] 结构: tab=%d toc-row=%d section=%d data-next=%d" % (n_tab, n_toc, n_sec, n_next))
    if not (n_tab == n_toc == n_sec):
        fails.append("章节结构不一致: tab=%d toc=%d section=%d" % (n_tab, n_toc, n_sec))
    if n_next != max(0, n_sec - 1):
        fails.append("data-next 数应为 %d，实际 %d" % (n_sec - 1, n_next))
    # localStorage 前缀唯一性
    prefixes = set(re.findall(r"(?:var\s+LS\s*=\s*')([^']+)(?:-')", clean))
    print("    localStorage 前缀:", prefixes if prefixes else "未识别")

    # 7. 前置结构：标题 / 摘要 / 目录（强制入口）
    front = {
        "cb-title": bool(re.search(r'class="cb-title"', clean)),
        "cb-intro": bool(re.search(r'class="cb-intro"', clean)),
        "doc-tabs": 'id="doc-tabs"' in clean,
        "chapter-toc": bool(re.search(r'class="chapter-toc"', clean)) or 'id="doc-toc"' in clean,
    }
    print("[7] 前置结构:", front)
    missing_front = [k for k in ("cb-title", "cb-intro", "doc-tabs", "chapter-toc") if not front[k]]
    if missing_front:
        fails.append("前置入口缺失: " + ", ".join(missing_front))
    if n_toc == 0:
        fails.append("目录行 toc-row 数为 0，目录不可读")
    for k, label in (("cb-kicker", "眉题 cb-kicker"), ("hero", "标语 hero"), ("toc-summary", "目录导读 toc-summary")):
        if not re.search(r'class="%s"' % k if k != "hero" else r'<section class="hero"', clean):
            warns.append("前置增强项缺失: " + label)

    # 汇总
    print("\n" + "=" * 50)
    if warns:
        print("WARN × %d" % len(warns))
        for w in warns:
            print("  -", w)
    if fails:
        print("FAIL × %d" % len(fails))
        for f in fails:
            print("  -", f)
        sys.exit(1)
    else:
        print("PASS 全部通过" + ("（含 %d 条 WARN，需人工确认）" % len(warns) if warns else ""))
        sys.exit(0)


if __name__ == "__main__":
    main()
