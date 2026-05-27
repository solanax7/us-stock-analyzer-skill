"""
知识星球文章自动抓取脚本 v1
方案：通过 Edge 远程调试端口连接到已运行的 Edge → 复用登录状态 → 抓取文章
依赖：playwright
目标：https://wx.zsxq.com/group/88882452212242
"""
import json
import os
import sys
import time
import subprocess
from datetime import datetime

# ============ 配置区 ============
INDEX_FILE = "C:/Users/Administrator/.workbuddy/skills/us-stock-analyzer/.zsxq-index.json"
SKILL_REF_DIR = "C:/Users/Administrator/.workbuddy/skills/us-stock-analyzer/references"
GROUP_URL = "https://wx.zsxq.com/group/88882452212242"
GROUP_NAME = "常士杉知识星球"

# 浏览器配置（支持 Edge 和 Chrome）
BROWSER_TYPE = "edge"  # 可选: "edge" 或 "chrome"

if BROWSER_TYPE == "edge":
    BROWSER_USER_DATA = "C:/Users/Administrator/AppData/Local/Microsoft/Edge/User Data"
    BROWSER_EXE_PATH = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
    BROWSER_PROCESS = "msedge.exe"
else:  # chrome
    BROWSER_USER_DATA = "C:/Users/Administrator/AppData/Local/Google/Chrome/User Data"
    BROWSER_EXE_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe"
    BROWSER_PROCESS = "chrome.exe"

BROWSER_DEBUG_PORT = 9222  # 远程调试端口

# ============ 分类映射（与Patreon一致） ============
CATEGORY_KEYWORDS = {
    # 基础分析模块
    "ma120-lifeline": ["120日", "生命线", "均线", "MA120", "半年线"],
    "volume-price-behavior": ["量价", "成交量", "放量", "缩量", "量能", "测试量", "努力", "结果"],
    "weekly-13-cycle-strategy": ["13周", "时间周期", "周线", "13周战法", "17.5%"],

    # 进阶分析模块
    "institutional-behavior": ["机构", "公募", "私募", "保险", "外资", "券商自营", "正规军", "特种部队", "分歧", "见顶", "出货", "顶部", "背离", "主力分歧", "建仓", "洗盘", "拉升"],

    # 综合决策模块
    "position-management": ["3221", "仓位", "加仓", "减仓", "建仓", "止盈", "止损", "分批"],
    "nine-dimension-market-model": ["九维", "市场模型", "维度", "共振"],

    # 认知系列
    "cognitive-series": ["博弈结构", "投资本质", "修心", "认知", "周期之道", "终极资产", "55%", "冰火两重天"],
}

# ============ 强制保留的内容 ============
KEEP_KEYWORDS = [
    "直播总结", "总结", "复盘", "实战", "战绩", "案例", "研报", "分析",
    "决策", "模型", "战法", "系统", "逻辑", "框架", "星球作业",
]

# ============ 需要跳过的内容类型 ============
SKIP_KEYWORDS = [
    "直播预告", "直播通知", "今晚直播", "明天直播",
    "会员价格", "服务说明", "零距离服务",
    "运营公告", "招募", "招聘",
]

SKIP_TITLE_PATTERNS = [
    "直播预告", "直播通知", "今晚直播", "明天直播",
    "固定时间", "公告：", "通知：",
    "招募", "招聘", "助手", "小助手",
]

INVESTMENT_KEYWORDS = [
    "实战", "训练", "战绩", "案例", "分析", "研报",
    "决策", "模型", "战法", "系统", "逻辑", "框架",
    "均线", "量价", "机构", "主力", "筹码", "趋势",
    "买点", "卖点", "止损", "止盈", "仓位", "风险",
    "直播总结", "总结", "复盘",
]


