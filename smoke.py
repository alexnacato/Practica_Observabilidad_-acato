import time
import httpx

BASE = "http://orders:8000"
CASES = [("ok", 200), ("slow", 200), ("error", 502)]

with httpx.Client(timeout=15.0) as client:
    for _ in range(60):
        try:
            if client.get("http://lgtm:3000/api/health").status_code == 200:
                break
        except httpx.RequestError:
            pass
        time.sleep(1)
    else:
        raise SystemExit("Grafana no estuvo disponible")

    for _ in range(30):
        try:
            if client.get(f"{BASE}/health").status_code == 200:
                break
        except httpx.RequestError:
            pass
        time.sleep(1)
    else:
        raise SystemExit("orders no estuvo disponible")

    for scenario, expected in CASES:
        response = client.post(
            f"{BASE}/orders",
            params={"scenario": scenario},
            json={"order_id": f"A-{scenario}", "amount": 25.5},
        )
        print(scenario, response.status_code, response.text, flush=True)
        assert response.status_code == expected, (scenario, response.text)
        if scenario != "error":
            assert len(response.json()["trace_id"]) == 32
            assert response.json()["payment"]["trace_id"] == response.json()["trace_id"]

print("Tres escenarios verificados: éxito, latencia y excepción.")