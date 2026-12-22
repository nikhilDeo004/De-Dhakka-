# Garage Help backend

Garage Help connects a rider to a selected, admin-verified garage. The garage sends a quote; the rider must approve it before the garage can mark work as started.

## Garage discovery

- `GET /api/v1/garage-help/nearby?latitude=18.52&longitude=73.85&vehicle_type=motorbike&service=puncture`
- Returns only verified garages with saved coordinates, matching vehicle type and service, and within their configured service radius.
- Results are sorted by straight-line distance. This is not road distance or an ETA.

Garage registration accepts optional `latitude` and `longitude` (both or neither) and `service_radius_m` (500–30,000 m). Garages without coordinates cannot appear in discovery or receive a new Garage Help request. Admin verification remains required.

## Rider flow

1. `POST /api/v1/garage-help/requests` selects one garage and submits issue, service, vehicle and rider location.
2. `GET /api/v1/garage-help/requests/{request_id}` polls the request and quote.
3. `PATCH /api/v1/garage-help/requests/{request_id}/decision` with `approve` or `decline`.
4. `POST /api/v1/garage-help/requests/{request_id}/cancel` can cancel a request before work starts.

## Garage flow

1. `GET /api/v1/garage-help/requests/incoming` lists new requests for the verified garage.
2. `PATCH /api/v1/garage-help/requests/{request_id}/quote` submits an INR quote and optional note.
3. After rider approval, `PATCH /api/v1/garage-help/requests/{request_id}/status` advances the job to `in_progress`, then `completed`.

## Status lifecycle

`requested → quoted → approved → in_progress → completed`

A rider can decline a quote or cancel a request before work starts; both mark it `cancelled`. A rider can have only one active Garage Help request at a time.

## Current limitations

- Discovery uses an in-process Haversine scan of verified garages; no PostGIS index, pagination, road routing or ETA.
- The rider selects one garage; broadcast/multi-garage bidding is not implemented.
- Garage coordinates are self-reported during registration and are not independently validated.
- Quotes are stored as garage estimates only. Payment, invoice, tax, refunds, dispute handling, notifications, live tracking, service evidence and ratings are not implemented.
- Admin verification status is a workflow gate, not proof of licensing or business legitimacy.
