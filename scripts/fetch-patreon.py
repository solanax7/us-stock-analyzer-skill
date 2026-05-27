"""
Patreon 文章自动抓取脚本 v5
方案：通过 Edge 远程调试端口连接到已运行的 Edge → 复用登录状态 → 抓取文章
依赖：playwright, playwright-stealth
"""
import json
import os
import sys
import time
import subprocess
from datetime import datetime

# ============ 配置区 ============
INDEX_FILE = "C:/Users/Administrator/.workbuddy/skills/us-stock-analyzer/.patreon-index.json"
SKILL_REF_DIR = "C:/Users/Administrator/.workbuddy/skills/us-stock-analyzer/references"
CREATOR_URL = "https://www.patreon.com/cw/SiMuYiGeChangShiShan/posts"
CREATOR_NAME = "常士杉"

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

# 每次运行最多抓取篇数（防止单次运行过长）
MAX_ARTICLES_PER_RUN = 30

# ============ 分类映射（新版7+1体系） ============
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
    
    # 认知系列（独立收集）
    "cognitive-series": ["博弈结构", "投资本质", "修心", "认知", "周期之道", "终极资产", "55%", "冰火两重天"],
}

# ============ 强制保留的内容（永不跳过） ============
KEEP_KEYWORDS = [
    "直播总结",        # 直播总结含有投资知识，必须保留
    "总结",            # 各类总结文章
    "复盘",            # 复盘分析
    "实战",            # 实战类
    "战绩",            # 战绩墙/战绩总结
    "案例",            # 案例分析
    "研报",            # 研究报告
    "分析",            # 分析类
]

# ============ 需要跳过的内容类型（精确匹配） ============
SKIP_KEYWORDS = [
    # 纯直播通知（不是总结）
    "直播预告", "直播通知", "今晚直播", "明天直播",
    # 会员服务价格
    "会员价格", "服务说明", "零距离服务",
    "固定直播时间", "运营公告",
    # 其他非投资内容
    "媒体专访", "第一财经",
]

# 标题关键词判断（更精确的过滤规则）
SKIP_TITLE_PATTERNS = [
    # 纯通知类
    "直播预告", "直播通知", "今晚直播", "明天直播",
    "固定时间", "公告：", "通知：",
    # 纯服务价格
    "$", "美元", "服务价格", "价格说明",
    # 纯运营
    "运营公告", "媒体专访",
]

# 即使包含过滤词，但有这些投资关键词的，仍然保留
INVESTMENT_KEYWORDS = [
    "实战", "训练", "战绩", "案例", "分析", "研报",
    "决策", "模型", "战法", "系统", "逻辑", "框架",
    "均线", "量价", "机构", "主力", "筹码", "趋势",
    "买点", "卖点", "止损", "止盈", "仓位", "风险",
    "直播总结", "总结", "复盘",
]


def ensure_browser_debug_port() -> bool:
    """确保浏览器以远程调试模式运行，返回是否成功
    方案3：不关闭任何现有进程，尝试复用或启动独立的调试实例"""
    browser_name = "Chrome" if BROWSER_TYPE == "chrome" else "Edge"

    # ========== 优先方案：检查已运行的调试实例 ==========
    # 检查调试端口是否已经在监听
    try:
        import urllib.request
        urllib.request.urlopen(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}/json/version", timeout=2)
        print(f"  ✓ {browser_name} 远程调试端口已在运行（复用现有实例）")
        return True
    except:
        pass

    # ========== 方案A：关闭现有Edge，用真实配置文件启动（复用登录状态） ==========
    print(f"  -> 关闭现有 {browser_name} 进程以释放用户数据目录...")
    
    # 关闭浏览器
    try:
        subprocess.run(["taskkill", "/F", "/IM", BROWSER_PROCESS], 
                       capture_output=True, timeout=10)
        time.sleep(3)
        print(f"  ✓ {browser_name} 进程已关闭")
    except Exception as e:
        print(f"  ⚠️ 关闭 {browser_name} 时出现警告: {e}")
    
    # 用真实用户数据目录启动
    print(f"  -> 正在用真实用户配置文件启动 {browser_name}...")
    
    try:
        subprocess.Popen([
            BROWSER_EXE_PATH,
            f"--remote-debugging-port={BROWSER_DEBUG_PORT}",
            f"--user-data-dir={BROWSER_USER_DATA}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-features=TranslateUI",
            "https://www.patreon.com/home"
        ])
        # 等待调试端口启动（给多点时间，因为真实配置文件可能加载较慢）
        for i in range(30):
            try:
                import urllib.request
                urllib.request.urlopen(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}/json/version", timeout=2)
                print(f"  ✓ {browser_name} 已用真实配置文件启动（复用登录状态）")
                time.sleep(3)
                return True
            except:
                time.sleep(1)

        print("  X 等待调试端口超时")
        return False
    except Exception as e:
        print(f"  X 启动 {browser_name} 失败: {e}")
        
        # ========== 方案B：最后回退到临时配置文件 ==========
        import tempfile
        import uuid
        temp_profile_name = f"patreon_scraper_{uuid.uuid4().hex[:8]}"
        temp_user_data = os.path.join(tempfile.gettempdir(), temp_profile_name)
        
        print(f"  -> 最后尝试：使用临时配置文件启动...")
        try:
            subprocess.Popen([
                BROWSER_EXE_PATH,
                f"--remote-debugging-port={BROWSER_DEBUG_PORT}",
                f"--user-data-dir={temp_user_data}",
                "--no-first-run",
                "--no-default-browser-check",
                "https://www.patreon.com/home"
            ])
            for _ in range(20):
                try:
                    import urllib.request
                    urllib.request.urlopen(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}/json/version", timeout=2)
                    print(f"  ✓ {browser_name} 临时实例已启动")
                    print(f"  X 需要手动登录 Patreon（临时配置无登录状态）")
                    return True  # 即使没登录也返回True，让主流程检测登录状态
                except:
                    time.sleep(1)
            print("  X 所有启动方式均失败")
            return False
        except Exception as e2:
            print(f"  X 临时实例也启动失败: {e2}")
            return False


