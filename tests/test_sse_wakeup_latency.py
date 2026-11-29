"""Invocation SSE events must wake inside a single Action step budget.

Before the fix ``/invocations/{id}/events`` emitted one keepalive comment and
then slept a full second before looking for events again, so a caller that
subscribed right after ``202 Accepted`` paid ~1 s of artificial latency on every
Action/Session step. These tests pin the 20 ms poll cadence, the independent 1 s
keepalive cadence and the tail flush that closes the race between
``events_after`` and the phase snapshot.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from forge_tool import (
    TOOL_ENDPOINT_PROTOCOL,
    ToolEndpointDescriptor,
    ToolEvent,
    ToolOperationDescriptor,
    ToolResult,
    make_registration_envelope,
)

from forge_gateway.config import GatewayConfig
from forge_gateway.controllers import tool_controller
from forge_gateway.controllers.tool_controller import register_tool_routes
from forge_gateway.services.runtime_service import GatewayRuntime

_TERMINAL_EVENT = "executor_completed"
_KEEPALIVE_FRAME = ": keepalive\n\n"
_STREAM_DEADLINE_S = 3.0


class _EventStreamRequest:
    """Minimal ``Request`` double: the stream reads headers and disconnects only."""

    def __init__(self, last_event_id: str = "-1") -> None:
        self.headers = {"last-event-id": last_event_id}

    async def is_disconnected(self) -> bool:
        return False


def _config() -> GatewayConfig:
    return GatewayConfig.from_dict(
        {
            "joint_order": [],
            "tools": {
                "enabled": True,
                "lease_ttl_ms": 15_000,
                "invoke_timeout_ms": 5_000,
                "ambiguous_fence_ttl_ms": 30_000,
                "invocation_capacity": 2,
                "event_capacity": 8,
                "retention_sec": 60,
                "providers": [
                    {
                        "endpoint_id": "robot.arm",
                        "input_id": "arm/to_gateway",
                        "output_id": "gateway/to_arm",
                    }
                ],
                "specs": [
                    {
                        "tool_id": "robot.pick",
                        "implementation_id": "arm.primary",
                        "endpoint_id": "robot.arm",
                        "operation": "pick",
                        "semantics": "action",
                    }
                ],
            },
        }
    )


def _start_runtime() -> GatewayRuntime:
    runtime = GatewayRuntime(_config())
    descriptor = ToolEndpointDescriptor(
        protocol_version=TOOL_ENDPOINT_PROTOCOL,
        endpoint_id="robot.arm",
        operations=(
            ToolOperationDescriptor(
                name="pick",
                semantics="action",
                cancellable=True,
                status_supported=True,
            ),
        ),
    )
    runtime.tool_gateway.handle_input(
        "arm/to_gateway",
        make_registration_envelope(
            descriptor,
            endpoint_instance_id="arm-instance-1",
            request_id="register-1",
        ),
        received_at=time.monotonic(),
    )
    assert runtime.tool_gateway.take_outbound() is not None
    return runtime


def _events_endpoint(app: FastAPI) -> Any:
    for route in app.routes:
        if getattr(route, "path", None) == "/invocations/{invocation_id}/events":
            return route.endpoint
    raise AssertionError("the invocation events route is not registered")


async def _open_stream(
    app: FastAPI, invocation_id: str, *, last_event_id: str = "-1"
) -> Any:
    request = _EventStreamRequest(last_event_id)
    response = await _events_endpoint(app)(invocation_id, request)
    assert isinstance(response, StreamingResponse), response
    return response.body_iterator


def _live_invocation(runtime: GatewayRuntime) -> tuple[str, tuple[str, str]]:
    """Create an accepted, running invocation with an empty event log."""

    created = runtime.tool_gateway.submit_http_action("robot.pick", {})
    key = (str(created["invocation_id"]), str(created["attempt_id"]))
    store = runtime.tool_gateway.action_invocations
    now = time.monotonic()
    assert store.establish_accepted(key, now=now)
    assert store.set_phase(key, "running", now=now)
    return key[0], key


async def _drain(body: Any) -> list[str]:
    chunks: list[str] = []
    async for chunk in body:
        chunks.append(chunk)
    return chunks


async def _complete_after(
    runtime: GatewayRuntime, key: tuple[str, str], delay: float
) -> None:
    await asyncio.sleep(delay)
    store = runtime.tool_gateway.action_invocations
    assert store.append_event(
        key,
        ToolEvent(type=_TERMINAL_EVENT, data={"final": True}),
        provider_sequence=0,
    )
    assert store.set_phase(
        key,
        "completed",
        now=time.monotonic(),
        result=ToolResult(status="succeeded", outputs={"ok": True}),
    )


def test_stream_cadence_constants_pin_the_contract() -> None:
    assert tool_controller._SSE_POLL_INTERVAL_SEC <= 0.02
    assert tool_controller._SSE_KEEPALIVE_INTERVAL_SEC == 1.0


def test_terminal_event_wakes_the_stream_well_under_a_second() -> None:
    runtime = _start_runtime()
    app = FastAPI()
    register_tool_routes(app, runtime)

    async def scenario() -> tuple[list[str], float]:
        invocation_id, key = _live_invocation(runtime)
        body = await _open_stream(app, invocation_id)
        started = time.monotonic()
        try:
            frames, _ = await asyncio.gather(
                asyncio.wait_for(_drain(body), timeout=_STREAM_DEADLINE_S),
                _complete_after(runtime, key, 0.05),
            )
        finally:
            await body.aclose()
        return frames, time.monotonic() - started

    try:
        frames, elapsed = asyncio.run(scenario())
    finally:
        runtime.close()

    assert frames[0] == _KEEPALIVE_FRAME, frames
    assert any(f"event: {_TERMINAL_EVENT}" in frame for frame in frames), frames
    assert elapsed < 0.25, (
        f"the stream needed {elapsed:.3f} s to deliver a terminal event that "
        "arrived 50 ms after it opened (expected < 0.25 s, not a 1 s sleep)"
    )


def test_idle_stream_keepalives_are_immediate_and_not_spammed() -> None:
    runtime = _start_runtime()
    app = FastAPI()
    register_tool_routes(app, runtime)

    async def scenario() -> list[tuple[float, str]]:
        invocation_id, _ = _live_invocation(runtime)
        body = await _open_stream(app, invocation_id)
        started = time.monotonic()
        frames: list[tuple[float, str]] = []

        async def drain() -> None:
            async for chunk in body:
                frames.append((time.monotonic() - started, chunk))

        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(drain(), timeout=0.35)
        await body.aclose()
        return frames

    try:
        frames = asyncio.run(scenario())
    finally:
        runtime.close()

    assert frames, "an idle running invocation must keep its stream alive"
    assert frames[0][1] == _KEEPALIVE_FRAME, frames
    assert frames[0][0] < 0.1, "the first idle poll must keepalive immediately"
    assert all(chunk == _KEEPALIVE_FRAME for _, chunk in frames), frames
    assert len(frames) == 1, (
        f"{len(frames)} keepalive frames in 0.35 s: the 20 ms event poll interval "
        "must not be reused as the keepalive interval"
    )


def test_terminal_event_in_the_snapshot_race_is_flushed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runtime = _start_runtime()
    app = FastAPI()
    register_tool_routes(app, runtime)

    async def scenario() -> list[str]:
        invocation_id, key = _live_invocation(runtime)
        store = runtime.tool_gateway.action_invocations
        honest_events_after = store.events_after
        raced = {"armed": True}

        def racing_events_after(
            action_key: tuple[str, str], sequence: int, *, now: float
        ) -> Any:
            events = honest_events_after(action_key, sequence, now=now)
            if raced["armed"]:
                raced["armed"] = False
                # The provider finishes exactly inside the window between the
                # empty poll and the phase snapshot.
                assert store.append_event(
                    key,
                    ToolEvent(type=_TERMINAL_EVENT, data={"final": True}),
                    provider_sequence=0,
                )
                assert store.set_phase(
                    key,
                    "completed",
                    now=time.monotonic(),
                    result=ToolResult(status="succeeded", outputs={}),
                )
            return events

        monkeypatch.setattr(store, "events_after", racing_events_after)
        body = await _open_stream(app, invocation_id)
        try:
            return await asyncio.wait_for(_drain(body), timeout=_STREAM_DEADLINE_S)
        finally:
            await body.aclose()

    try:
        frames = asyncio.run(scenario())
    finally:
        runtime.close()

    assert len(frames) == 1, frames
    assert frames[0].startswith("id: 0\n"), frames
    assert f"event: {_TERMINAL_EVENT}" in frames[0], frames
