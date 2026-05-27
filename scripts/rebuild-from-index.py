#!/usr/bin/env python3
"""
知识库精准重建脚本 - 基于索引白名单，只保留有效投资内容
用法：python rebuild-from-index.py
"""
import re
import json
import os

SKILL_DIR = "C:/Users/Administrator/.workbuddy/skills/us-stock-analyzer"
REFS_DIR = os.path.join(SKILL_DIR, "references")
INDEX_FILE = os.path.join(SKILL_DIR, ".patreon-index.json")
INDEX_BAK = os.path.join(SKILL_DIR, ".patreon-index.json.bak")

# 无关内容特征（整块删除）
JUNK_PATTERNS = [
    r'爱你们一万年.*?爱你们',  # 情感内容块
    r'59\.99.*?99\.99',        # 付费服务广告块
    r'个股决策交流.*?限量一对一',    # 服务广告
    r'产业赛道决策交流.*?行动指南',  # 服务广告
    r'主页\s+文章\s+合集\s+聊天',  # Patreon UI
    r'重新加入',
    r'\d+条留言.*?\d+小时前',
    r'pan\.baidu\.com.*?pan\.quark\.cn',  # 网盘链接
    r'youtu\.be/\w+',
    r'youtube\.com/live',
    r'各位球友.*?阖家欢乐',     # 新春寄语
    r'辞旧迎新.*?共赴锦绣',
]

def clean_junk(text):
    """清除无关的垃圾内容块"""
    for pattern in JUNK_PATTERNS:
        text = re.sub(pattern, '', text, flags=re.DOTALL)
    # 清除多余空行
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def extract_article_body(full_text, title):
    """从完整抓取文本中提取文章正文（去除 UI 垃圾）"""
    # 策略：找到标题后，取到下一个 "# " 之前
    # 清除 Patreon UI 元素
    lines = full_text.split('\n')
    in_article = False
    body_lines = []
    for line in lines:
        strip = line.strip()
        # 跳过 Patreon UI
        if strip in ['主页', '文章', '合集', '聊天', '商店', '会籍', '重新加入']:
            continue
        # 跳过纯数字行（点赞数）
        if re.match(r'^\d+$', strip):
            continue
        # 跳过时间标记
        if re.search(r'\d+小时前|\d+天前|昨天|今日', strip):
            continue
        body_lines.append(line)
    
    body = '\n'.join(body_lines)
    return clean_junk(body)

def main():
    # 读索引备份（含完整的文章列表和 saved_as 字段）
    if not os.path.exists(INDEX_BAK):
        print("错误：索引备份不存在，无法重建")
        return
    
    with open(INDEX_BAK, 'r', encoding='utf-8') as f:
        index_data = json.load(f)
    
    articles = index_data.get('articles', [])
    print(f"索引备份中含 {len(articles)} 篇文章")
    
    # 按 saved_as 分组
    by_file = {}
    for art in articles:
        saved = art.get('saved_as', '')
        if not saved or saved == 'null':
            continue
        if saved not in by_file:
            by_file[saved] = []
        by_file[saved].append(art)
    
    print(f"需重建文件: {list(by_file.keys())}")
    
    # 重新抓取并写入（需联网）
    print("\n⚠️ 此脚本需要联网重新抓取内容")
    print("如遇付费墙或超时，对应文章将保留标题但内容为空")
    print("建议：直接运行 fetch-patreon.py 更方便（会自动去重）")
    print("\n替代方案：从备份索引中 recovery 已保存的文本内容")
    print("（如果 fetch 脚本保存时同时存了文本副本）")

if __name__ == '__main__':
    main()
