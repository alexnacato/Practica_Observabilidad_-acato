import os
import time
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from opentelemetry import propagate
from opentelemetry.trace import SpanKind, Status, StatusCode

from observability import logger, record_operation, trace_id, tracer

app = FastAPI(title="Pedidos de Alexander")
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://payments:8000")


class Order(BaseModel):
    order_id: str = Field(min_length=1)
    amount: float = Field(gt=0)


@app.get("/health")
def health():
    return {"status": "ok", "service": "orders"}


@app.post("/orders")
async def create_order(order: Order, scenario: Literal["ok", "slow", "error"] = "ok"):
    started = time.perf_counter()
    outcome = "error"
    with tracer.start_as_current_span("create_order", kind=SpanKind.SERVER) as span:
        span.set_attribute("order.id", order.order_id)
        span.set_attribute("demo.scenario", scenario)
        logger.info(
            "Pedido recibido",
            extra={"order_id": order.order_id, "amount": order.amount, "scenario": scenario},
        )
        try:
            with tracer.start_as_current_span("charge_payment", kind=SpanKind.CLIENT):
                headers = {}
                propagate.inject(headers)
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.post(
                        f"{PAYMENTS_URL}/charge",
                        params={"scenario": scenario},
                        json=order.model_dump(),
                        headers=headers,
                    )
                response.raise_for_status()
            outcome = "success"
            logger.info(
                "Pedido confirmado",
                extra={"order_id": order.order_id, "scenario": scenario},
            )
            return {
                "order_id": order.order_id,
                "status": "confirmed",
                "payment": response.json(),
                "trace_id": trace_id(),
            }
        except (httpx.HTTPStatusError, httpx.RequestError) as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR))
            logger.error(
                "No se pudo confirmar el pedido",
                extra={"order_id": order.order_id, "scenario": scenario, "error": str(exc)},
            )
            raise HTTPException(status_code=502, detail="Falló el servicio de pagos") from exc
        finally:
            elapsed_ms = record_operation(started, scenario, outcome)
            if elapsed_ms >= 1500:
                logger.warning(
                    "Pedido con latencia alta",
                    extra={"order_id": order.order_id, "scenario": scenario, "duration_ms": elapsed_ms},
                )
