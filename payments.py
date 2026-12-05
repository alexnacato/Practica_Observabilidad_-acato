import asyncio
import time
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from opentelemetry import propagate
from opentelemetry.trace import SpanKind, Status, StatusCode

from observability import logger, record_operation, trace_id, tracer

app = FastAPI(title="Pagos de Alexander")


class Charge(BaseModel):
    order_id: str = Field(min_length=1)
    amount: float = Field(gt=0)


@app.get("/health")
def health():
    return {"status": "ok", "service": "payments"}


@app.post("/charge")
async def charge_payment(
    charge: Charge,
    request: Request,
    scenario: Literal["ok", "slow", "error"] = "ok",
):
    started = time.perf_counter()
    outcome = "error"
    parent = propagate.extract(dict(request.headers))
    with tracer.start_as_current_span(
        "charge_payment", context=parent, kind=SpanKind.SERVER
    ) as span:
        span.set_attribute("order.id", charge.order_id)
        span.set_attribute("payment.amount", charge.amount)
        span.set_attribute("demo.scenario", scenario)
        logger.info(
            "Cobro iniciado",
            extra={"order_id": charge.order_id, "amount": charge.amount, "scenario": scenario},
        )
        try:
            if scenario == "slow":
                await asyncio.sleep(2)
            if scenario == "error":
                raise RuntimeError("Pasarela de pagos simulada no disponible")
            outcome = "success"
            logger.info(
                "Cobro aprobado",
                extra={"order_id": charge.order_id, "scenario": scenario},
            )
            return {"status": "approved", "trace_id": trace_id()}
        except RuntimeError as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR))
            logger.error(
                "Cobro rechazado por excepción",
                extra={"order_id": charge.order_id, "scenario": scenario, "error": str(exc)},
            )
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            elapsed_ms = record_operation(started, scenario, outcome)
            if elapsed_ms >= 1500:
                logger.warning(
                    "Cobro con latencia alta",
                    extra={"order_id": charge.order_id, "scenario": scenario, "duration_ms": elapsed_ms},
                )
