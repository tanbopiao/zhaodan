"""照胆 —— 视觉质检算子 v1

道统出处：《西京杂记》载秦咸阳宫有照胆镜，人照之，
心胆皆见，奸媸毕现。

工程映射：体系视觉质检层。画面以亮度网格签名（纯标准库，
不依赖成像库）、基准帧管理、帧差评分、越阈判异。

铭文：照胆之镜，奸媸毕现。
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

Grid = List[List[float]]
"""亮度网格：0–255 的二维数值阵。"""


class ZhaodanError(Exception):
    """照胆算子业务异常。"""


class ZhaodanMirror:
    """照胆镜：帧签名与帧差。

    - signature：把亮度网格缩为 n×n 特征签名（均值池化）。
    - set_baseline：定基准帧签名。
    - compare：现帧对基准帧差分，得分 0（全同）–100（全异），
      越阈判异。
    """

    def __init__(self, grid_size: int = 8) -> None:
        if grid_size <= 0:
            raise ZhaodanError("网格须为正")
        self.grid_size = grid_size
        self.baseline: Optional[Grid] = None
        self.events: List[Dict[str, Any]] = []

    def _log(self, kind: str, detail: Dict[str, Any]) -> None:
        self.events.append({"kind": kind, "detail": detail})

    def signature(self, frame: Grid) -> Grid:
        """亮度网格 → n×n 均值池化签名。"""
        if not frame or not all(frame) or any(not row for row in frame):
            raise ZhaodanError("空帧不可照")
        height, width = len(frame), len(frame[0])
        if any(len(row) != width for row in frame):
            raise ZhaodanError("帧行不齐，不可照")
        rows, cols = self.grid_size, self.grid_size
        sig = [[0.0] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                r0, r1 = r * height // rows, (r + 1) * height // rows
                c0, c1 = c * width // cols, (c + 1) * width // cols
                block = [frame[i][c0:c1] for i in range(r0, max(r1, r0 + 1))]
                sig[r][c] = sum(sum(b) for b in block) / max(
                    1, sum(len(b) for b in block))
        return sig

    def set_baseline(self, frame: Grid) -> Grid:
        """定基准帧。"""
        self.baseline = self.signature(frame)
        self._log("baseline_set", {})
        return copy.deepcopy(self.baseline)

    def compare(self, frame: Grid, threshold: float = 10.0) -> Dict[str, Any]:
        """现帧对基准帧差分。未定基准即拒。"""
        if self.baseline is None:
            raise ZhaodanError("未定基准帧，无从比对")
        sig = self.signature(frame)
        n = self.grid_size
        mean_diff = sum(abs(sig[r][c] - self.baseline[r][c])
                        for r in range(n) for c in range(n)) / (n * n)
        changed = sum(1 for r in range(n) for c in range(n)
                      if abs(sig[r][c] - self.baseline[r][c]) > 1e-9)
        score = changed / (n * n) * 100.0
        result = {"score": round(score, 2), "anomalous": score > threshold,
                  "threshold": threshold, "mean_diff": round(mean_diff, 4)}
        self._log("compared", {"score": result["score"]})
        return result

    def ledger(self) -> List[Dict[str, Any]]:
        """导出事件留痕（只读深拷贝）。"""
        return copy.deepcopy(self.events)
