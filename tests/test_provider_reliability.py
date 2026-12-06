import asyncio

import httpx
import pytest

from app import providers


@pytest.mark.parametrize(("status", "headers", "expected_calls"), [
    (403, {}, 1),
    (429, {}, 1),
    (503, {"Retry-After": "30"}, 1),
    (503, {}, 2),
])
def test_only_transient_http_failures_retry(status, headers, expected_calls):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, headers=headers)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await providers.safe("test", providers.get(client, "https://example.com", {}))
    result = asyncio.run(run())
    assert result.status == "failed"
    assert len(calls) == expected_calls
    assert f"HTTP {status}" in result.warning


def test_source_deadline_cancels_slow_work_without_cancelling_peer():
    slow_stopped = False

    async def slow():
        nonlocal slow_stopped
        try:
            await asyncio.Event().wait()
        finally:
            slow_stopped = True

    async def fast():
        return {"data": 1}

    async def run():
        return await asyncio.gather(
            providers.safe("slow", slow(), deadline=.01),
            providers.safe("fast", fast()),
        )

    timed_out, reported = asyncio.run(run())
    assert slow_stopped
    assert timed_out.status == "failed" and timed_out.warning == "Provider timed out."
    assert reported.status == "reported" and reported.value == {"data": 1}


def test_image_rejects_truncated_body_with_valid_signature():
    async def run():
        def handler(_request):
            return httpx.Response(
                200, content=b"\xff\xd8\xffpartial", headers={"Content-Type": "image/jpeg"},
            )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await providers.safe(providers.IMAGE, providers.imagery(client, (-73.1, 41.2), None))

    result = asyncio.run(run())
    assert result.status == "failed"
