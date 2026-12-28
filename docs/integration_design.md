# Plugging into an existing booking platform

```mermaid
flowchart LR
  B[Booking platform] -- webhook: visit.booked --> A[Agent API]
  A --> Q[Queue]
  Q --> W[LangGraph worker]
  W <--> T[Telephony: Twilio or Exotel]
  W --> P[(PostgreSQL)]
  W --> M[(MongoDB)]
  W -- PATCH visit status --> B
  W --> H[Human dashboard]
```

**APIs:** `GET /visits?date=tomorrow`, `PATCH /visits/{id}` (status, slot), `GET /technicians/availability`, `POST /handoffs`.

**Webhooks:** `visit.booked`, `visit.changed` (from the platform); `call.completed`, `call.keypress` (from telephony; verify the signature).

**Tables:** customers (with do_not_call), visits, technicians, waiting_list, call_responses, final_schedule (unique technician and slot).

**Failure handling**
| Failure | Action |
|---|---|
| No answer | Retry twice, then human |
| Model timeout or bad JSON | Retry once, then human |
| Platform API down | Keep the update in the queue and retry with backoff |
| Same webhook twice | Ignore using the event id |
| Two bookings for one slot | Database constraint rejects the second |
| Safety risk | Human is alerted immediately |
