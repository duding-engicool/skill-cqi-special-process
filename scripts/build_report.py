#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
特殊过程 CQI 评估报告生成器（六步闭环）
读入结构化评估 JSON，生成 MD 文档 + 对齐文本版 TXT。

用法：
  python build_report.py --input eval.json --out-dir ./out
  python build_report.py --demo --out-dir ./out        # 用内置 CQI-9 小样本跑通

输入 JSON 结构（字段缺失以「待企业补充」占位）：
{
  "standard": "CQI-9",
  "org": "华东汽车零部件有限公司",
  "scope": "变速箱齿轮渗碳线",
  "product": "汽车变速箱齿轮（20CrMnTiH）",
  "date": "2024-03-15",
  "auditor": "质量部",
  "categories": [
    {"name":"设施与设备","weight":0.20,"score":62,
     "items":[
       {"item":"炉子标识","situation":"3台炉子有唯一编号","evidence":"照片01","score":85},
       {"item":"温度均匀性(TUS)","situation":"TUS 过期22个月","evidence":"TUS报告缺失","score":25}
     ]},
    ...
  ],
  "pfmea": [
    {"problem":"渗碳层深未监控","suggestion":"列为特殊特性 SC，S=9"},
    ...
  ],
  "reeval": [
    {"project":"初次跟踪","date":"2024-04-05","point":"验证 TUS 完成情况"}
  ]
}
"""

import argparse
import json
import os
import sys
from datetime import datetime

STANDARD_NAMES = {
    "CQI-9": "CQI-9 热处理",
    "CQI-11": "CQI-11 电镀",
    "CQI-12": "CQI-12 涂装",
    "CQI-15": "CQI-15 焊接",
}


def load_result(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fmt(v, placeholder="待企业补充"):
    if v is None:
        return placeholder
    if isinstance(v, str) and v.strip() == "":
        return placeholder
    return str(v)


def grade_of(score):
    s = float(score)
    if s >= 90:
        return "Gold (优秀)"
    if s >= 75:
        return "Silver (良好)"
    if s >= 60:
        return "Bronze (合格)"
    if s >= 40:
        return "Nonconforming (不足)"
    return "Critical (严重)"


def color_of(score):
    s = float(score)
    if s < 40:
        return "红"
    if s < 60:
        return "黄"
    return "绿"


COLOR_TAG = {"红": "🔴", "黄": "🟡", "绿": "🟢"}


def weighted_total(cats):
    total = 0.0
    for c in cats:
        try:
            w = float(c.get("weight", 0))
            sc = float(c.get("score", 0))
        except (TypeError, ValueError):
            continue
        total += w * sc
    return round(total, 1)


def gap_table_row(seq, g):
    return [
        str(seq),
        fmt(g.get("item")),
        fmt(g.get("situation")),
        fmt(g.get("evidence")),
        fmt(g.get("score")),
        COLOR_TAG[color_of(g.get("score", 0))],
    ]


def build_md(r):
    std = fmt(r.get("standard"))
    std_name = STANDARD_NAMES.get(std, std)
    cats = r.get("categories") or []
    overall = weighted_total(cats)

    # 收集差距项
    reds, yellows, greens = [], [], []
    seq = 0
    for c in cats:
        for it in c.get("items", []):
            seq += 1
            col = color_of(it.get("score", 0))
            rec = dict(it)
            rec["_color"] = col
            (reds if col == "红" else yellows if col == "黄" else greens).append(rec)

    L = []
    L.append(f"# 特殊过程 CQI 评估报告（{std_name}）\n")
    L.append(f"> 被评估组织：**{fmt(r.get('org'))}** ｜ 评估范围：{fmt(r.get('scope'))} ｜ 评估日期：{fmt(r.get('date'))} ｜ 评估员：{fmt(r.get('auditor'))} ｜ 生成：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # 一、评估概述
    L.append("## 一、评估概述\n")
    L.append(f"- **评估标准**：{std_name}（符合 IATF16949 8.5.1.2 特殊过程确认）")
    L.append(f"- **被评估组织**：{fmt(r.get('org'))}")
    L.append(f"- **评估范围**：{fmt(r.get('scope'))}")
    L.append(f"- **产品类别**：{fmt(r.get('product'))}")
    L.append(f"- **评估员**：{fmt(r.get('auditor'))} ｜ **评估日期**：{fmt(r.get('date'))}")
    L.append("")

    # 二、评估结果汇总
    L.append("## 二、评估结果汇总\n")
    L.append("| 评估大类 | 权重 | 得分 | 评级 |")
    L.append("|----------|------|------|------|")
    for c in cats:
        w = fmt(c.get("weight"))
        sc = fmt(c.get("score"))
        L.append(f"| {fmt(c.get('name'))} | {w} | {sc} | {COLOR_TAG[color_of(sc)]} |")
    L.append(f"| **综合** | **100%** | **{overall}** | **{grade_of(overall)}** |")
    L.append("")
    L.append(f"**综合评分**：{overall} 分（{grade_of(overall)}）\n")
    L.append("**差距分布**：")
    L.append(f"- 🔴 红色差距：{len(reds)} 项")
    L.append(f"- 🟡 黄色差距：{len(yellows)} 项")
    L.append(f"- 🟢 绿色达标：{len(greens)} 项")
    L.append("")

    # 三、详细评估
    L.append("## 三、详细评估结果\n")
    s = 0
    for c in cats:
        s += 1
        L.append(f"### 3.{s} {fmt(c.get('name'))}（得分 {fmt(c.get('score'))}）\n")
        L.append("| 检查项目 | 检查情况 | 证据 | 评分 |")
        L.append("|----------|----------|------|------|")
        for it in c.get("items", []):
            L.append(f"| {fmt(it.get('item'))} | {fmt(it.get('situation'))} | {fmt(it.get('evidence'))} | {fmt(it.get('score'))} {COLOR_TAG[color_of(it.get('score',0))]} |")
        L.append("")

    # 四、差距分析
    L.append("## 四、差距分析报告\n")
    L.append(f"### 4.1 🔴 红色差距清单（{len(reds)} 项）\n")
    L.append("| 序号 | 差距描述 | 检查情况 | 证据 | 风险等级 |")
    L.append("|------|----------|----------|------|----------|")
    for i, g in enumerate(reds, 1):
        L.append(f"| {i} | {fmt(g.get('item'))} | {fmt(g.get('situation'))} | {fmt(g.get('evidence'))} | 🔴 严重 |")
    L.append("")
    L.append(f"### 4.2 🟡 黄色差距清单（{len(yellows)} 项）\n")
    L.append("| 序号 | 差距描述 | 检查情况 | 证据 | 风险等级 |")
    L.append("|------|----------|----------|------|----------|")
    for i, g in enumerate(yellows, 1):
        L.append(f"| {i} | {fmt(g.get('item'))} | {fmt(g.get('situation'))} | {fmt(g.get('evidence'))} | 🟡 中 |")
    L.append("")
    L.append(f"### 4.3 🟢 绿色亮点（{len(greens)} 项）\n")
    for g in greens:
        L.append(f"- {fmt(g.get('item'))}：{fmt(g.get('situation'))}")
    L.append("")

    # 五、整改计划
    L.append("## 五、整改计划\n")
    L.append("### 5.1 紧急整改项（🔴 红色差距）\n")
    L.append("| 序号 | 差距描述 | 根本原因 | 整改措施 | 责任人 | 完成日期 | 验证方法 | 验证日期 | 状态 |")
    L.append("|------|----------|----------|----------|--------|----------|----------|----------|------|")
    for i, g in enumerate(reds, 1):
        L.append(f"| {i} | {fmt(g.get('item'))} | 待企业补充 | 待企业补充 | 待企业补充 | 待企业补充 | 待企业补充 | 待企业补充 | 🔴 |")
    L.append("")
    L.append("### 5.2 中期整改项（🟡 黄色差距）\n")
    L.append("| 序号 | 差距描述 | 整改措施 | 责任人 | 完成日期 | 状态 |")
    L.append("|------|----------|----------|--------|----------|------|")
    for i, g in enumerate(yellows, 1):
        L.append(f"| {i} | {fmt(g.get('item'))} | 待企业补充 | 待企业补充 | 待企业补充 | 🟡 |")
    L.append("")
    L.append("> 整改措施编写规范：必须包含 Who（谁）/ What（做什么）/ When（何时）/ How（怎么做）/ How to verify（怎么验证），禁止出现\"加强培训\"等不可验证表述。")
    L.append("")

    # 六、PFMEA 联动
    L.append("## 六、PFMEA 联动建议\n")
    pfmea = r.get("pfmea") or []
    if pfmea:
        L.append("| 当前问题 | 建议更新内容 |")
        L.append("|----------|--------------|")
        for p in pfmea:
            L.append(f"| {fmt(p.get('problem'))} | {fmt(p.get('suggestion'))} |")
    else:
        L.append("- 待企业补充（建议对照本标准框架文件末「典型不合格模式」更新 PFMEA 与控制计划）")
    L.append("")

    # 七、再评估计划
    L.append("## 七、再评估计划\n")
    reeval = r.get("reeval") or []
    if reeval:
        L.append("| 项目 | 日期 | 要点 |")
        L.append("|------|------|------|")
        for rr in reeval:
            L.append(f"| {fmt(rr.get('project'))} | {fmt(rr.get('date'))} | {fmt(rr.get('point'))} |")
    else:
        L.append(f"- 下次评估日期：{fmt(r.get('reeval_date'))}")
    L.append("")

    L.append("---")
    L.append("")
    L.append("**评估员签字**：________________  ／  **被评估方确认**：________________  ／  **日期**：________________")
    L.append("")
    L.append("> 本报告由特殊过程 CQI 评估辅助技能生成，具体评分与结论以企业实际评估记录与审核结论为准。每分评分须有对应证据支撑。")
    return "\n".join(L)


def build_txt(r):
    """对齐文本版，用等宽分隔线模拟表格，可直接打印。"""
    std = fmt(r.get("standard"))
    std_name = STANDARD_NAMES.get(std, std)
    cats = r.get("categories") or []
    overall = weighted_total(cats)

    reds, yellows, greens = [], [], []
    for c in cats:
        for it in c.get("items", []):
            col = color_of(it.get("score", 0))
            rec = dict(it)
            (reds if col == "红" else yellows if col == "黄" else greens).append(rec)

    sep = "=" * 64
    dash = "-" * 64
    L = []
    L.append(sep)
    L.append(f"  特殊过程 CQI 评估报告（{std_name}）")
    L.append(sep)
    L.append(f"  被评估组织：{fmt(r.get('org'))}")
    L.append(f"  评估范围  ：{fmt(r.get('scope'))}")
    L.append(f"  产品类别  ：{fmt(r.get('product'))}")
    L.append(f"  评估员    ：{fmt(r.get('auditor'))}    评估日期：{fmt(r.get('date'))}")
    L.append(f"  生成时间  ：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    L.append("")

    L.append("【一、评估概述】")
    L.append(f"  评估标准：{std_name}（符合 IATF16949 8.5.1.2 特殊过程确认）")
    L.append("")

    L.append("【二、评估结果汇总】")
    L.append(f"  {'大类':<14}{'权重':>8}{'得分':>8}  评级")
    L.append(f"  {'-'*14}{'-'*8}{'-'*8}  {'-'*6}")
    for c in cats:
        L.append(f"  {fmt(c.get('name')):<14}{fmt(c.get('weight')):>8}{fmt(c.get('score')):>8}  {COLOR_TAG[color_of(c.get('score',0))]}")
    L.append(f"  {'综合':<14}{'100%':>8}{overall:>8}  {grade_of(overall)}")
    L.append(f"  差距分布：🔴红色 {len(reds)} 项 ｜ 🟡黄色 {len(yellows)} 项 ｜ 🟢绿色 {len(greens)} 项")
    L.append("")

    L.append("【三、详细评估结果】")
    s = 0
    for c in cats:
        s += 1
        L.append(f"  3.{s} {fmt(c.get('name'))}（得分 {fmt(c.get('score'))}）")
        for it in c.get("items", []):
            L.append(f"    · {fmt(it.get('item'))}：{fmt(it.get('situation'))}")
            L.append(f"      证据：{fmt(it.get('evidence'))} ｜ 评分：{fmt(it.get('score'))} {COLOR_TAG[color_of(it.get('score',0))]}")
        L.append("")

    L.append("【四、差距分析报告】")
    L.append(f"  4.1 🔴 红色差距清单（{len(reds)} 项）")
    for i, g in enumerate(reds, 1):
        L.append(f"    {i}. {fmt(g.get('item'))} —— {fmt(g.get('situation'))}（证据：{fmt(g.get('evidence'))}）")
    L.append(f"  4.2 🟡 黄色差距清单（{len(yellows)} 项）")
    for i, g in enumerate(yellows, 1):
        L.append(f"    {i}. {fmt(g.get('item'))} —— {fmt(g.get('situation'))}")
    L.append(f"  4.3 🟢 绿色亮点（{len(greens)} 项）")
    for g in greens:
        L.append(f"    · {fmt(g.get('item'))}：{fmt(g.get('situation'))}")
    L.append("")

    L.append("【五、整改计划】")
    L.append(f"  5.1 紧急整改项（🔴 红色差距，共 {len(reds)} 项）")
    for i, g in enumerate(reds, 1):
        L.append(f"    {i}. {fmt(g.get('item'))}：根本原因/整改措施/责任人/完成日期/验证方法 均待企业补充")
    L.append(f"  5.2 中期整改项（🟡 黄色差距，共 {len(yellows)} 项）")
    for i, g in enumerate(yellows, 1):
        L.append(f"    {i}. {fmt(g.get('item'))}：整改措施/责任人/完成日期 待企业补充")
    L.append("  规范：整改措施须含 Who/What/When/How/How to verify，禁止\"加强培训\"等不可验证表述。")
    L.append("")

    L.append("【六、PFMEA 联动建议】")
    pfmea = r.get("pfmea") or []
    if pfmea:
        for p in pfmea:
            L.append(f"    · {fmt(p.get('problem'))} → {fmt(p.get('suggestion'))}")
    else:
        L.append("    待企业补充（建议对照本标准框架文件末「典型不合格模式」更新 PFMEA 与控制计划）")
    L.append("")

    L.append("【七、再评估计划】")
    reeval = r.get("reeval") or []
    if reeval:
        for rr in reeval:
            L.append(f"    · {fmt(rr.get('project'))}（{fmt(rr.get('date'))}）：{fmt(rr.get('point'))}")
    else:
        L.append(f"    下次评估日期：{fmt(r.get('reeval_date'))}")
    L.append("")
    L.append(dash)
    L.append("  评估员签字：__________    被评估方确认：__________    日期：__________")
    L.append(dash)
    L.append("  本报告由特殊过程 CQI 评估辅助技能生成，具体评分与结论以企业实际评估记录为准。")
    return "\n".join(L)


# ----------------------------- demo -----------------------------
def demo_result():
    return {
        "standard": "CQI-9",
        "org": "华东汽车零部件有限公司",
        "scope": "变速箱齿轮渗碳线",
        "product": "汽车变速箱齿轮（20CrMnTiH）",
        "date": "2024-03-15",
        "auditor": "质量部",
        "categories": [
            {"name": "设施与设备", "weight": 0.20, "score": 62, "items": [
                {"item": "炉子标识", "situation": "3 台炉子有唯一编号，台账完整", "evidence": "照片 01", "score": 85},
                {"item": "温度均匀性(TUS)", "situation": "TUS 过期 22 个月", "evidence": "TUS 报告缺失", "score": 25},
                {"item": "热电偶校验", "situation": "校验证书过期 6 个月", "evidence": "校验证书#2021-086", "score": 30},
                {"item": "炉温记录", "situation": "连续记录，有超温报警", "evidence": "温度曲线存档", "score": 80},
            ]},
            {"name": "过程控制", "weight": 0.25, "score": 66, "items": [
                {"item": "工艺参数明确", "situation": "温度/时间/碳势参数明确", "evidence": "工艺卡 HT-2024-01", "score": 85},
                {"item": "气氛监控", "situation": "碳势监测仅靠经验，无在线碳控仪", "evidence": "现场检查", "score": 20},
                {"item": "首件检验", "situation": "首检记录完整", "evidence": "首检记录 W11", "score": 80},
            ]},
            {"name": "材料管理", "weight": 0.15, "score": 62, "items": [
                {"item": "原材料标识", "situation": "批次/规格标识清晰", "evidence": "现场标识照片", "score": 85},
                {"item": "淬火介质管理", "situation": "淬火油温度监控记录缺失 3 周", "evidence": "记录缺失", "score": 35},
            ]},
            {"name": "检测与验证", "weight": 0.15, "score": 74, "items": [
                {"item": "硬度抽样计划", "situation": "按 GB/T 2828.1，AQL=1.0", "evidence": "抽样方案", "score": 85},
                {"item": "金相组织", "situation": "近期 2 批次金相组织不均匀", "evidence": "金相照片存档", "score": 45},
            ]},
            {"name": "人员能力", "weight": 0.10, "score": 71, "items": [
                {"item": "热处理培训", "situation": "全员培训记录", "evidence": "培训档案", "score": 80},
                {"item": "特种作业证", "situation": "8 人有证，2 人即将到期", "evidence": "证书清单", "score": 70},
            ]},
            {"name": "文件与记录", "weight": 0.10, "score": 69, "items": [
                {"item": "记录完整性", "situation": "温度曲线记录缺 2024-02-12~15", "evidence": "记录缺失", "score": 50},
                {"item": "记录保存", "situation": "保存≥3 年", "evidence": "档案室检查", "score": 75},
            ]},
            {"name": "持续改进", "weight": 0.05, "score": 56, "items": [
                {"item": "效果验证", "situation": "未进行有效性验证", "evidence": "验证记录缺失", "score": 40},
            ]},
        ],
        "pfmea": [
            {"problem": "渗碳层深未作为特殊特性监控", "suggestion": "建议将\"渗碳层深度\"列为特殊特性(SC)，增加 S=9"},
            {"problem": "碳势控制仅为一般控制", "suggestion": "建议升级为关键过程参数，增加监控频次"},
        ],
        "reeval": [
            {"project": "初次跟踪", "date": "2024-04-05", "point": "验证 TUS 测试完成情况、碳势监控措施"},
            {"project": "正式再评估", "date": "2024-09-15", "point": "全面评估，目标综合评分≥75 分"},
        ],
    }


def main():
    ap = argparse.ArgumentParser(description="特殊过程 CQI 评估报告生成器")
    ap.add_argument("--input", help="结构化评估 JSON 路径")
    ap.add_argument("--out-dir", help="输出目录（默认当前目录）", default=os.getcwd())
    ap.add_argument("--demo", action="store_true", help="用内置 CQI-9 小样本生成（便于跑通校验）")
    args = ap.parse_args()

    if args.demo:
        r = demo_result()
    elif args.input:
        try:
            r = load_result(args.input)
        except Exception as e:
            sys.stderr.write(f"读取输入失败：{e}\n")
            sys.exit(1)
    else:
        sys.stderr.write("请提供 --input 或 --demo。\n")
        sys.exit(1)

    os.makedirs(args.out_dir, exist_ok=True)
    std = fmt(r.get("standard"))
    std_tag = std.replace("-", "")
    date_tag = datetime.now().strftime("%Y%m%d")
    base = f"特殊过程CQI评估报告_{std_tag}_{date_tag}"

    md_path = os.path.join(args.out_dir, base + ".md")
    txt_path = os.path.join(args.out_dir, base + ".txt")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(build_md(r))
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(build_txt(r))
    sys.stderr.write(f"MD 已生成：{md_path}\n")
    sys.stderr.write(f"TXT 已生成：{txt_path}\n")


if __name__ == "__main__":
    main()
