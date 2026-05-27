# US Stock Analyzer - WorkBuddy Skill

基于120日均线（生命线）、量价行为、筹码结构、机构成本等技术分析框架的美股/A股/港股量化诊断工具。

## 目录结构

```
us-stock-analyzer/
├── SKILL.md                # Skill 定义（九步诊断法、触发规则）
├── build-portable.sh       # 便携知识包生成脚本
├── references/             # 核心知识库（19个文件）
│   ├── volume-price-behavior.md    # 量价行为五维度框架
│   ├── ma120-lifeline.md           # 120日均线完整理论
│   ├── position-management.md      # 仓位管理（35710/3221法则）
│   ├── institutional-behavior.md   # 机构行为与资金分析
│   ├── nine-dimension-market-model.md # 九维市场模型
│   ├── technical-indicators-deep-dive.md # 技术指标深度库
│   └── ...                         # 更多专题文件
├── scripts/                # 采集脚本
├── assets/                 # 参考图片
└── us-stock-knowledge-portable.md  # 便携知识包（生成物）
```

## 安装到 WorkBuddy

```bash
# 1. 克隆到 WorkBuddy skills 目录
git clone git@github.com:solanax7/us-stock-analyzer-skill.git ~/.workbuddy/skills/us-stock-analyzer

# 2. 重启 WorkBuddy

# 3. 在对话中调用
# @skill:us-stock-analyzer 分析 NVDA 当前走势
```

## 脱离 WorkBuddy 使用

生成便携知识包后，上传到任何 AI 工具：

```bash
bash build-portable.sh
# 生成 us-stock-knowledge-portable.md
# 上传到 Claude/ChatGPT/Kimi/DeepSeek 作为知识附件
```

## 更新同步

```bash
cd ~/.workbuddy/skills/us-stock-analyzer
git pull
# 如果知识库有更新，重新生成便携包
bash build-portable.sh
```

## 核心框架

| 框架 | 说明 |
|------|------|
| **九步诊断法** | 系统化个股分析流程 |
| **120日生命线** | 趋势定性核心（线上多头/线下空头） |
| **量价五维度** | 底部放量=建仓 vs 顶部放量=出货 |
| **35710 建仓** | 35%底仓 → 7x%确认 → 10%进攻 |
| **3221 减仓** | 30% → 20% → 20% → 全清 |

---

*当前版本: v2026-05-27 | 知识库: 41,295行 | 19个专题文件*
