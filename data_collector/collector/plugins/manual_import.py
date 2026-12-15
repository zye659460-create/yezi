"""手动导入插件：读取你合法导出的 CSV / JSON / HTML 文件。

用法：把文件放进 inbox 文件夹（默认 inbox/<来源名>/），运行这个来源即可。
- 成功入库的文件移到 inbox/<来源名>/processed/
- 格式不对或被判断器拒收的文件移到 inbox/<来源名>/rejected/，旁边写一个 .reason.txt 说明原因

CSV / JSON 必须有这三列（列名可在配置里改）：
    item_key      商品 ID / 关键词
    value         数值（热度、销量……）
    observed_at   这个数值对应的时间（例如 2026-12-14 10:00）
缺 observed_at 的文件会被拒收，因为我们不替你猜时间。

HTML：用 html 配置里的选择器解析；观测时间取文件的修改时间（raw 里会注明）。
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from collector.errors import CollectorError
from collector.models import FetchResult, Record, Window
from collector.parsing import parse_datetime, parse_number
from collector.plugins.base import SourcePlugin, register
from collector.plugins.html_page import parse_html_items

SUPPORTED = {".csv", ".json", ".html", ".htm"}


class FileFormatError(ValueError):
    pass


@register("manual_import")
class ManualImportPlugin(SourcePlugin):
    needs_network = False

    def validate_options(self) -> None:
        self.options.setdefault("inbox", f"inbox/{self.ctx.source}")

    @property
    def inbox(self) -> Path:
        return Path(self.options["inbox"])

    def _cols(self) -> dict[str, str]:
        return {
            "item_key": self.options.get("item_key_column", "item_key"),
            "value": self.options.get("value_column", "value"),
            "observed_at": self.options.get("observed_at_column", "observed_at"),
            "metric": self.options.get("metric_column", "metric"),
        }

    def _rows_to_records(self, rows: list[dict[str, Any]], file: Path, digest: str) -> list[Record]:
        cols = self._cols()
        if not rows:
            raise FileFormatError("文件里没有数据行")
        missing = [c for c in (cols["item_key"], cols["value"], cols["observed_at"]) if c not in rows[0]]
        if missing:
            raise FileFormatError(f"缺少列：{missing}（需要 item_key / value / observed_at，不替你猜时间）")
        tz = self.options.get("timezone", "UTC")
        default_metric = self.options.get("metric", "value")
        used = set(cols.values())
        records = []
        for i, row in enumerate(rows, start=1):
            extras = {k: v for k, v in row.items() if k is not None and k not in used}  # 其他列（如商品名）原样保存
            observed_at = parse_datetime(row.get(cols["observed_at"]), tz)
            if observed_at is None:
                raise FileFormatError(f"第{i}行的时间 {row.get(cols['observed_at'])!r} 无法解析")
            key = row.get(cols["item_key"])
            records.append(Record(
                item_key=str(key).strip() if key not in (None, "") else None,
                metric=str(row.get(cols["metric"]) or default_metric),
                value=parse_number(row.get(cols["value"])),
                observed_at=observed_at,
                raw={**extras, "value_text": row.get(cols["value"]), "file": file.name, "sha256": digest, "row": i},
            ))
        return records

    def _decode(self, data: bytes) -> tuple[str, str]:
        """CSV 编码：默认先按 UTF-8；不是 UTF-8 时按中文 Excel 常见的 GBK/GB18030。
        日文系统导出的 Shift_JIS 文件请在配置里写 encoding: cp932。"""
        configured = self.options.get("encoding", "auto")
        if configured != "auto":
            try:
                return data.decode(configured), configured
            except UnicodeDecodeError as exc:
                raise FileFormatError(f"文件不是配置里写的 {configured} 编码：{exc}") from exc
        for enc in ("utf-8-sig", "gb18030"):
            try:
                return data.decode(enc), enc
            except UnicodeDecodeError:
                continue
        raise FileFormatError("文件编码无法识别。请在 Excel 里“另存为 → CSV UTF-8（逗号分隔）”后再放进来")

    def _parse_file(self, file: Path) -> list[Record]:
        data = file.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        suffix = file.suffix.lower()
        if suffix == ".csv":
            text, encoding = self._decode(data)
            rows = list(csv.DictReader(text.splitlines()))
            records = self._rows_to_records(rows, file, digest)
            for r in records:
                r.raw["encoding"] = encoding
            return records
        if suffix == ".json":
            obj = json.loads(data.decode("utf-8-sig"))
            rows = obj.get("records") if isinstance(obj, dict) else obj
            if not isinstance(rows, list):
                raise FileFormatError("JSON 需要是对象列表，或 {\"records\": [...]}")
            return self._rows_to_records(rows, file, digest)
        # HTML
        html_opts = self.options.get("html")
        if not html_opts:
            raise FileFormatError("收到 HTML 文件，但配置里没有 html 解析规则（item_selector / fields）")
        mtime = datetime.fromtimestamp(file.stat().st_mtime, tz=timezone.utc)
        result = parse_html_items(
            data.decode("utf-8", errors="replace"), html_opts,
            observed_at=mtime, markers=self.ctx.markers,
            raw_extra={"file": file.name, "sha256": digest, "observed_at_source": "file_mtime"},
        )
        return result.records

    def fetch(self, window: Window) -> FetchResult:
        self.inbox.mkdir(parents=True, exist_ok=True)
        files = sorted(p for p in self.inbox.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED)
        if not files:
            return FetchResult(records=[], nothing_new=True,
                               notes=[f"{self.inbox.resolve()} 里没有新文件（支持 .csv .json .html）"])
        records: list[Record] = []
        accepted_files: list[str] = []
        notes: list[str] = []
        for file in files:
            try:
                file_records = self._parse_file(file)
            except (FileFormatError, CollectorError, ValueError, UnicodeDecodeError) as exc:
                reason = getattr(exc, "message", None) or str(exc)
                self._move(file, "rejected", reason)
                notes.append(f"{file.name} 被拒收：{reason}")
                continue
            records.extend(file_records)
            accepted_files.append(str(file))
        if not accepted_files:
            return FetchResult(records=[], nothing_new=True, notes=notes)
        return FetchResult(
            records=records,
            sample=json.dumps([r.to_json() for r in records[:50]], ensure_ascii=False),
            notes=notes,
            context={"files": accepted_files},
        )

    def _move(self, file: Path, folder: str, reason: str | None = None) -> None:
        target_dir = self.inbox / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        target = target_dir / f"{stamp}_{file.name}"
        shutil.move(str(file), str(target))
        if reason:
            target.with_name(target.name + ".reason.txt").write_text(reason, encoding="utf-8")

    def on_committed(self, result: FetchResult) -> None:
        for f in result.context.get("files", []):
            if Path(f).exists():
                self._move(Path(f), "processed")

    def on_rejected(self, result: FetchResult, reason: str) -> None:
        for f in result.context.get("files", []):
            if Path(f).exists():
                self._move(Path(f), "rejected", reason)