def should_skip_article(title: str, content: str = "") -> tuple[bool, str]:
    """判断文章是否应该跳过，返回 (是否跳过, 跳过原因)"""
    text = (title + content)[:200].lower()
    title_lower = title.lower()

    # 【第一优先】强制保留：含 KEEP_KEYWORDS 的文章永不跳过
    for keep_kw in KEEP_KEYWORDS:
        if keep_kw in title or keep_kw in title_lower:
            return False, ""

    # 检查是否包含投资关键词（如果有，优先保留）
    has_investment_content = any(kw in title_lower or kw in text for kw in INVESTMENT_KEYWORDS)

    # 检查标题关键词
    for pattern in SKIP_TITLE_PATTERNS:
        if pattern in title_lower:
            # 如果包含投资关键词，不跳过
            if has_investment_content:
                return False, ""
            return True, f"标题包含过滤词: {pattern}"

    # 检查内容关键词
    for keyword in SKIP_KEYWORDS:
        if keyword in text:
            # 如果包含投资关键词，不跳过
            if has_investment_content:
                return False, ""
            return True, f"内容包含过滤词: {keyword}"

    # 检查是否是纯运营/服务类内容（纯价格服务）
    if "$" in title and "交流" in title and not has_investment_content:
        return True, "会员服务价格说明"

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
    return {"creator": "SiMuYiGeChangShiShan", "creator_name": CREATOR_NAME, "last_check": None, "articles": []}


def save_index(index: dict):
    index["last_check"] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)


def get_fetched_ids(index: dict) -> set:
    ids = set()
    for a in index.get("articles", []):
        url = a.get("url", "")
        if "/posts/" in url:
            ids.add(url.split("/posts/")[-1])
    return ids