def ensure_browser_debug_port() -> bool:
    """确保浏览器以远程调试模式运行"""
    browser_name = "Chrome" if BROWSER_TYPE == "chrome" else "Edge"
    try:
        import urllib.request
        urllib.request.urlopen(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}/json/version", timeout=2)
        print(f"  ✓ {browser_name} 远程调试端口已在运行")
        return True
    except:
        pass

    print(f"  -> 正在关闭现有 {browser_name} 进程...")
    subprocess.run(["taskkill", "/F", "/IM", BROWSER_PROCESS], capture_output=True, timeout=10)
    time.sleep(3)

    print(f"  -> 正在以远程调试模式启动 {browser_name}...")
    try:
        subprocess.Popen([
            BROWSER_EXE_PATH,
            f"--remote-debugging-port={BROWSER_DEBUG_PORT}",
            f"--user-data-dir={BROWSER_USER_DATA}",
            "--no-first-run",
            "--no-default-browser-check",
            "https://wx.zsxq.com"
        ])
        for _ in range(15):
            try:
                import urllib.request
                urllib.request.urlopen(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}/json/version", timeout=2)
                print(f"  ✓ {browser_name} 远程调试端口已启动")
                time.sleep(2)
                return True
            except:
                time.sleep(1)
        print("  X 等待调试端口超时")
        return False
    except Exception as e:
        print(f"  X 启动 {browser_name} 失败: {e}")
        return False


def should_skip_article(title: str, content: str = "") -> tuple[bool, str]:
    """判断文章是否应该跳过"""
    text = (title + content)[:200].lower()
    title_lower = title.lower()

    for keep_kw in KEEP_KEYWORDS:
        if keep_kw in title or keep_kw in title_lower:
            return False, ""

    has_investment_content = any(kw in title_lower or kw in text for kw in INVESTMENT_KEYWORDS)

    for pattern in SKIP_TITLE_PATTERNS:
        if pattern in title_lower:
            if has_investment_content:
                return False, ""
            return True, f"标题包含过滤词: {pattern}"

    for keyword in SKIP_KEYWORDS:
        if keyword in text:
            if has_investment_content:
                return False, ""
            return True, f"内容包含过滤词: {keyword}"

    return False, ""


def get_category(title: str, content: str) -> str:
    """根据标题和内容判断知识类别"""
    text = (title + content)[:500]
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return cat
    return "misc"


def load_index() -> dict:
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "source": "zsxq",
        "group": GROUP_NAME,
        "group_url": GROUP_URL,
        "last_check": None,
        "articles": []
    }


def save_index(index: dict):
    index["last_check"] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)


def get_fetched_ids(index: dict) -> set:
    ids = set()
    for a in index.get("articles", []):
        article_id = a.get("id", "")
        if article_id:
            ids.add(article_id)
    return ids


