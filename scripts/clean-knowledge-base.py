#!/usr/bin/env python3
"""
知识库清洗脚本 - 剔除投资无关内容，去重，整理有用知识
"""
import re
import json
import os

SKILL_DIR = "C:/Users/Administrator/.workbuddy/skills/us-stock-analyzer"
REFS_DIR = os.path.join(SKILL_DIR, "references")
INDEX_FILE = os.path.join(SKILL_DIR, ".patreon-index.json")

# 无关内容关键词（包含这些的内容块将被删除）
IRRELEVANT_KEYWORDS = [
    "爱你们一万年",
    "59.99", "99.99",
    "个股决策交流",
    "产业赛道决策交流",
    "两届私募冠军常士杉：个股决策",
    "两届私募冠军常士杉.*产业赛道",
    "限量一对一开放",
    "主页.*文章.*合集.*聊天.*商店.*会籍",
    "重新加入",
    "条留言",
    "大爱杉哥",
    "真有一万三",
    "拜见老师",
    "红鲤鱼",
    "管理风险，铭记于心",
    "小马",
    "各位球友.*新年好",
    "辞旧迎新.*春风策马",
    "马年长红",
    "阖家欢乐",
    "新春寄语",
    "pan.baidu.com",
    "pan.quark.cn",
    "youtu.be/",
    "youtube.com/live",
]

# Patreon UI 垃圾关键词
PATREON_UI_JUNK = [
    "主页", "文章", "合集", "聊天", "商店", "会籍", "重新加入",
    "Patreon会员专区",
    r"\d+ 小时前", r"\d+ 天前", r"昨天", r"今日",
    r"^\d+$",  # 纯数字行（点赞数等）
    "条留言", "管理风险", "大爱杉哥",
]

def is_irrelevant_content(text):
    """判断一段内容是否包含无关关键词"""
    for kw in IRRELEVANT_KEYWORDS:
        if re.search(kw, text):
            return True
    return False

def clean_patreon_ui_junk(text):
    """清除 Patreon UI 垃圾行"""
    lines = text.split('\n')
    cleaned = []
    for line in lines:
        strip = line.strip()
        # 跳过纯数字行（点赞数等）
        if re.match(r'^\d+$', strip):
            continue
        # 跳过 UI 元素
        if strip in ["主页", "文章", "合集", "聊天", "商店", "会籍", "重新加入"]:
            continue
        # 跳过时间标记行
        if re.search(r'\d+小时前|\d+天前|昨天|今日', strip):
            continue
        cleaned.append(line)
    return '\n'.join(cleaned)

def split_articles(content):
    """按 # 标题 分割文章"""
    # 用正则找出所有 # 开头的标题行
    pattern = r'(?m)^(# .+)$'
    parts = re.split(pattern, content)
    # parts[0] 是文件开头到第一个 # 之间的内容（通常是文件说明）
    # parts[1] 是第一个标题，parts[2] 是内容，parts[3] 是第二个标题...
    articles = []
    i = 1
    while i < len(parts) - 1:
        title = parts[i].strip('#').strip()
        body = parts[i + 1] if i + 1 < len(parts) else ''
        articles.append({'title': title, 'body': body})
        i += 2
    return articles, (parts[0] if parts else '')

def deduplicate_articles(articles):
    """按标题去重"""
    seen = {}
    result = []
    for art in articles:
        title = art['title']
        if title not in seen:
            seen[title] = True
            result.append(art)
    return result

def clean_file(filepath):
    """清洗单个文件"""
    print(f"\n清理文件: {os.path.basename(filepath)}")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_len = len(content)
    
    # 按文章分割
    articles, header = split_articles(content)
    print(f"  发现文章数: {len(articles)}")
    
    # 去重
    articles = deduplicate_articles(articles)
    print(f"  去重后: {len(articles)}")
    
    # 过滤无关内容
    kept = []
    removed = 0
    for art in articles:
        full_text = art['title'] + '\n' + art['body']
        if is_irrelevant_content(full_text):
            removed += 1
            print(f"  ❌ 删除无关: {art['title'][:40]}")
        else:
            # 清理 UI 垃圾
            art['body'] = clean_patreon_ui_junk(art['body'])
            kept.append(art)
    
    print(f"  保留: {len(kept)}, 删除无关: {removed}")
    
    # 重建文件
    with open(filepath, 'w', encoding='utf-8') as f:
        for art in kept:
            f.write('\n' + '# ' + art['title'] + '\n\n')
            f.write(art['body'].strip() + '\n')
    
    new_len = os.path.getsize(filepath)
    print(f"  文件大小: {original_len//1024}KB → {new_len//1024}KB")
    
    return len(kept), removed

def main():
    print("=== 知识库清洗开始 ===")
    
    # 清洗所有 md 文件
    total_kept = 0
    total_removed = 0
    
    for fname in os.listdir(REFS_DIR):
        if not fname.endswith('.md'):
            continue
        fpath = os.path.join(REFS_DIR, fname)
        kept, removed = clean_file(fpath)
        total_kept += kept
        total_removed += removed
    
    print(f"\n=== 清洗完成 ===")
    print(f"  保留文章: {total_kept}")
    print(f"  删除无关: {total_removed}")
    
    # 处理 misc 文件 — 新春寄语等无关内容
    misc_files = [f for f in os.listdir(REFS_DIR) if f.startswith('misc-') and f.endswith('.md')]
    for mf in misc_files:
        fpath = os.path.join(REFS_DIR, mf)
        print(f"\n检查杂项文件: {mf}")
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        if is_irrelevant_content(content):
            print(f"  ❌ 内容无关，建议删除: {mf}")
        else:
            print(f"  ✅ 内容有用，保留")
    
    print("\n=== 完成 ===")

if __name__ == '__main__':
    main()
