import asyncio
import time

from app.services.probe import simulate_device_probe

SAMPLE_DEVICE_IDS = ["RTR-101", "SW-102", "SRV-103"]


async def probe_sequentially(device_ids: list[str]) -> list[dict]:
    results = []
    for device_id in device_ids:
        results.append(await simulate_device_probe(device_id))
    return results


async def probe_concurrently(device_ids: list[str]) -> list[dict]:
    return list(await asyncio.gather(*(simulate_device_probe(d) for d in device_ids)))


async def main() -> None:
    start = time.perf_counter()
    sequential = await probe_sequentially(SAMPLE_DEVICE_IDS)
    sequential_elapsed = time.perf_counter() - start

    start = time.perf_counter()
    concurrent = await probe_concurrently(SAMPLE_DEVICE_IDS)
    concurrent_elapsed = time.perf_counter() - start

    print("Sequential results:", sequential)
    print(f"Sequential elapsed: {sequential_elapsed:.2f}s")
    print("Concurrent results:", concurrent)
    print(f"Concurrent elapsed: {concurrent_elapsed:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