def fetch_article_list(page) -> list:
    """抓取知识星球文章列表"""
    print("  -> 正在打开知识星球页面...")
    page.goto(GROUP_URL, wait_until="domcontentloaded", timeout=60000)

    # 等待页面完全加载（SPA应用需要额外等待）
    print("  -> 等待页面加载...")
    time.sleep(3)

    # 检查当前URL
    current_url = page.url
    print(f"  -> 当前URL: {current_url}")

    # 尝试等待网络空闲
    try:
        page.wait_for_load_state("networkidle", timeout=30000)
        print("  -> 网络请求已完成")
    except Exception as e:
        print(f"  -> 等待网络空闲超时: {e}")

    # 额外等待让JS渲染完成
    time.sleep(5)

    # 尝试多种方式点击展开按钮
    try:
        for attempt in range(3):
            try:
                # 方法1：查找包含"展开"文本的元素
                expand = page.locator("text=展开").first
                if expand.count() > 0:
                    print("  -> 点击展开按钮...")
                    expand.click()
                    time.sleep(2)
                    break
            except:
                pass
            try:
                # 方法2：执行JS点击
                page.evaluate("""
                    () => {
                        const elements = document.querySelectorAll('*');
                        for (let el of elements) {
                            if (el.textContent.includes('展开') && el.offsetParent !== null) {
                                el.click();
                                break;
                            }
                        }
                    }
                """)
                time.sleep(2)
                break
            except:
                pass
    except Exception as e:
        print(f"  -> 展开操作失败: {e}")

    # 滚动加载更多
    print("  -> 滚动加载更多内容...")
    for scroll_round in range(30):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.5)

    # 等待滚动完成
    time.sleep(3)

    # 提取所有链接
    articles = []
    seen_urls = set()

    # 获取所有链接
    all_links = page.locator("a").all()
    print(f"  -> 页面共有 {len(all_links)} 个链接")

    # 打印所有链接用于调试（限制数量）
    print("  -> 链接列表（前30个）:")
    for i, link in enumerate(all_links[:30]):
        try:
            href = link.get_attribute("href") or ""
            text = link.inner_text(timeout=500).strip()[:40]
            print(f"    {i+1}. [{href[:70]}] - {text[:25]}")
        except:
            pass

    # 从HTML中提取所有链接（更全面）
    print("  -> 从HTML源码中提取链接...")
    page_content = page.content()
    import re

    # 提取所有 wx.zsxq.com 域名下的链接
    href_pattern = r'href=["\']([^"\']*zsxq[^"\']*)["\']'
    found_hrefs = re.findall(href_pattern, page_content, re.IGNORECASE)

    # 提取所有URL（包括相对路径）
    url_pattern = r'(?:href=["\']([^"\']+)["\']|https?://[^\s<>"\'\\]+)'
    all_urls = re.findall(url_pattern, page_content)

    # 合并并去重
    all_links_set = set()
    for href in found_hrefs + all_urls:
        if href and len(href) > 10:
            all_links_set.add(href)

    print(f"  -> 从HTML中发现 {len(all_links_set)} 个链接")

    # 提取真实话题链接（articles.zsxq.com 格式）
    # 排除：微信读书搜索、网盘链接、小程序页面、群组首页

    # 优先提取真实话题（articles.zsxq.com 格式）
    for href in all_links_set:
        try:
            clean_href = href.strip()
            if clean_href.startswith("//"):
                clean_href = "https:" + clean_href
            elif clean_href.startswith("/"):
                clean_href = "https://wx.zsxq.com" + clean_href

            if not clean_href or clean_href in seen_urls:
                continue

            # 只处理 articles.zsxq.com 格式的真实话题
            if "articles.zsxq.com" not in clean_href:
                continue

            seen_urls.add(clean_href)

            # 从链接文本提取标题
            title = ""
            for link_el in all_links:
                el_href = link_el.get_attribute("href") or ""
                if "articles.zsxq.com" in el_href and el_href == clean_href:
                    try:
                        title = link_el.inner_text(timeout=500).strip()
                        if title:
                            title = " ".join(title.split())[:200]
                    except:
                        pass
                    break

            if not title or len(title) < 3:
                title = f"话题 {len(articles)+1}"

            articles.append({
                "id": str(hash(clean_href)),
                "title": title,
                "url": clean_href
            })
        except:
            continue

    print(f"  -> 共发现 {len(articles)} 个真实话题")
    return articles