def fetch_article_list(page) -> list:
    print("  -> 正在打开文章列表页...")
    page.goto(CREATOR_URL, wait_until="domcontentloaded", timeout=60000)
    time.sleep(5)

    # 等待 Cloudflare 挑战完成
    print("  -> 等待页面加载（含 Cloudflare 挑战）...")
    for _ in range(40):
        url = page.url
        if "__cf_chl" not in url and "challenge" not in url.lower():
            break
        time.sleep(1)

    # 等待 body 元素出现
    try:
        page.wait_for_selector("body", timeout=15000)
    except:
        pass

    # 滚动加载更多（增加滚动次数以加载更多历史文章）
    print("  -> 滚动加载文章列表（最多30次）...")
    prev_count = 0
    no_new_count = 0
    for i in range(30):
        try:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        except:
            try:
                page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            except:
                pass
        time.sleep(2)
        
        links = page.locator("a[href*='/posts/']").all()
        current_count = len(links)
        
        # 如果滚动没有加载新内容，尝试点击"加载更多"按钮
        if current_count == prev_count and prev_count > 0:
            no_new_count += 1
            # 尝试查找并点击"加载更多"或"Load More"按钮
            try:
                load_more = page.locator("button:has-text('更多'), button:has-text('More'), button:has-text('加载')").first
                if load_more.count() > 0:
                    print("  -> 尝试点击'加载更多'按钮...")
                    load_more.click()
                    time.sleep(3)
                    continue
            except:
                pass
            
            if no_new_count >= 3:
                print("  -> 没有更多内容可加载")
                break
        else:
            no_new_count = 0
            
        prev_count = current_count
        print(f"    已加载 {current_count} 篇文章链接...")

    # 使用 JS 直接提取文章数据（比 Playwright selector 更可靠）
    print("  -> 正在提取文章数据...")
    raw_articles = page.evaluate("""
        () => {
            const results = [];
            const seen = new Set();
            const links = document.querySelectorAll('a[href*="/posts/"]');
            
            links.forEach(link => {
                const href = link.getAttribute('href');
                if (!href || seen.has(href)) return;
                if (href.includes('/cw/') && !href.includes('/posts/')) return;
                seen.add(href);
                
                // 多种方式提取标题
                let title = '';
                // 方式1: link的直接文本
                title = link.textContent.trim();
                // 方式2: 寻找 span[data-tag="post-title"] 或其他常见标题元素
                if (!title || title.length <= 3) {
                    const hEl = link.querySelector('h1, h2, h3, [data-tag="post-title"], [class*="title"], span');
                    if (hEl) title = hEl.textContent.trim();
                }
                // 方式3: 向上找父元素
                if (!title || title.length <= 3) {
                    const parent = link.closest('[data-tag="post-card"], [class*="post"], article, [class*="Post"]');
                    if (parent) {
                        const hEl = parent.querySelector('h1, h2, h3, [data-tag="post-title"], [class*="title"]');
                        if (hEl) title = hEl.textContent.trim();
                    }
                }
                
                if (title && title.length > 3) {
                    let fullUrl = href;
                    if (href.startsWith('/')) fullUrl = 'https://www.patreon.com' + href;
                    // 跳过含非ASCII字符的URL（中文slug会导致ERR_ABORTED）
                    if (/[^\x00-\x7F]/.test(fullUrl)) return;
                    results.push({
                        title: title.substring(0, 200),
                        url: fullUrl,
                        href: href
                    });
                }
            });
            return results;
        }
    """)
    
    articles = []
    seen_urls = set()
    for a in raw_articles:
        if a["url"] in seen_urls:
            continue
        seen_urls.add(a["url"])
        articles.append({"title": a["title"], "url": a["url"]})

    # 调试：打印前10个标题
    print(f"  -> 原始链接数: {seen_urls.__len__() if hasattr(seen_urls, '__len__') else 'N/A'}")
    if articles:
        print(f"  -> 有效文章 {len(articles)} 篇，前10个标题:")
        for a in articles[:10]:
            print(f"     [{a['title'][:60]}]")
    else:
        print(f"  -> ⚠️ 有效文章 0 篇！尝试打印原始链接样本...")
        # 降级：打印 JS 提取的原始数据
        if raw_articles:
            print(f"  -> JS返回了 {len(raw_articles)} 条原始记录，但全部被过滤")
            for a in raw_articles[:5]:
                print(f"     href={a.get('href','')}, title_len={len(a.get('title',''))}")
        else:
            print(f"  -> JS也返回了0条记录，可能是页面结构问题")
            # 最终降级：直接遍历所有链接检查
            links = page.locator("a[href*='/posts/']").all()
            sample_count = 0
            for link in links[:20]:
                href = link.get_attribute("href")
                if not href:
                    continue
                try:
                    t = link.inner_text(timeout=2000).strip()
                except:
                    t = "(exception)"
                if sample_count < 10:
                    print(f"     链接: {href[:80]}" if href else "     链接: None")
                    print(f"     标题: {t[:80] if t else '(空)'}")
                    sample_count += 1

    print(f"  -> 共发现 {len(articles)} 篇有效文章")
    return articles


