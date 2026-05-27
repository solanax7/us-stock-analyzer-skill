#!/bin/bash
# 生成便携知识包 us-stock-knowledge-portable.md
# 用法: bash build-portable.sh

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
OUTPUT="$SKILL_DIR/us-stock-knowledge-portable.md"
REF_DIR="$SKILL_DIR/references"

cat > "$OUTPUT" << 'HEADER'
# US Stock Analyzer - 便携知识框架 v2026-05-27

> 本文件是 us-stock-analyzer 技能的完整知识提取，合并自 19 个核心知识文件。
> 可在任何 AI 工具（Claude/ChatGPT/Kimi/DeepSeek/Gemini）中作为知识附件使用。

---

## 使用指南

### 在你的 AI 工具中使用本知识包

1. **直接上传**：将本文件上传为对话附件
2. **作为系统提示词**：在支持自定义 system prompt 的工具中粘贴核心章节
3. **分章节加载**：按需粘贴特定章节（如只看"九步诊断法"）

### 核心分析流程

触发语句示例：
- "基于知识包的九步诊断法，分析 [股票代码] 当前走势"
- "用 120 日均线生命线理论判断 [股票代码] 趋势"
- "根据量价行为框架，解读以下成交量数据：..."

### 核心规则速查

| 规则 | 定义 | 来源 |
|------|------|------|
| 35710 建仓法则 | 35%底仓 → 7x%确认 → 10%进攻 | position-management |
| 3221 减仓法则 | 30% → 20% → 20% → 全清 | position-management |
| 55% 量能阈值 | V₁/V₀ ≥ 55% 为加仓前提 | volume-price-behavior |
| 17.5% 止损线 | 回调不得超过前低 17.5% | position-management |
| 120 日生命线 | 趋势定性核心，线上多头/线下空头 | ma120-lifeline |
| 九步诊断法 | 系统化个股分析流程 | SKILL.md |

### 章节导航

---
HEADER

# 遍历所有知识文件
order=1
for f in "$REF_DIR"/*.md; do
    [ ! -f "$f" ] && continue
    fname=$(basename "$f")
    
    # 跳过内部报告文件
    case "$fname" in
        _*|*report*|*cleanup*|*contradiction*) continue ;;
    esac
    
    title=$(head -5 "$f" | grep -m1 "^#" | sed 's/^#\+\s*//')
    [ -z "$title" ] && title="$fname"
    
    echo "## 第${order}章: $title" >> "$OUTPUT"
    echo "" >> "$OUTPUT"
    echo "<!-- 来源文件: $fname -->" >> "$OUTPUT"
    echo "" >> "$OUTPUT"
    
    # 跳过文件头部元数据
    awk 'BEGIN{started=0} 
         /^## /{if(NR>5 || !match($0, /^(## 文件信息|## 元数据|## 分类|## 标签/))) started=1}
         started{print}' "$f" >> "$OUTPUT"
    
    echo "" >> "$OUTPUT"
    echo "---" >> "$OUTPUT"
    echo "" >> "$OUTPUT"
    order=$((order + 1))
done

echo "✅ 便携知识包已生成: $OUTPUT"
wc -c "$OUTPUT" | awk '{printf "   大小: %.1f MB\n", $1/1048576}'
wc -l "$OUTPUT" | awk '{printf "   行数: %d 行\n", $1}'