def fetch_article_content(page, url: str, article_id: str = "") -> dict:
    """抓取单个话题的详细内容"""
    print(f"  -> 抓取话题: {url[:60] if url else 'inline'}...")

    try:
        if url:
            page.goto(url, wait_until="networkidle", timeout=60000)
        time.sleep(5)

        # 获取标题
        title = ""
        for sel in ["h1", "h2", ".title", "[class*='title']", "[class*='heading']"]:
            try:
                el = page.locator(sel).first
                if el.count() > 0:
                    t = el.inner_text(timeout=3000).strip()
                    if t and len(t) > 3:
                        title = t
                        break
            except:
                pass

        # 获取内容
        content = ""
        for sel in [
            ".content",
            ".text",
            "[class*='content']",
            "[class*='text']",
            "[class*='body']",
            "article",
            "main",
            ".main",
        ]:
            try:
                el = page.locator(sel).first
                if el.count() > 0:
                    text = el.inner_text(timeout=5000).strip()
                    if len(text) > len(content):
                        content = text
            except:
                pass

        if not content:
            content = page.inner_text("body")

        # 检测是否为需要登录/付费的内容
        is_blocked = False
        block_indicators = [
            "登录后可见", "加入星球", "付费", "解锁",
            "登录", "立即加入", "购买",
        ]
        for indicator in block_indicators:
            if indicator in content[:500]:
                is_blocked = True
                break

        print(f"  -> 提取完成，内容长度: {len(content)} 字符{' [需登录/付费]' if is_blocked else ''}")
        return {
            "title": title or "无标题",
            "content": content,
            "has_image": page.locator("img").count() > 0,
            "url": url,
            "is_blocked": is_blocked
        }
    except Exception as e:
        print(f"  X 抓取失败: {e}")
        return None


def extract_inline_content(page, article_id: str) -> dict:
    """尝试提取当前页面内嵌的内容（不跳转页面）"""
    try:
        # 查找当前页面中的话题卡片
        selector = f"[data-id='{article_id}'], [data-topic-id='{article_id}'], article[id='{article_id}']"
        item = page.locator(selector).first
        if item.count() == 0:
            return None

        title = ""
        try:
            title_el = item.locator(".title, h2, h3, [class*='title']").first
            title = title_el.inner_text(timeout=2000).strip()
        except:
            pass

        content = ""
        try:
            content_el = item.locator(".content, .text, [class*='content'], [class*='text']").first
            content = content_el.inner_text(timeout=3000).strip()
        except:
            pass

        if not content:
            try:
                content = item.inner_text(timeout=3000).strip()
            except:
                pass

        return {
            "title": title or "无标题",
            "content": content,
            "has_image": item.locator("img").count() > 0,
            "url": "",
            "is_blocked": False
        }
    except:
        return None