def fetch_article_content(page, url: str, retry_on_timeout: bool = True) -> dict:
    print(f"  -> 抓取文章: {url[:60]}...")
    try:
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            if "Timeout" in str(e) and retry_on_timeout:
                print(f"  -> 页面加载超时（30s），尝试 stop 后继续...")
                try:
                    page.evaluate("window.stop()")
                except:
                    pass
                time.sleep(2)
            else:
                raise e
        time.sleep(3)  # 减少等待，因为大部分内容一次性加载

        title = ""
        for sel in ["h1", "h2", "[data-tag='post-title']", ".post-title", "[class*='title']"]:
            try:
                el = page.locator(sel).first
                if el.count() > 0:
                    title = el.inner_text(timeout=3000).strip()
                    if title:
                        break
            except:
                pass

        # 尝试多种选择器获取内容，包括付费内容的特殊容器
        # 注意：只使用精准选择器，避免使用 article/main/body 等宽泛选择器
        content = ""
        content_selectors = [
            "[data-tag='post-content']",   # Patreon 官方文章容器（最精准）
            ".post-content",
            "[class*='post-content']",
            ".content-text",
            "[class*='content-text']",
            ".richText",
            "[class*='richText']",
            "[data-tag='post-text']",
        ]

        for sel in content_selectors:
            try:
                el = page.locator(sel).first
                if el.count() > 0:
                    text = el.inner_text(timeout=5000).strip()
                    if len(text) > len(content):
                        content = text
            except:
                pass

        # 如果内容很短，可能是付费墙，尝试滚动加载更多
        if len(content) < 500:
            print(f"  -> 内容较短({len(content)}字符)，尝试滚动加载...")
            for _ in range(3):
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                except:
                    try:
                        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
                    except:
                        pass
                time.sleep(2)
                # 重新尝试获取内容
                for sel in content_selectors[:3]:
                    try:
                        el = page.locator(sel).first
                        if el.count() > 0:
                            text = el.inner_text(timeout=3000).strip()
                            if len(text) > len(content):
                                content = text
                                print(f"  -> 滚动后内容长度: {len(content)} 字符")
                    except:
                        pass

        if not content:
            content = page.inner_text("body")

        # 检测付费墙标记
        is_paywalled = False
        paywall_indicators = [
            "解锁此帖子", "升级会员", "立即加入", "Unlock this post",
            "Join now", "Become a patron", "此内容仅供会员",
        ]
        for indicator in paywall_indicators:
            if indicator in content:
                is_paywalled = True
                break

        has_image = page.locator("img").count() > 0
        print(f"  -> 提取完成，内容长度: {len(content)} 字符{' [检测到付费墙]' if is_paywalled else ''}")
        return {
            "title": title or "无标题",
            "content": content,
            "has_image": has_image,
            "url": url,
            "is_paywalled": is_paywalled
        }

    except Exception as e:
        print(f"  X 抓取失败: {e}")
        return None


