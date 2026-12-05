# Tienda distribuida con Grafana — Alexander Ñacato

Dos servicios FastAPI se comunican por HTTP: **pedidos** llama a **pagos**. Envían logs, métricas y trazas a una pila local de Grafana, Loki, Tempo y Prometheus. No hace falta cuenta ni archivo `.env`.

## Ejecutar

Necesitas Docker Desktop con motor Linux, Docker Compose v2, Internet para la primera descarga y los puertos `8001`, `8002` y `3000` libres. Desde esta carpeta ejecuta:

```powershell
docker compose up --build -d
```

Compose inicia los servicios y ejecuta automáticamente los escenarios `ok`, `slow` y `error`. Comprueba que `demo` terminó con código 0:

```powershell
docker compose logs demo
docker compose ps -a
```

La salida esperada es **200, 200 y 502**, seguida de `Tres escenarios verificados`. En `slow` hay unos 2 segundos de latencia; en `error` pagos simula una excepción. Puedes repetir la prueba con `docker compose run --rm demo`.

| Componente | URL |
|---|---|
| Pedidos | http://localhost:8001/docs |
| Pagos | http://localhost:8002/docs |
| Grafana | http://localhost:3000 |

## Qué demuestra

- Los logs son JSON, incluyen nivel `INFO`, `WARNING` o `ERROR`, `order_id`, `scenario`, `trace_id` y `span_id`.
- Las métricas `demo_requests_total` y `demo_operation_duration_ms` registran resultado y duración.
- La cabecera `traceparent` conecta la solicitud de pedidos con pagos en una traza distribuida. `demo` comprueba el mismo `trace_id` en ambos servicios.
- Los servicios exportan las tres señales por OTLP/HTTP a la [imagen oficial Grafana OTEL-LGTM](https://github.com/grafana/docker-otel-lgtm).

## Visualizar y analizar

Abre **http://localhost:3000**. Si pide credenciales, usa `admin` / `admin`. Espera unos 10 segundos después de `demo` y entra en **Explore**:

1. **Loki:** busca logs de `alexander-orders` y `alexander-payments`; revisa los niveles y campos de contexto.
2. **Tempo:** abre una traza y verifica que contiene pedidos y pagos.
3. **Prometheus:** busca `demo_requests_total` y `demo_operation_duration_ms`; compara `scenario=slow` y `scenario=ok`.
4. Explica el incidente: `slow` aumenta la duración y genera `WARNING`; `error` genera `ERROR` y una traza fallida.

También puedes ver los JSON con `docker compose logs orders payments`.

## Capturas para entregar

Después de ejecutar, guarda capturas **reales** con estos nombres en `screenshots/`. Ya están enlazadas en este README:

- `01-compose.png`: `docker compose ps -a` con `demo` terminado correctamente.
- `02-logs.png`: Loki con niveles y contexto.
- `03-traza.png`: Tempo con los dos servicios.
- `04-metricas.png`: Prometheus con las métricas.

![Contenedores y prueba](screenshots/01-compose.png)

![Logs estructurados](screenshots/02-logs.png)

![Traza distribuida](screenshots/03-traza.png)

![Métricas](screenshots/04-metricas.png)

Para detener la aplicación: `docker compose down`.

## Fuentes

- [Grafana OTEL-LGTM](https://github.com/grafana/docker-otel-lgtm)
- [OpenTelemetry: propagación de contexto](https://opentelemetry.io/docs/concepts/context-propagation/)"# Practica_Observabilidad_-acato" 
