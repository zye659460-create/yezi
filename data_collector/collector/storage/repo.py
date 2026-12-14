"""数据库读写。所有 SQL 都在这里，runner 和命令行只调用这些方法。"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Iterable

from sqlalchemy import and_, desc, func, insert, or_, select, update
from sqlalchemy.engine import Engine

from collector.models import Record, as_utc
from collector.storage.db import diagnostics, gaps, judgments, records, runs, source_state, sources

STATE_DEFAULTS: dict[str, Any] = {
    "breaker": "closed",
    "needs_auth": False,
    "consecutive_failures": 0,
    "interval_multiplier": 1.0,
    "data_stale": False,
}


def _row(row) -> dict[str, Any]:
    out = dict(row._mapping)
    for k, v in out.items():
        if isinstance(v, datetime):
            out[k] = as_utc(v)
    return out


def _dialect_insert(engine: Engine, table):
    if engine.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert as pg_insert
        return pg_insert(table)
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    return sqlite_insert(table)


class Repo:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    # ---------- 来源与状态 ----------
    def sync_sources(self, cfgs: Iterable[Any], now: datetime) -> None:
        with self.engine.begin() as conn:
            for cfg in cfgs:
                values = {
                    "plugin": cfg.plugin, "dataset": cfg.dataset, "enabled": cfg.enabled,
                    "config": cfg.public_dict(), "updated_at": now,
                }
                stmt = _dialect_insert(self.engine, sources).values(name=cfg.name, **values)
                conn.execute(stmt.on_conflict_do_update(index_elements=["name"], set_=values))
                exists = conn.execute(select(source_state.c.source).where(source_state.c.source == cfg.name)).first()
                if not exists:
                    conn.execute(insert(source_state).values(source=cfg.name, **STATE_DEFAULTS))

    def get_state(self, source: str) -> dict[str, Any]:
        with self.engine.begin() as conn:
            row = conn.execute(select(source_state).where(source_state.c.source == source)).first()
            if row is None:
                conn.execute(insert(source_state).values(source=source, **STATE_DEFAULTS))
                row = conn.execute(select(source_state).where(source_state.c.source == source)).first()
        return _row(row)

    def update_state(self, source: str, **fields: Any) -> None:
        if not fields:
            return
        with self.engine.begin() as conn:
            conn.execute(update(source_state).where(source_state.c.source == source).values(**fields))

    def all_states(self) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(select(source_state).order_by(source_state.c.source))]

    def try_lease(self, source: str, now: datetime, seconds: int) -> bool:
        """简单的运行锁：防止两个定时任务同时跑同一个来源。"""
        self.get_state(source)
        with self.engine.begin() as conn:
            res = conn.execute(
                update(source_state)
                .where(and_(source_state.c.source == source,
                            or_(source_state.c.lease_until.is_(None), source_state.c.lease_until < now)))
                .values(lease_until=now + timedelta(seconds=seconds))
            )
            return res.rowcount == 1

    def release_lease(self, source: str) -> None:
        self.update_state(source, lease_until=None)

    # ---------- 运行记录 ----------
    def start_run(self, source: str, dataset: str, started_at: datetime, *, status: str = "running",
                  window_start=None, window_end=None, fallback_for: str | None = None) -> int:
        with self.engine.begin() as conn:
            res = conn.execute(insert(runs).values(
                source=source, dataset=dataset, started_at=started_at, status=status,
                window_start=window_start, window_end=window_end, fallback_for=fallback_for,
            ))
            return int(res.inserted_primary_key[0])

    def finish_run(self, run_id: int, **fields: Any) -> None:
        with self.engine.begin() as conn:
            conn.execute(update(runs).where(runs.c.id == run_id).values(**fields))

    def list_runs(self, source: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        q = select(runs).order_by(desc(runs.c.id)).limit(limit)
        if source:
            q = q.where(runs.c.source == source)
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(q)]

    # ---------- 数据 ----------
    def write_records(self, dataset: str, source: str, run_id: int, recs: list[Record],
                      verdicts: list[str], hits_by_index: dict[int, list[dict]], collected_at: datetime) -> dict[str, int]:
        counts = {"accepted": 0, "quarantined": 0, "rejected": 0}
        rows = []
        for i, (rec, verdict) in enumerate(zip(recs, verdicts)):
            if verdict == "REJECT" or rec.value is None or not rec.item_key:
                counts["rejected"] += 1
                continue
            status = "quarantined" if verdict == "QUARANTINE" else "accepted"
            counts[status] += 1
            rows.append({
                "dataset": dataset, "source": source, "item_key": rec.item_key, "metric": rec.metric,
                "value": float(rec.value), "observed_at": rec.observed_at, "collected_at": collected_at,
                "run_id": run_id, "status": status, "judge_hits": hits_by_index.get(i, []), "raw": rec.raw,
            })
        if rows:
            stmt = _dialect_insert(self.engine, records)
            stmt = stmt.on_conflict_do_update(
                index_elements=["dataset", "source", "item_key", "metric", "observed_at"],
                set_={c: stmt.excluded[c] for c in ("value", "collected_at", "run_id", "status", "judge_hits", "raw")},
            )
            with self.engine.begin() as conn:
                conn.execute(stmt, rows)
        return counts

    def history_for(self, dataset: str, source: str, keys: set[tuple[str, str]], lookback: int) -> dict[str, list[float]]:
        if not keys:
            return {}
        item_keys = sorted({k for k, _ in keys if k})
        buckets: dict[str, list[float]] = {}
        with self.engine.connect() as conn:
            for start in range(0, len(item_keys), 500):
                chunk = item_keys[start:start + 500]
                q = (select(records.c.item_key, records.c.metric, records.c.value)
                     .where(and_(records.c.dataset == dataset, records.c.source == source,
                                 records.c.status == "accepted", records.c.item_key.in_(chunk)))
                     .order_by(desc(records.c.observed_at)))
                for item_key, metric, value in conn.execute(q):
                    if (item_key, metric) not in keys:
                        continue
                    bucket = buckets.setdefault(f"{item_key}|{metric}", [])
                    if len(bucket) < lookback:
                        bucket.append(value)
        return {k: list(reversed(v)) for k, v in buckets.items()}

    def recent_batch_sizes(self, source: str, n: int = 7) -> list[int]:
        q = (select(runs.c.records_accepted + runs.c.records_quarantined)
             .where(and_(runs.c.source == source, runs.c.status == "success")).order_by(desc(runs.c.id)).limit(n))
        with self.engine.connect() as conn:
            return [int(r[0]) for r in conn.execute(q)]

    def latest_values(self, dataset: str, limit: int = 50) -> list[dict[str, Any]]:
        rn = func.row_number().over(
            partition_by=[records.c.source, records.c.item_key, records.c.metric],
            order_by=desc(records.c.observed_at),
        ).label("rn")
        inner = (select(records.c.source, records.c.item_key, records.c.metric, records.c.value,
                        records.c.observed_at, rn)
                 .where(and_(records.c.dataset == dataset, records.c.status == "accepted")).subquery())
        q = (select(inner.c.source, inner.c.item_key, inner.c.metric, inner.c.value, inner.c.observed_at,
                    source_state.c.data_stale, source_state.c.last_success_at)
             .select_from(inner.outerjoin(source_state, source_state.c.source == inner.c.source))
             .where(inner.c.rn == 1).order_by(desc(inner.c.value)).limit(limit))
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(q)]

    def count_records(self, source: str | None = None, status: str | None = None) -> int:
        q = select(func.count()).select_from(records)
        if source:
            q = q.where(records.c.source == source)
        if status:
            q = q.where(records.c.status == status)
        with self.engine.connect() as conn:
            return int(conn.execute(q).scalar_one())

    # ---------- 判断记录 ----------
    def add_judgment(self, run_id: int | None, source: str, dataset: str, verdict: str, counts: dict,
                     hits: list[dict], inp: dict, created_at: datetime) -> int:
        with self.engine.begin() as conn:
            res = conn.execute(insert(judgments).values(
                run_id=run_id, source=source, dataset=dataset, verdict=verdict, counts=counts,
                hits=hits, input=inp, created_at=created_at,
            ))
            return int(res.inserted_primary_key[0])

    def get_judgment(self, judgment_id: int) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(select(judgments).where(judgments.c.id == judgment_id)).first()
        return _row(row) if row else None

    def list_judgments(self, source: str | None = None, verdict: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        q = select(judgments.c.id, judgments.c.run_id, judgments.c.source, judgments.c.verdict,
                   judgments.c.counts, judgments.c.created_at, judgments.c.human_label).order_by(desc(judgments.c.id)).limit(limit)
        if source:
            q = q.where(judgments.c.source == source)
        if verdict:
            q = q.where(judgments.c.verdict == verdict)
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(q)]

    def label_judgment(self, judgment_id: int, label: str, note: str | None, now: datetime) -> bool:
        with self.engine.begin() as conn:
            res = conn.execute(update(judgments).where(judgments.c.id == judgment_id)
                               .values(human_label=label, human_note=note, labeled_at=now))
            return res.rowcount == 1

    def labeled_judgments(self) -> list[dict[str, Any]]:
        q = select(judgments).where(judgments.c.human_label.is_not(None)).order_by(judgments.c.id)
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(q)]

    # ---------- 诊断样本 ----------
    def add_diagnostic(self, *, run_id: int | None, source: str, kind: str, http_status: int | None,
                       url: str | None, message: str, sample: str | None, created_at: datetime) -> int:
        with self.engine.begin() as conn:
            res = conn.execute(insert(diagnostics).values(
                run_id=run_id, source=source, kind=kind, http_status=http_status, url=url,
                message=message, sample=sample, created_at=created_at,
            ))
            return int(res.inserted_primary_key[0])

    def list_diagnostics(self, source: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        q = (select(diagnostics.c.id, diagnostics.c.run_id, diagnostics.c.source, diagnostics.c.kind,
                    diagnostics.c.http_status, diagnostics.c.message, diagnostics.c.created_at,
                    func.length(diagnostics.c.sample).label("sample_chars"))
             .order_by(desc(diagnostics.c.id)).limit(limit))
        if source:
            q = q.where(diagnostics.c.source == source)
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(q)]

    def get_diagnostic(self, diag_id: int) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(select(diagnostics).where(diagnostics.c.id == diag_id)).first()
        return _row(row) if row else None

    # ---------- 缺口 ----------
    def open_or_extend_gap(self, source: str, start: datetime, end: datetime, reason: str, now: datetime) -> None:
        with self.engine.begin() as conn:
            row = conn.execute(
                select(gaps).where(and_(gaps.c.source == source, gaps.c.status == "pending"))
                .order_by(desc(gaps.c.window_end)).limit(1)
            ).first()
            if row is not None and as_utc(row.window_end) >= start - timedelta(seconds=1):
                conn.execute(update(gaps).where(gaps.c.id == row.id).values(
                    window_end=max(as_utc(row.window_end), end), reason=reason, updated_at=now))
            else:
                conn.execute(insert(gaps).values(source=source, window_start=start, window_end=end,
                                                 status="pending", reason=reason, created_at=now, updated_at=now))

    def resolve_gaps(self, source: str, status: str, reason: str, now: datetime, upto: datetime | None = None) -> int:
        cond = and_(gaps.c.source == source, gaps.c.status == "pending")
        if upto is not None:
            cond = and_(cond, gaps.c.window_end <= upto)
        with self.engine.begin() as conn:
            res = conn.execute(update(gaps).where(cond).values(status=status, reason=reason, updated_at=now))
            return res.rowcount

    def clip_pending_gaps(self, source: str, earliest: datetime, now: datetime, reason: str) -> int:
        """把待补缺口中早于 earliest 的部分标为“无法补采”（跨界的缺口拆成两段）。返回涉及的缺口数。"""
        touched = 0
        with self.engine.begin() as conn:
            rows = conn.execute(select(gaps).where(and_(
                gaps.c.source == source, gaps.c.status == "pending", gaps.c.window_start < earliest))).all()
            for row in rows:
                touched += 1
                if as_utc(row.window_end) <= earliest:
                    conn.execute(update(gaps).where(gaps.c.id == row.id)
                                 .values(status="unrecoverable", reason=reason, updated_at=now))
                else:
                    conn.execute(insert(gaps).values(
                        source=source, window_start=as_utc(row.window_start), window_end=earliest,
                        status="unrecoverable", reason=reason, created_at=now, updated_at=now))
                    conn.execute(update(gaps).where(gaps.c.id == row.id).values(window_start=earliest, updated_at=now))
        return touched

    def add_gap(self, source: str, start: datetime, end: datetime, status: str, reason: str, now: datetime) -> None:
        with self.engine.begin() as conn:
            conn.execute(insert(gaps).values(source=source, window_start=start, window_end=end,
                                             status=status, reason=reason, created_at=now, updated_at=now))

    def list_gaps(self, source: str | None = None, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        q = select(gaps).order_by(desc(gaps.c.id)).limit(limit)
        if source:
            q = q.where(gaps.c.source == source)
        if status:
            q = q.where(gaps.c.status == status)
        with self.engine.connect() as conn:
            return [_row(r) for r in conn.execute(q)]