def save_to_skill(article: dict, category: str):
    """保存到技能目录"""
    if category == "misc":
        filename = f"misc-{datetime.now().strftime('%Y%m%d')}.md"
    else:
        filename = f"{category}.md"
    filepath = os.path.join(SKILL_REF_DIR, filename)

    mode = "a" if os.path.exists(filepath) else "w"
    with open(filepath, mode, encoding="utf-8") as f:
        if mode == "a":
            f.write("\n\n---\n\n")
        f.write(f"# {article['title']}\n\n")
        f.write(f"> 来源：知识星球 ({article['url']})\n")
        f.write(f"> 抓取时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        f.write(article['content'])

    print(f"  -> 已保存到: references/{filename}")
    return filename


def main():
    from playwright.sync_api import sync_playwright

    print("=== 知识星球文章自动抓取 ===")
    print(f"星球: {GROUP_NAME}")
    print(f"页面: {GROUP_URL}")
    print()

    browser_name = "Chrome" if BROWSER_TYPE == "chrome" else "Edge"

    # 确保浏览器以远程调试模式运行
    print(f"【准备】启动 {browser_name} 远程调试模式...")
    if not ensure_browser_debug_port():
        print(f"X 无法启动 {browser_name} 远程调试模式")
        return

    print()

    with sync_playwright() as p:
        try:
            print(f"正在连接到 {browser_name} 远程调试端口 ({BROWSER_DEBUG_PORT})...")
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}")
            print(f"  ✓ 已连接到 {browser_name}")

            contexts = browser.contexts
            context = contexts[0] if contexts else browser.new_context()

            if context.pages:
                page = context.pages[0]
            else:
                page = context.new_page()

            # 验证知识星球登录状态
            print("验证知识星球登录状态...")
            page.goto("https://wx.zsxq.com", wait_until="domcontentloaded", timeout=60000)
            time.sleep(5)

            current_url = page.url
            print(f"  [调试] 页面 URL: {current_url}")

            # 检查是否需要登录
            if "login" in current_url.lower() or "登录" in page.inner_text("body")[:500]:
                print("  ⚠️ 需要登录，请在 Edge 中登录知识星球后重试")
                print("  -> 提示：确保您的 Edge 浏览器已登录知识星球")
                browser.close()
                return

            print("  ✓ 已登录知识星球")
            print("  ✓ 开始抓取...")
            print()

            # 抓取文章列表
            print("【第一步】获取话题列表")
            articles = fetch_article_list(page)

            if not articles:
                print("X 没有发现任何话题")
                browser.close()
                return

            # 去重
            print()
            print("【第二步】去重检查")
            index = load_index()
            fetched_ids = get_fetched_ids(index)

            new_articles = []
            for a in articles:
                if a["id"] not in fetched_ids:
                    new_articles.append(a)

            print(f"  总计 {len(articles)} 篇，已抓取 {len(fetched_ids)} 篇，新文章 {len(new_articles)} 篇")

            if not new_articles:
                print("  ✓ 没有新内容需要抓取")
                save_index(index)
                print("\n完成！")
                browser.close()
                return

            # 抓取内容
            print()
            print(f"【第三步】抓取 {len(new_articles)} 篇新内容")
            skipped_count = 0
            saved_count = 0

            for i, article_meta in enumerate(new_articles, 1):
                print(f"\n  进度: {i}/{len(new_articles)}")

                # 检查标题
                should_skip, skip_reason = should_skip_article(article_meta["title"])
                if should_skip:
                    print(f"  -> ⏭️ 跳过: {skip_reason}")
                    skipped_count += 1
                    index["articles"].append({
                        "id": article_meta["id"],
                        "title": article_meta["title"],
                        "url": article_meta["url"],
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "fetched": True,
                        "category": "跳过",
                        "note": skip_reason,
                        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                    })
                    save_index(index)
                    continue

                # 获取内容
                article = fetch_article_content(page, article_meta["url"], article_meta["id"])
                if not article:
                    continue

                # 再次检查内容
                should_skip, skip_reason = should_skip_article(article["title"], article["content"])
                if should_skip:
                    print(f"  -> ⏭️ 跳过: {skip_reason}")
                    skipped_count += 1
                    index["articles"].append({
                        "id": article_meta["id"],
                        "title": article["title"],
                        "url": article["url"],
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "fetched": True,
                        "category": "跳过",
                        "note": skip_reason,
                        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                    })
                    save_index(index)
                    continue

                category = get_category(article["title"], article["content"])
                print(f"  -> 分类: {category}")

                # 检测是否被锁定
                is_blocked = article.get("is_blocked", False) or len(article["content"]) < 200
                if is_blocked:
                    print(f"  -> ⚠️ 检测到内容锁定，仅保存预览")
                    article["content"] = f"[内容已锁定 - 当前无法访问]\n\n--- 内容预览 ---\n\n{article['content'][:1000]}"

                saved_file = save_to_skill(article, category)
                saved_count += 1

                index["articles"].append({
                    "id": article_meta["id"],
                    "title": article["title"],
                    "url": article["url"],
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "fetched": True,
                    "saved_as": saved_file,
                    "category": category,
                    "is_blocked": is_blocked,
                    "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                })

                save_index(index)
                time.sleep(3)

            browser.close()

            print()
            print("=" * 40)
            print(f"✓ 完成！本次处理 {len(new_articles)} 篇新内容")
            print(f"  - 已存储: {saved_count} 篇")
            print(f"  - 已跳过: {skipped_count} 篇")
            print(f"✓ 索引已更新: {INDEX_FILE}")
            print("=" * 40)

        except Exception as e:
            print(f"X 运行失败: {e}")
            import traceback
            traceback.print_exc()
            return


if __name__ == "__main__":
    main()
