"""API latency benchmark. Usage: python scripts/benchmark.py [--base URL] [--n N]

Requires a running backend. Reports p50/p95 for key endpoints.
"""
import argparse
import asyncio
import json
import statistics
import time

import httpx


async def timed(client, method, url, **kw):
    t = time.perf_counter()
    r = await client.request(method, url, **kw)
    return (time.perf_counter() - t) * 1000, r


def pct(vals, p):
    if not vals:
        return 0.0
    vals = sorted(vals)
    k = max(0, min(len(vals) - 1, int(len(vals) * p / 100)))
    return vals[k]


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--n", type=int, default=30)
    args = ap.parse_args()
    base = args.base
    n = args.n

    async with httpx.AsyncClient(base_url=base, timeout=30) as c:
        # auth
        _, r = await timed(c, "POST", "/api/v1/auth/dev-login",
                           json={"email": "bench@x.com"})
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        _, r = await timed(c, "POST", "/api/v1/prospects", headers=h,
                           json={"name": "Bench Prospect"})
        pid = r.json()["id"]
        _, r = await timed(c, "POST", "/api/v1/calls", headers=h,
                           json={"prospect_id": pid})
        call_id = r.json()["id"]
        await c.post(f"/api/v1/calls/{call_id}/transcript", headers=h,
                     json={"speaker": "prospect",
                           "text": "Your price is too high, tell me more"})

        results = {}
        # warmup
        for _ in range(3):
            await c.get("/api/v1/health")

        for name, method, url, kw in [
            ("health", "GET", "/api/v1/health", {}),
            ("prospects_list", "GET", "/api/v1/prospects", {"headers": h}),
            ("prospect_get", "GET", f"/api/v1/prospects/{pid}", {"headers": h}),
            ("playbooks_list", "GET", "/api/v1/playbooks", {"headers": h}),
            ("analytics", "GET", "/api/v1/analytics/overview", {"headers": h}),
            ("insight_mock", "POST", f"/api/v1/calls/{call_id}/insights",
             {"headers": h, "json": {}}),
            ("insight_stream", "POST", f"/api/v1/calls/{call_id}/insights/stream",
             {"headers": h, "json": {}}),
        ]:
            vals = []
            for _ in range(n):
                ms, r = await timed(c, method, url, **kw)
                if r.status_code >= 500:
                    print(f"  {name}: HTTP {r.status_code}")
                vals.append(ms)
            results[name] = vals

    print(f"\n{'endpoint':<18} {'p50':>8} {'p95':>8} {'mean':>8} {'n':>4}")
    print("-" * 50)
    for name, vals in results.items():
        print(f"{name:<18} {pct(vals,50):>7.1f}ms {pct(vals,95):>7.1f}ms "
              f"{statistics.mean(vals):>7.1f}ms {len(vals):>4}")


if __name__ == "__main__":
    asyncio.run(main())
