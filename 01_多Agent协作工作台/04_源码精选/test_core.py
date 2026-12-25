"""Unit tests for workbench core modules (event, models, router, taskcard, bus).

Pure stdlib unittest; all filesystem mutations are isolated in TemporaryDirectory.
Run:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

# Ensure workbench root is importable
WB_ROOT = Path(__file__).resolve().parent.parent
if str(WB_ROOT) not in sys.path:
    sys.path.insert(0, str(WB_ROOT))

import bus
import event
import models
import router
import taskcard


def _make_model(
    model_id: str,
    *,
    status: str = models.STATUS_HEALTHY,
    cost_tier: str = "free",
    caps: list[str] | None = None,
    error_rate_24h: float = 0.0,
    latency_p50_ms: int = 1200,
    priority: int = 3,
    cooldown_until: str = "",
) -> models.ModelHealth:
    return models.ModelHealth(
        model_id=model_id,
        provider=models.infer_provider(model_id),
        cost_tier=cost_tier,
        context_length=128000,
        capabilities=caps if caps is not None else ["code"],
        last_check="",
        status=status,
        latency_p50_ms=latency_p50_ms,
        error_rate_24h=error_rate_24h,
        quota_remaining=None,
        priority=priority,
        last_success="",
        recent_failures=[],
        cooldown_until=cooldown_until,
    )


class TestEventSchema(unittest.TestCase):
    """① 8 类事件合法/非法 Schema 校验与 channel 读写。"""

    def test_all_eight_event_types_constant(self) -> None:
        expected = {
            "task_created",
            "task_assigned",
            "task_started",
            "progress_update",
            "blocked",
            "approval_required",
            "task_completed",
            "task_failed",
        }
        self.assertEqual(event.ALL_EVENT_TYPES, expected)
        self.assertEqual(len(event.ALL_EVENT_TYPES), 8)

    def test_all_eight_event_types_roundtrip_and_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp) / "demo_proj"
            wd.mkdir()
            with mock.patch.object(event, "should_mirror_to_workbench", return_value=False):
                emitted = []
                for idx, et in enumerate(sorted(event.ALL_EVENT_TYPES)):
                    ev = event.emit(
                        wd,
                        event_type=et,
                        agent_id=f"agent-{idx}",
                        role="coder" if idx % 2 == 0 else "reviewer",
                        model_id="opencode/hy3-free",
                        message=f"msg-{et}",
                        task_id="t-20261225-001",
                        status="ok" if et != event.EVT_TASK_FAILED else "fail",
                        artifacts=[f"~/out/{idx}.md"],
                        requires_action=(et in (event.EVT_BLOCKED, event.EVT_APPROVAL_REQUIRED)),
                        parent_event_id=emitted[-1].event_id if emitted else None,
                        extra={"seq": idx},
                    )
                    emitted.append(ev)

            # Single-line JSONL roundtrip
            for ev in emitted:
                line = ev.to_jsonl()
                parsed = event.Event.from_jsonl(line)
                self.assertEqual(parsed, ev)
                self.assertIn(parsed.event_type, event.ALL_EVENT_TYPES)

            loaded = event.read_channel(wd, "demo_proj")
            self.assertEqual(len(loaded), 8)
            self.assertEqual({e.event_type for e in loaded}, event.ALL_EVENT_TYPES)

            # Filter helpers
            only_failed = event.filter_events(loaded, event_type=event.EVT_TASK_FAILED)
            self.assertEqual(len(only_failed), 1)
            self.assertEqual(only_failed[0].status, "fail")

            only_coder = event.filter_events(loaded, status="ok")
            self.assertEqual(len(only_coder), 7)

    def test_invalid_event_schema_rejected(self) -> None:
        # Corrupt JSON
        with self.assertRaises(json.JSONDecodeError):
            event.Event.from_jsonl("{not-valid-json")

        # Missing required fields
        with self.assertRaises(TypeError):
            event.Event.from_jsonl(json.dumps({"event_type": "task_created"}))

        # Unexpected extra field not in dataclass schema
        bad_payload = {
            "event_id": "e1",
            "task_id": "t1",
            "project_id": "p1",
            "agent_id": "a1",
            "role": "coder",
            "model_id": "opencode/hy3-free",
            "event_type": "task_created",
            "status": "ok",
            "timestamp": "2026-12-25T10:00:00+08:00",
            "message": "hello",
            "unknown_field": 123,
        }
        with self.assertRaises(TypeError):
            event.Event.from_jsonl(json.dumps(bad_payload))

    def test_read_channel_skips_malformed_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp) / "p"
            ch = event.channel_path(wd, "p")
            ch.parent.mkdir(parents=True, exist_ok=True)
            valid = event.Event(
                event_id="ok-1",
                task_id="t-1",
                project_id="p",
                agent_id="coder",
                role="coder",
                model_id="opencode/hy3-free",
                event_type=event.EVT_TASK_COMPLETED,
                status="ok",
                timestamp="2026-12-25T10:00:00+08:00",
                message="valid",
            )
            ch.write_text(
                "\n".join([
                    "{broken json",
                    json.dumps({"only": "partial"}),
                    valid.to_jsonl(),
                    "",
                ])
                + "\n",
                encoding="utf-8",
            )
            events = event.read_channel(wd, "p")
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].event_id, "ok-1")

    def test_mirror_condition(self) -> None:
        self.assertFalse(event.should_mirror_to_workbench(WB_ROOT))
        self.assertFalse(event.should_mirror_to_workbench(WB_ROOT / "tasks"))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(event.should_mirror_to_workbench(Path(tmp) / "external_proj"))


class TestRouterAndDegradation(unittest.TestCase):
    """② router.py 确定性路由打分与故障模型降级。"""

    def setUp(self) -> None:
        self.positions = [
            {"id": "planner", "backend": "workbuddy:deepseek-v4-pro"},
            {"id": "coder", "backend": "opencode/hy3-free"},
            {"id": "reviewer", "backend": "opencode/nemotron-3-ultra-free"},
        ]

    def _mock_env(self, health_map: dict[str, models.ModelHealth]):
        return (
            mock.patch.object(models, "load_health", return_value=health_map),
            mock.patch.object(router, "load_config", return_value={}),
            mock.patch.object(router, "load_positions", return_value=self.positions),
        )

    def test_deterministic_scoring_and_formula(self) -> None:
        free_coder = _make_model(
            "opencode/hy3-free",
            cost_tier="free",
            caps=["code"],
            error_rate_24h=0.0,
            latency_p50_ms=3000,
            priority=1,
        )
        paid_coder = _make_model(
            "workbuddy:glm-5",
            cost_tier="premium",
            caps=["code"],
            error_rate_24h=0.0,
            latency_p50_ms=3000,
            priority=1,
        )
        health_map = {free_coder.model_id: free_coder, paid_coder.model_id: paid_coder}

        p1, p2, p3 = self._mock_env(health_map)
        with p1, p2, p3:
            r1 = router.route("coder")
            r2 = router.route("coder")
            r3 = router.route("coder")

        self.assertEqual(r1.model_id, r2.model_id)
        self.assertEqual(r2.model_id, r3.model_id)
        self.assertEqual(r1.score, r2.score)
        self.assertEqual(r1.model_id, "opencode/hy3-free")
        self.assertFalse(r1.fallback)

        # Exact formula check
        w = router.DEFAULT_WEIGHTS
        expected_score = (
            w["capability"] * 1.0
            + w["health"] * 1.0
            + w["history"] * 1.0
            - w["cost"] * 0.0
            - w["latency"] * (3000 / router.LATENCY_CAP_MS)
        )
        self.assertAlmostEqual(r1.score, round(expected_score, 4), places=4)

    def test_degraded_and_cooldown_models_filtered(self) -> None:
        future_cd = (datetime.now().astimezone() + timedelta(minutes=30)).isoformat(timespec="seconds")
        past_cd = (datetime.now().astimezone() - timedelta(minutes=5)).isoformat(timespec="seconds")
        health_map = {
            "m-unavail": _make_model("m-unavail", status=models.STATUS_UNAVAILABLE, priority=1),
            "m-limited": _make_model("m-limited", status=models.STATUS_RATE_LIMITED, priority=1),
            "m-depr": _make_model("m-depr", status=models.STATUS_DEPRECATED, priority=1),
            "m-cooldown": _make_model("m-cooldown", status=models.STATUS_HEALTHY, priority=1, cooldown_until=future_cd),
            "m-ok": _make_model("m-ok", status=models.STATUS_HEALTHY, priority=5, cooldown_until=past_cd),
        }
        cands = router.available_candidates(health_map)
        self.assertEqual(cands, ["m-ok"])

        p1, p2, p3 = self._mock_env(health_map)
        with p1, p2, p3:
            res = router.route("coder")
        self.assertEqual(res.model_id, "m-ok")
        self.assertFalse(res.fallback)

    def test_all_degraded_falls_back_to_static_default(self) -> None:
        health_map = {
            "opencode/hy3-free": _make_model("opencode/hy3-free", status=models.STATUS_UNAVAILABLE),
            "opencode/nemotron-3-ultra-free": _make_model(
                "opencode/nemotron-3-ultra-free", status=models.STATUS_RATE_LIMITED
            ),
        }
        p1, p2, p3 = self._mock_env(health_map)
        with p1, p2, p3:
            res = router.route("reviewer")
        self.assertTrue(res.fallback)
        self.assertEqual(res.model_id, "opencode/nemotron-3-ultra-free")
        self.assertEqual(res.score, 0.0)
        self.assertIn("all degraded", res.reason)

    def test_passive_failure_degradation_and_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hp = Path(tmp) / "model_health.json"
            with mock.patch.object(models, "health_path", return_value=hp):
                m1 = models.record_failure("opencode/test-free", "HTTP 429 rate limit")
                self.assertEqual(m1.status, models.STATUS_RATE_LIMITED)
                self.assertGreater(m1.error_rate_24h, 0.3)

                models.record_failure("opencode/test-free", "HTTP 429 rate limit")
                m3 = models.record_failure("opencode/test-free", "HTTP 429 rate limit")
                self.assertEqual(m3.status, models.STATUS_UNAVAILABLE)

                recovered = models.record_success("opencode/test-free", 1500)
                self.assertEqual(recovered.status, models.STATUS_HEALTHY)
                self.assertTrue(bool(recovered.cooldown_until))

                # Permanent backend missing goes straight to UNAVAILABLE
                missing = models.record_failure("opencode/missing-cli", "FileNotFoundError: command not found")
                self.assertEqual(missing.status, models.STATUS_UNAVAILABLE)


class TestTaskCardAndPermissions(unittest.TestCase):
    """③ taskcard.py 权限门拦截与 TaskCard 生命周期。"""

    def test_safe_mode_allows_only_read(self) -> None:
        self.assertTrue(taskcard.check_permission(taskcard.PERM_READ, "~/a.py", taskcard.TRUST_SAFE).allowed)
        for perm in (taskcard.PERM_WRITE, taskcard.PERM_DELETE, taskcard.PERM_NETWORK, taskcard.PERM_SHELL):
            dec = taskcard.check_permission(perm, "~/a.py", taskcard.TRUST_SAFE)
            self.assertFalse(dec.allowed, f"safe mode should block {perm}")
            self.assertTrue(dec.requires_action)

    def test_developer_mode_workspace_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            allowed_root = Path(tmp) / "ws"
            allowed_root.mkdir()
            outside_file = Path(tmp) / "outside.txt"
            inside_file = allowed_root / "src" / "main.py"

            with mock.patch.dict(os.environ, {"WORKBENCH_ALLOW_ROOTS": str(allowed_root)}):
                self.assertTrue(
                    taskcard.check_permission(taskcard.PERM_WRITE, str(inside_file), taskcard.TRUST_DEVELOPER).allowed
                )
                blocked_outside = taskcard.check_permission(
                    taskcard.PERM_WRITE, str(outside_file), taskcard.TRUST_DEVELOPER
                )
                self.assertFalse(blocked_outside.allowed)
                self.assertTrue(blocked_outside.requires_action)

                blocked_empty = taskcard.check_permission(taskcard.PERM_WRITE, "", taskcard.TRUST_DEVELOPER)
                self.assertFalse(blocked_empty.allowed)
                self.assertTrue(blocked_empty.requires_action)

                blocked_del = taskcard.check_permission(
                    taskcard.PERM_DELETE, str(inside_file), taskcard.TRUST_DEVELOPER
                )
                self.assertFalse(blocked_del.allowed)
                self.assertTrue(blocked_del.requires_action)

                self.assertTrue(
                    taskcard.check_permission(taskcard.PERM_SHELL, "", taskcard.TRUST_DEVELOPER).allowed
                )

    def test_autonomous_mode_still_guards_delete_and_shell(self) -> None:
        self.assertTrue(taskcard.check_permission(taskcard.PERM_WRITE, "~/x.py", taskcard.TRUST_AUTONOMOUS).allowed)
        self.assertTrue(taskcard.check_permission(taskcard.PERM_NETWORK, "", taskcard.TRUST_AUTONOMOUS).allowed)
        for perm in (taskcard.PERM_DELETE, taskcard.PERM_SHELL):
            dec = taskcard.check_permission(perm, "~/x.py", taskcard.TRUST_AUTONOMOUS)
            self.assertFalse(dec.allowed)
            self.assertTrue(dec.requires_action)

    def test_taskcard_lifecycle_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp) / "tasks"
            with mock.patch.object(taskcard, "tasks_dir", return_value=tdir):
                card = taskcard.create_task(
                    title="Parser boundary fix",
                    workdir=tmp,
                    roles=["planner", "coder", "reviewer"],
                    acceptance=["unittest exit 0"],
                    priority=1,
                    trust_mode=taskcard.TRUST_DEVELOPER,
                )
                self.assertTrue(card.path().exists())
                loaded = taskcard.load_task(card.task_id)
                self.assertIsNotNone(loaded)
                self.assertEqual(loaded.status, "pending")

                loaded.mark("done")
                self.assertEqual(len(taskcard.list_tasks(status="done")), 1)
                self.assertEqual(len(taskcard.list_tasks(status="pending")), 0)


class TestEventBus(unittest.TestCase):
    """④ bus.py jsonl 事件聚合读取与订阅分发。"""

    def test_read_all_filters_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ch_dir = Path(tmp) / "channels"
            ch_dir.mkdir()
            ev1 = event.Event(
                event_id="1", task_id="t1", project_id="alpha", agent_id="a1", role="planner",
                model_id="workbuddy:deepseek-v4-pro", event_type=event.EVT_TASK_CREATED, status="ok",
                timestamp="2026-12-25T10:00:01+08:00", message="created",
            )
            ev2 = event.Event(
                event_id="2", task_id="t1", project_id="alpha", agent_id="a2", role="reviewer",
                model_id="opencode/nemotron-3-ultra-free", event_type=event.EVT_TASK_FAILED, status="fail",
                timestamp="2026-12-25T10:00:02+08:00", message="reject",
            )
            ev3 = event.Event(
                event_id="3", task_id="t2", project_id="beta", agent_id="a3", role="coder",
                model_id="opencode/hy3-free", event_type=event.EVT_TASK_COMPLETED, status="ok",
                timestamp="2026-12-25T10:00:03+08:00", message="done",
            )
            (ch_dir / "alpha.jsonl").write_text(ev1.to_jsonl() + "\n" + ev2.to_jsonl() + "\n", encoding="utf-8")
            (ch_dir / "beta.jsonl").write_text(ev3.to_jsonl() + "\n", encoding="utf-8")

            with mock.patch.object(bus, "channels_dir", return_value=ch_dir):
                all_ev = bus.read_all()
                self.assertEqual(len(all_ev), 3)
                self.assertEqual([e["event_id"] for e in all_ev], ["1", "2", "3"])
                self.assertEqual(all_ev[0]["_channel"], "alpha")

                only_alpha = bus.read_all(project="alpha")
                self.assertEqual(len(only_alpha), 2)

                only_failed = bus.read_all(event_type=event.EVT_TASK_FAILED)
                self.assertEqual(len(only_failed), 1)
                self.assertEqual(only_failed[0]["task_id"], "t1")

                only_since = bus.read_all(since="2026-12-25T10:00:02+08:00", limit=1)
                self.assertEqual([e["event_id"] for e in only_since], ["3"])

                counts = bus.summary_by_type(all_ev)
                self.assertEqual(counts[event.EVT_TASK_FAILED], 1)
                self.assertIn("reject", bus.fmt_event(all_ev[1]))

    def test_event_bus_subscribe_poll_once_and_unsubscribe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ch_dir = Path(tmp) / "channels"
            ch_dir.mkdir()
            ch_file = ch_dir / "demo.jsonl"

            ev1 = event.Event(
                event_id="e1", task_id="t1", project_id="demo", agent_id="r", role="reviewer",
                model_id="opencode/nemotron-3-ultra-free", event_type=event.EVT_BLOCKED, status="blocked",
                timestamp="2026-12-25T11:00:01+08:00", message="edge case missed", requires_action=True,
            )
            ch_file.write_text(ev1.to_jsonl() + "\n", encoding="utf-8")

            received: list[dict] = []
            def bad_cb(_ev: dict) -> None:
                raise RuntimeError("must not break bus")

            with mock.patch.object(bus, "channels_dir", return_value=ch_dir):
                eb = bus.EventBus()
                sub_ok = eb.subscribe(on_event=received.append, project_id="demo", event_type=event.EVT_BLOCKED)
                eb.subscribe(on_event=bad_cb, project_id="demo")

                n1 = eb.poll_once()
                self.assertEqual(n1, 1)
                self.assertEqual(len(received), 1)
                self.assertEqual(received[0]["event_id"], "e1")

                # Re-poll without new lines dispatches nothing
                self.assertEqual(eb.poll_once(), 0)

                # Unsubscribe stops future deliveries
                eb.unsubscribe(sub_ok)
                ev2 = event.Event(
                    event_id="e2", task_id="t1", project_id="demo", agent_id="r", role="reviewer",
                    model_id="opencode/nemotron-3-ultra-free", event_type=event.EVT_BLOCKED, status="blocked",
                    timestamp="2026-12-25T11:00:02+08:00", message="second",
                )
                with ch_file.open("a", encoding="utf-8") as f:
                    f.write(ev2.to_jsonl() + "\n")
                self.assertEqual(eb.poll_once(), 0)
                self.assertEqual(len(received), 1)


if __name__ == "__main__":
    unittest.main()
