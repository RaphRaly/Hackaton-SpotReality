import asyncio
import json

from spotreality.events import EventBus


def test_empty_stream_opens_and_wakes_for_worker_thread():
    async def exercise():
        bus = EventBus("dana")
        stream = bus.stream()
        try:
            assert (await asyncio.wait_for(anext(stream), 1)).startswith(":")
            next_event = asyncio.create_task(anext(stream))
            await asyncio.sleep(0)
            published = await asyncio.to_thread(bus.publish, "control.reset", {})
            message = await asyncio.wait_for(next_event, 1)
            assert json.loads(message.split("data: ", 1)[1]) == published
        finally:
            await stream.aclose()

    asyncio.run(exercise(), debug=True)
