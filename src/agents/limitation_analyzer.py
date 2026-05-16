from __future__ import annotations

from ..models import ParsedPaper


class LimitationAnalyzer:
    def analyze(self, paper: ParsedPaper) -> list[str]:
        source = " ".join((paper.limitations or paper.conclusion or paper.abstract).split())
        items = []
        if "cost" in source.lower() or "efficient" in source.lower():
            items.append("需要关注训练或推理成本是否会影响实际落地。")
        if "dataset" in source.lower() or "benchmark" in source.lower():
            items.append("需要确认评测数据是否覆盖真实业务场景。")
        if "future" in source.lower() or "limitation" in source.lower():
            items.append("论文自身提示仍存在后续改进空间。")
        if not items:
            items = [
                "方法收益可能依赖特定数据、任务或实现细节。",
                "实验指标不能直接等同于线上效果，需要额外做业务场景验证。",
                "若缺少消融实验，核心模块的真实贡献仍需谨慎判断。",
            ]
        return items
