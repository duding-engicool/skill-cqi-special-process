# 特殊过程 CQI 评估辅助（cqi-special-process）

> 按 AIAG CQI 系列标准（CQI-9 热处理 / CQI-11 电镀 / CQI-12 涂装 / CQI-15 焊接），引导用户逐项提供真实过程信息，生成评估闭环文档。符合 IATF16949 8.5.1.2 特殊过程确认要求。

## 定位澄清

CQI 在质量领域特指 AIAG 的**特殊过程评估标准**（CQI-9/11/12/15），不是"持续质量改进（Continuous Quality Improvement）"。本技能即特殊工艺辅助，与通用 PDCA 持续改进类工具有本质区别。

## 核心能力

- **标准覆盖**：CQI-9 热处理 / CQI-11 电镀 / CQI-12 涂装 / CQI-15 焊接
- **六步闭环**：确认标准 → 采集信息 → 评估评分 → 差距分析 → 整改计划 → 再评估
- **评分体系**：0–100 分，对应 Gold / Silver / Bronze / Nonconforming / Critical
- **三色差距**：🔴红（<40）/ 🟡黄（40–59）/ 🟢绿（≥60），风险分级清晰
- **整改追踪**：责任到人 + 期限 + 验证方法，闭环可追溯
- **PFMEA 联动**：评估后建议同步更新 PFMEA 与控制计划

## 交互方式

- 强制交互锁：先确认评估标准，再按标准必填项逐项采集真实信息，最后才生成报告；不代判评分结论。
- 每个评分须有证据（检查记录 / 测试数据 / 现场照片）支撑。

## 输出形态

生成 **txt + md 双件**（内部 / 审核文档，可直接打印），**不生成网页**：

```
特殊过程CQI评估报告_CQI9_YYYYMMDD.{md,txt}
```

## 用法

```bash
# 用内置 CQI-9 案例跑通校验
python scripts/build_report.py --demo --out-dir <用户目录>

# 用真实评估 JSON 生成
python scripts/build_report.py --input eval.json --out-dir <用户目录>
```

## 内置知识

- `references/cqi9_framework.md`：CQI-9 热处理（7 大类 34 子项）
- `references/cqi11_framework.md`：CQI-11 电镀（6 大类 32 子项）
- `references/cqi12_framework.md`：CQI-12 涂装（8 大类 38 子项）
- `references/cqi15_framework.md`：CQI-15 焊接（7 大类 36 子项）

## 联动

横向协同：`8d-report-assistant`（红色差距整改转 8D）、`5why-analysis` / `fishbone-5m1e`（根因分析）、`capa-management`（纠正措施）、`fmea-analysis`（PFMEA 联动）、`control-plan`（控制计划更新）。

## 反馈

使用反馈 / 问题咨询：engicool@agent.qq.com