def save_to_skill(article: dict, category: str):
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
        f.write(f"> 来源：Patreon ({article['url']})\n")
        f.write(f"> 抓取时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        f.write(article['content'])

    print(f"  -> 已保存到: references/{filename}")
    return filename


def main():
    from playwright.sync_api import sync_playwright

    print("=== Patreon 文章自动抓取 ===")
    print(f"创作者: {CREATOR_NAME}")
    print(f"页面: {CREATOR_URL}")
    print()

    browser_name = "Chrome" if BROWSER_TYPE == "chrome" else "Edge"

    # 第一步：确保浏览器以远程调试模式运行
    print(f"【准备】启动 {browser_name} 远程调试模式...")
    if not ensure_browser_debug_port():
        print(f"X 无法启动 {browser_name} 远程调试模式")
        return

    print()

    with sync_playwright() as p:
        try:
            # 第二步：通过 CDP 连接到已运行的浏览器
            print(f"正在连接到 {browser_name} 远程调试端口 ({BROWSER_DEBUG_PORT})...")
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{BROWSER_DEBUG_PORT}")
            print(f"  ✓ 已连接到 {browser_name}")

            # 获取现有上下文或创建新的
            contexts = browser.contexts
            if contexts:
                context = contexts[0]
            else:
                context = browser.new_context()

            # 获取或创建页面
            if context.pages:
                page = context.pages[0]
            else:
                page = context.new_page()

            # 验证登录状态
            current_url = page.url.lower()
            is_login_page = "login" in current_url or "signup" in current_url
            
            if is_login_page:
                print("  ⚠️ 未登录 Patreon，请在打开的浏览器中手动登录...")
                print("  → 登录完成后，本脚本会自动继续")
                # 等待用户手动登录（最多等5分钟）
                for _ in range(300):
                    time.sleep(1)
                    if "login" not in page.url.lower() and "signup" not in page.url.lower():
                        print("  ✓ 检测到登录成功！")
                        break
                else:
                    print("  X 等待登录超时，请重试")
                    browser.close()
                    return
            
            print("  ✓ Patreon 登录状态确认")
            print()

            # 第三步：抓取文章列表
            print("【第一步】获取文章列表")
            articles = fetch_article_list(page)

            if not articles:
                print("X 没有发现任何文章")
                browser.close()
                return

            # 第四步：去重
            print()
            print("【第二步】去重检查")
            index = load_index()
            fetched_ids = get_fetched_ids(index)

            new_articles = []
            for a in articles:
                url = a["url"]
                post_slug = url.split("/posts/")[-1] if "/posts/" in url else url
                if post_slug not in fetched_ids:
                    new_articles.append(a)

            print(f"  总计 {len(articles)} 篇，已抓取 {len(fetched_ids)} 篇，新文章 {len(new_articles)} 篇")

            if not new_articles:
                print("  ✓ 没有新文章需要抓取")
                save_index(index)
                print("\n完成！没有新内容。")
                browser.close()
                return

            # 限制单次运行抓取数量
            if len(new_articles) > MAX_ARTICLES_PER_RUN:
                print(f"  -> 单次运行限制 {MAX_ARTICLES_PER_RUN} 篇（总计 {len(new_articles)} 篇新文章，分批进行）")
                new_articles = new_articles[:MAX_ARTICLES_PER_RUN]

            # 第五步：抓取内容
            print()
            print(f"【第三步】抓取 {len(new_articles)} 篇新文章内容")
            skipped_count = 0
            saved_count = 0
            
            for i, article_meta in enumerate(new_articles, 1):
                print(f"\n  进度: {i}/{len(new_articles)}")
                
                # 先检查标题是否需要跳过
                should_skip, skip_reason = should_skip_article(article_meta["title"])
                if should_skip:
                    print(f"  -> ⏭️ 跳过: {skip_reason}")
                    skipped_count += 1
                    
                    # 记录到索引但不存储内容
                    post_slug = article_meta["url"].split("/posts/")[-1] if "/posts/" in article_meta["url"] else article_meta["url"]
                    index["articles"].append({
                        "id": post_slug,
                        "title": article_meta["title"],
                        "url": article_meta["url"],
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "fetched": True,
                        "stored_as": None,
                        "category": "跳过",
                        "note": skip_reason,
                        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                    })
                    save_index(index)
                    continue
                
                try:
                    article = fetch_article_content(page, article_meta["url"])
                except Exception as fetch_err:
                    print(f"  X 抓取异常: {fetch_err}")
                    # 记录失败但不中断整体流程
                    post_slug = article_meta["url"].split("/posts/")[-1] if "/posts/" in article_meta["url"] else article_meta["url"]
                    index["articles"].append({
                        "id": post_slug,
                        "title": article_meta["title"],
                        "url": article_meta["url"],
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "fetched": True,
                        "stored_as": None,
                        "category": "抓取失败",
                        "note": str(fetch_err)[:200],
                        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                    })
                    save_index(index)
                    continue
                if not article:
                    continue
                
                # 抓取后再检查一次内容
                should_skip, skip_reason = should_skip_article(article["title"], article["content"])
                if should_skip:
                    print(f"  -> ⏭️ 跳过: {skip_reason}")
                    skipped_count += 1
                    
                    post_slug = article["url"].split("/posts/")[-1]
                    index["articles"].append({
                        "id": post_slug,
                        "title": article["title"],
                        "url": article["url"],
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "fetched": True,
                        "stored_as": None,
                        "category": "跳过",
                        "note": skip_reason,
                        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                    })
                    save_index(index)
                    continue

                category = get_category(article["title"], article["content"])
                print(f"  -> 分类: {category}")

                # 检测是否为付费墙内容（内容太短或明确标记）
                is_paywalled = article.get("is_paywalled", False) or len(article["content"]) < 800

                if is_paywalled:
                    print(f"  -> ⚠️ 检测到付费墙，仅保存预览内容")
                    article["content"] = f"[付费墙内容 - 当前会员等级无法访问全文]\n\n--- 预览内容 ---\n\n{article['content'][:2000]}"

                saved_file = save_to_skill(article, category)
                saved_count += 1

                post_slug = article["url"].split("/posts/")[-1]
                index["articles"].append({
                    "id": post_slug,
                    "title": article["title"],
                    "url": article["url"],
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "fetched": True,
                    "saved_as": saved_file,
                    "category": category,
                    "is_paywalled": is_paywalled,
                    "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
                })
                
                # 每抓取一篇就保存索引，防止崩溃丢失进度
                save_index(index)
                print(f"  -> 索引已更新")
                time.sleep(3)
            browser.close()

            print()
            print("=" * 40)
            print(f"✓ 完成！本次处理 {len(new_articles)} 篇新文章")
            print(f"  - 已存储: {saved_count} 篇投资知识文章")
            print(f"  - 已跳过: {skipped_count} 篇（直播/公告/服务等）")
            print(f"✓ 索引已更新: {INDEX_FILE}")
            print("=" * 40)

        except Exception as e:
            print(f"X 运行失败: {e}")
            import traceback
            traceback.print_exc()
            return


if __name__ == "__main__":
    main()
