"""由实测 Trial 生成 F 的图表、原始记录与可复核的计划。"""

import csv
import json
import os
import platform
from pathlib import Path
from statistics import median

import pymupdf

from contracts import Trial


def _plot(path: Path, times: list[list[float]], count: int, rows: int) -> None:
    """线性同尺度柱长表示中位数，圆点表示单次测量。"""
    ink, muted = (0.08, 0.15, 0.25), (0.29, 0.37, 0.46)
    colors = [(0.30, 0.40, 0.54), (0.02, 0.49, 0.45)]
    scale = 396 / (max(max(group) for group in times) or 1)
    with pymupdf.open() as doc:
        page = doc.new_page(width=660, height=306)
        page.insert_text((28, 39), "分类索引对查询耗时的影响", fontname="china-s",
                         fontsize=21, color=ink)
        page.insert_text((537, 39), "PostgreSQL", fontname="hebo", fontsize=14, color=muted)
        page.insert_text((28, 65), f"共 {count:,} 篇文档，命中 {rows:,} 篇，"
                         f"选择率 {rows / count:.2%}，每组测量 {len(times[0])} 次",
                         fontname="china-s", fontsize=11, color=muted)
        for i, group in enumerate(times):
            y = 100 + 84 * i
            mid, color = median(group), colors[i]
            label = "仅有主键索引" if not i else "增加分类索引"
            page.insert_text((28, y + 19), label, fontname="china-s", fontsize=14, color=ink)
            page.draw_rect((143, y, 539, y + 28), color=None, fill=(0.93, 0.95, 0.97))
            if mid:
                page.draw_rect((143, y, 143 + mid * scale, y + 28), color=None, fill=color)
            page.insert_text((554, y + 19), f"{mid:.3f} ms", fontname="hebo",
                             fontsize=12, color=ink)
            for ms in group:
                page.draw_circle((143 + ms * scale, y + 40), 3, color=None, fill=color)
        page.insert_text((28, 265), "横条表示执行时间中位数，圆点表示各轮耗时。两组使用相同刻度，从零开始。",
                         fontname="china-s", fontsize=12, color=muted)
        page.insert_text((28, 286), "单位为毫秒。每组预热一次，计时不含预热、建索引、规划和网络传输。",
                         fontname="china-s", fontsize=11, color=muted)
        page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(str(path))


def export_results(directory: Path, trials: list[Trial], count: int, seed: int,
                   category_id: int, pg_version: str, sql: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    rows = trials[0].rows
    times = [[t.execution_ms for t in trials if t.indexed == flag] for flag in (False, True)]
    baseline, indexed = map(median, times)
    plans = ["# 每轮 PostgreSQL 执行计划", "", f"```sql\n{sql}\n```", f"绑定值为 {category_id}。"]
    summary = [
        "# 分类查询的 B-tree 对照实验", "",
        f"共 {count:,} 篇文档，种子为 {seed}。选择文档数最少的非空分类（并列取最小 ID）。"
        f"本次 category_id = {category_id}，两组每轮均命中 {rows:,} 行，选择率为 {rows/count:.3%}。",
        "",
        f"数据库为 PostgreSQL {pg_version}。客户端为 {platform.system()} {platform.machine()}，"
        f"逻辑处理器数 {os.cpu_count()}，Python {platform.python_version()}。",
        "",
        "临时表仅复制 id、title、category_id，按 id 排列并建立主键。"
        "先测仅有主键的组，再为 category_id 建立 B-tree。每组均更新统计信息并预热 1 次，"
        "允许优化器自主选择扫描方式。时间取 Execution Time，不含建索引、规划及网络传输。",
        "", f"```sql\n{sql}\n```", "",
        "| 分类索引 | 轮次 | 实际根节点 | 估计行数 | 实际行数 | 本地块命中 | 本地块读取 | 执行时间 ms |",
        "|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    rounds = {False: 0, True: 0}
    with (directory / "原始数据.csv").open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["documents", "seed", "category_id", "indexed", "run", "node",
                         "estimated_rows", "actual_rows", "local_hits", "local_reads",
                         "execution_ms", "plan_json"])
        for trial in trials:
            rounds[trial.indexed] += 1
            label = "有" if trial.indexed else "无"
            plan = json.loads(trial.plan)[0]["Plan"]
            fields = [rounds[trial.indexed], plan["Node Type"], plan["Plan Rows"], trial.rows,
                      plan["Local Hit Blocks"], plan["Local Read Blocks"], trial.execution_ms]
            writer.writerow([count, seed, category_id, trial.indexed, *fields, trial.plan])
            summary.append("| " + " | ".join(map(str, [label, *fields])) + " |")
            plans.extend(["", f"## {label}分类索引 第 {fields[0]} 轮", "",
                          f"```json\n{trial.plan}\n```"])

    summary.extend([
        "", f"两组执行时间中位数分别为 {baseline:.3f} ms（无分类索引）和 "
        f"{indexed:.3f} ms（有分类索引）。无索引减有索引的差值为 {baseline-indexed:+.3f} ms。",
        "",
        "临时表主要使用本地缓冲区，因此表中列出 Local Hit Blocks 和 Local Read Blocks。"
        "缓存命中可减少读取开销，读取计数也可能包含操作系统缓存服务的请求。"
        "顺序扫描遍历全表，分类命中率低时索引可缩小访问范围。小表或高命中率条件下，"
        "优化器仍可能选择顺序扫描。结果限于本机、当前规模及预热后的这条查询。",
        "",
        f"复现命令为 `python -m module_F.benchmark --count {count} --seed {seed}`。"
        "使用独立空库 docsearch_perf_test，先设置 DOCSEARCH_TEST=1 和 TEST_DB_NAME。"
        "完整原文见《执行计划.md》或 CSV 的 plan_json 列。",
    ])
    (directory / "执行计划.md").write_text("\n".join(plans) + "\n", encoding="utf-8")
    (directory / "分析.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    _plot(directory / "性能.png", times, count, rows)
