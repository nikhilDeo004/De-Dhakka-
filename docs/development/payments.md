# Payment and dispute workflow

## Pilot payment model
De Dhakka does not collect or custody money in this iteration. The rider pays the helper or garage directly using their UPI app. The rider submits the UPI transaction reference after the job is completed; the recipient confirms or disputes receipt in De Dhakka.

This is a two-party attestation only. The API does not connect to a bank, PSP, UPI switch or payment gateway and cannot independently verify a transfer, settlement, refund or chargeback.

## API
- `POST /api/v1/payments/push_help/{request_id}/submit` — completed job's rider records the UPI reference.
- `POST /api/v1/payments/garage_help/{request_id}/submit` — same for completed Garage Help.
- `POST /api/v1/payments/{payment_id}/confirm-receipt` — payee confirms receipt.
- `POST /api/v1/payments/{payment_id}/dispute` — either participant raises a dispute.
- `GET /api/v1/payments/mine` — participant payment history.
- `GET /api/v1/payments/admin/disputes` — admin dispute queue.
- `PATCH /api/v1/payments/admin/{payment_id}/resolve` — admin records a resolution.

## Statuses
- `awaiting_confirmation`: rider marked the transfer as sent.
- `paid`: recipient confirmed receipt, or an admin resolved the dispute as paid.
- `disputed`: a participant contested payment.
- `unpaid`: admin resolved the dispute as unpaid.
- `dismissed`: admin dismissed the dispute.

## Safeguards and limitations
- Only the rider can submit a payment for their own completed job.
- Only the recipient can confirm receipt.
- Only the job participants can open a dispute.
- Only admins can view the dispute queue and resolve disputes.
- Admin resolutions are written to the existing admin audit log.
- One payment record is allowed per service type and request.
- This flow does not verify UPI reference authenticity, fetch bank statements, issue refunds or determine legal liability. Evidence upload and a formal appeal workflow remain future work.
