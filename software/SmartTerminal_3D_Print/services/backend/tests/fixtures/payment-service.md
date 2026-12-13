# Payment service

A payment service is the software behind a kiosk, a vending box or a pay-per-use machine. It identifies a member, asks easyVerwaltung for a short-lived payment authorization, and then charges the member's prepaid balance.

easyVerwaltung makes every decision: who the user is, whether the account is active, whether the balance covers the amount. A charge that would take the balance below its minimum is denied as `INSUFFICIENT_BALANCE`: the minimum is 0, or the configured minus limit while negative balances are allowed and the member has not switched them off. The payment service releases goods or machine time only after the backend confirms the charge.

Payment always takes two steps:

1. **Authorize.** `POST /api/service/payment/authorize` resolves the user and returns a `paymentAuthorizationId`. The authorization is valid for 300 seconds and can be used for one charge.
2. **Charge.** `POST /api/service/payment/charge` debits the amount against that authorization. The request needs an `Idempotency-Key`.

An unused authorization can be cancelled with `POST /api/service/payment/cancel-authorization`.

## Authorization modes

| Mode | The user is resolved from | Request needs |
| --- | --- | --- |
| `machine_session` | The active heartbeat session of the machine service this payment service references | Nothing beyond `serviceId` and `mode` |
| `rfid` | An RFID card | `rfid` |
| `rfid_pin` | An RFID card plus the user's PIN | `rfid`, `pin` or `pinEnvelope` |
| `email` | The e-mail address of exactly one active member, no secret. Only while the service's e-mail switch is on | `email` |

`email` fits a service without a card terminal, such as a web shop or a rental system taking a deposit. An address is not a secret, so an administrator allows it per service and it is off by default.

`machine_session` fits a payment terminal attached to a machine: whoever is currently logged in at the laser cutter pays for its use. The machine itself runs a [machine service](machine-service.md) in heartbeat mode. A heartbeat session counts as active only until its `sessionTimeoutSeconds` have passed since the last accepted heartbeat, even before a later heartbeat ends it.

## Before you start

An administrator registers the terminal in easyVerwaltung (see [Services](../guides/services.md)):

1. Create a service of type **Payment**. For `machine_session` mode, pick the **Referenced machine service** it resolves users from. For `email` mode, switch on **May identify members by e-mail**. To block credit as a deposit, switch on **May block credit**.
2. Activate the service.
3. Issue a token. The full token secret is shown once, when it is issued or rotated. Store it in the terminal's secret store.

The terminal needs the base URL (for example `https://verwaltung.example.com`), its service ID (for example `svc_inst_003`) and the token. Charges are in euro (`EUR`). Amounts are integer cents.

## Authentication

Every request carries the token:

```http
X-Service-Token: <service-token>
Content-Type: application/json
Accept: application/json
```

Every request body contains `serviceId` (the metadata endpoint takes it as a query parameter), and it must belong to the token. Unlike the machine endpoints, the payment endpoints reject trust problems with an HTTP error:

| Status | `code` | Cause |
| --- | --- | --- |
| `401` | `authentication_required` | `X-Service-Token` missing or blank. |
| `401` | `service_token_invalid` | Unknown token. |
| `401` | `service_token_revoked` | Revoked token. |
| `403` | `service_id_mismatch` | `serviceId` does not belong to the token. |
| `403` | `service_inactive` | The service is not active, or the token points to no usable service. |
| `403` | `service_type_mismatch` | The service is not of type Payment. |

`POST /api/service/health` works for payment services exactly as described for the [machine service](machine-service.md#health-check). Use it at startup.

**Correlation ids.** Every response carries an `X-Correlation-Id` header. Send your own `X-Correlation-Id` (1–80 visible ASCII characters) to tie the authorize and charge requests of one purchase together in the backend logs. Log the id with every failure.

## Flows

![Machine-session mode: authorize against the active machine session, then charge](../assets/diagrams/payment-service-machine-session.svg)

**Machine-session mode**

1. Call authorize with `mode: "machine_session"`. Poll this call while waiting for a user if you like: `status: "no_user"` is a normal answer.
2. On `authorized: true`, show the user and balance, collect the purchase, then charge.
3. At charge time the backend checks again that the same user's machine session is still active.

![RFID mode: authorize with card (and PIN), then charge or cancel](../assets/diagrams/payment-service-rfid.svg)

**RFID and RFID + PIN mode**

1. Read the card (and the PIN).
2. Call authorize with `mode: "rfid"` or `"rfid_pin"`.
3. On `authorized: true`, charge. If the user walks away, cancel the authorization.

**E-mail mode**

1. Collect the member's e-mail address.
2. Call authorize with `mode: "email"` and `email`. Case and surrounding whitespace do not matter.
3. On `authorized: true`, charge. Switching the service's e-mail switch off stops charges of authorizations already issued.

In every mode, keep the `paymentAuthorizationId` in memory only and clear it after a charge, a cancellation, a denial or an error.

## Endpoints

| Endpoint | Headers | Purpose |
| --- | --- | --- |
| `POST /api/service/health` | `X-Service-Token` | Presence check |
| `GET /api/service/metadata` | `X-Service-Token` | Read the service's own name, the sections, the referenced machine services and the accounts and cost centers |
| `POST /api/service/payment/authorize` | `X-Service-Token` | Resolve the user, create an authorization |
| `POST /api/service/payment/charge` | `X-Service-Token`, `Idempotency-Key` | Debit the balance |
| `POST /api/service/payment/cancel-authorization` | `X-Service-Token` | Cancel an unused authorization |
| `POST /api/service/payment/hold` | `X-Service-Token`, `Idempotency-Key` | Block part of a member's credit as a deposit |
| `POST /api/service/payment/release-hold` | `X-Service-Token`, `Idempotency-Key` | Give a deposit hold's credit back |
| `POST /api/service/payment/claim-hold` | `X-Service-Token`, `Idempotency-Key` | Charge a deposit hold, whole or in part |

The schemas are in the [HTTP API reference](../reference/api.md).

### Authorize

```json
{ "serviceId": "svc_inst_004", "mode": "rfid_pin", "rfid": "04AABBCCDD11", "pin": "1234" }
```

A deployment that protects PINs in transit takes `pinEnvelope` instead of `pin`, built as described in [Service PIN](service-pin.md).

Authorized:

```json
{
  "authorized": true,
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "mode": "rfid_pin",
  "paymentAuthorizationId": "pa_17",
  "expiresInSeconds": 300,
  "expiresAt": "2026-05-04T18:26:07Z",
  "user": {
    "member_id": "mem_123",
    "user_id": "usr_ev_123",
    "display_name": "Erika Example",
    "first_name": "Erika",
    "last_name": "Example"
  },
  "balance": { "amount": 8750, "currency": "EUR" }
}
```

`user` and `balance` are for the display only. The backend checks the balance again during the charge.

Not authorized (HTTP `200`):

```json
{
  "authorized": false,
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "status": "denied",
  "reason": "PIN_INVALID"
}
```

| `status` | `reason` | Meaning |
| --- | --- | --- |
| `no_user` | `NO_ACTIVE_USER` | `machine_session`: nobody is logged in at the referenced machine. Neutral, not an error. |
| `denied` | `MACHINE_SERVICE_NOT_FOUND` | The referenced machine service does not exist. |
| `denied` | `MACHINE_SERVICE_HEARTBEAT_REQUIRED` | The referenced service is not a Machine access service. |
| `denied` | `MACHINE_SERVICE_INACTIVE` | The referenced machine service is not active. |
| `denied` | `RFID_NOT_FOUND` | Unknown card. |
| `denied` | `RFID_INACTIVE` | The card is inactive, or the expiry date of the card or of its holder has passed. |
| `denied` | `USER_NOT_FOUND` | The card or session points to no known user. In `email` mode, no active member carries the address, only inactive members do, or several active members share it. |
| `denied` | `USER_INACTIVE` | The member's account is not active. |
| `denied` | `ACCESS_PROFILE_NOT_ALLOWED` | The card or the machine session belongs to an access profile, which cannot pay. |
| `denied` | `PIN_NOT_CONFIGURED` | `rfid_pin`: the user has no PIN. They can set one on their account page. |
| `denied` | `PIN_INVALID` | `rfid_pin`: wrong PIN. |
| `denied` | `CREDENTIAL_LOCKED` | `rfid_pin`: the card is locked for 15 minutes after 5 wrong PINs in a row (counted together with card sign-in in the app); a correct PIN is refused until the lock expires. `rfid` mode is unaffected. |

### Charge

```http
POST /api/service/payment/charge
X-Service-Token: <service-token>
Idempotency-Key: 7f5d0c72-8e68-4f30-9c14-6de7a80fa4f2
```

```json
{
  "serviceId": "svc_inst_004",
  "paymentAuthorizationId": "pa_17",
  "amount": 1250,
  "currency": "EUR",
  "items": [
    {
      "name": "M6 screws",
      "description": "Box of 100",
      "quantity": 1,
      "unitPrice": 1000,
      "totalPrice": 1000,
      "accountNumber": "4100",
      "costCenterNumber": "200"
    },
    { "name": "Bag", "quantity": 1, "unitPrice": 250, "totalPrice": 250 }
  ]
}
```

Rules the backend enforces:

- `amount` is required: a positive integer in cents.
- `currency` is `EUR`.
- `items` is a non-empty array. Every entry needs `name`, `quantity` (at least 1), `unitPrice` and `totalPrice` (both at least 0, in cents). `description` is optional.
- `accountNumber` and `costCenterNumber` are optional on each charge item: the number of the general-ledger account and of the cost center it is booked against. A number is a non-blank string matched exactly, including case. A number left out, or `null`, takes the global default account or cost center of finance, decided per field, so a charge item may name only one of them. A blank or non-string value is `items_invalid`.
- A number that names no account or cost center, or a retired one, is refused, and so is a retired default. A field with neither a number nor a default is refused as well. Nothing is debited or stored in either case, and the same `Idempotency-Key` works once the number or the default is fixed.
- Every `totalPrice` equals `quantity × unitPrice`, and `amount` equals the sum of all `totalPrice` values.
- The authorization belongs to this service, is unused, not cancelled and not expired.
- The member is still active. In RFID modes the card is still active. In `email` mode the service's e-mail switch is still on. In `machine_session` mode the same user's machine session is still active.

Paid:

```json
{
  "paid": true,
  "paymentId": "pay_88",
  "paymentAuthorizationId": "pa_17",
  "amount": 1250,
  "currency": "EUR",
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "remainingBalance": { "amount": 7500, "currency": "EUR" },
  "chargedAt": "2026-05-04T18:22:31Z"
}
```

The authorization is now consumed. Release the goods.

Insufficient balance, meaning the charge would leave the balance below its minimum (HTTP `200`). Nothing is debited, and the authorization stays unused until it expires or is cancelled:

```json
{
  "paid": false,
  "paymentAuthorizationId": "pa_17",
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "reason": "INSUFFICIENT_BALANCE",
  "balance": { "amount": 800, "currency": "EUR" }
}
```

### Idempotency

Generate one `Idempotency-Key` (a UUID works) per intended charge, hold, release or claim, and reuse it for every retry of that request.

- The same key with the same request body returns the stored result. No second debit, hold, release or claim happens, and this includes stored denials.
- The same key with a different body returns `409 idempotency_payload_mismatch`.
- Keys are scoped to the payment service and to the endpoint: a charge and a hold may use the same key value.

This makes retries after a timeout safe: if you are unsure whether a charge, hold, release or claim went through, resend the identical request with the same key.

### Cancel

```json
{ "serviceId": "svc_inst_004", "paymentAuthorizationId": "pa_17", "reason": "USER_CANCELLED" }
```

`reason` is required free text and is written to the backend log. The response is `{"cancelled": true, ...}`. Cancelling an already cancelled authorization succeeds again. Cancelling a charged or expired authorization returns `409` (`payment_authorization_consumed` or `payment_authorization_expired`). A cancellation never reverses a payment.

### Hold

A hold blocks part of a member's credit, for example as a deposit for a rental, until the service releases or claims it. It needs the service's **May block credit** switch; without it the hold, release and claim endpoints answer `403 deposit_hold_not_allowed` and store nothing. The switch is read on every call, so switching it off also stops replays of earlier answers.

```http
POST /api/service/payment/hold
X-Service-Token: <service-token>
Idempotency-Key: 0b9c9a1e-6c4d-4d6b-8a52-6a0b5e1d3f27
```

```json
{
  "serviceId": "svc_inst_004",
  "paymentAuthorizationId": "pa_17",
  "amount": 2000,
  "currency": "EUR",
  "reference": "Deposit for the drill, order 311"
}
```

The member is the one behind a `paymentAuthorizationId` from authorize, in any mode. A hold does not consume the authorization, so it can still be charged or cancelled. A charged authorization is refused, and the checks a charge makes on the member, the card, the machine session and the e-mail switch apply. `amount` is a positive integer in cents, `currency` is `EUR` and `reference` is required free text of at most 240 characters.

Held:

```json
{
  "held": true,
  "holdId": "fdh_000012",
  "paymentAuthorizationId": "pa_17",
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "amount": 2000,
  "currency": "EUR",
  "reference": "Deposit for the drill, order 311",
  "createdAt": "2026-05-04T18:22:31Z"
}
```

The blocked amount no longer counts as the member's balance: every later charge, payout and balance display sees the credit without it. Keep the `holdId` to release or claim the hold. A hold may take the balance down to the same minimum as a charge (see the introduction) and is denied as `INSUFFICIENT_BALANCE` past it.

Credit too low (HTTP `200`). Nothing is blocked:

```json
{
  "held": false,
  "paymentAuthorizationId": "pa_17",
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "reason": "INSUFFICIENT_BALANCE",
  "balance": { "amount": 800, "currency": "EUR" }
}
```

### Release hold

```json
{ "serviceId": "svc_inst_004", "holdId": "fdh_000012" }
```

The response is `{"released": true, "holdId": ..., "serviceId": ..., "serviceName": ..., "amount": ..., "currency": ..., "releasedAt": ...}` and the credit is available again. A service releases only holds it created: an unknown hold, another service's hold and an administrator's hold answer `404 deposit_hold_not_found`. Releasing an already released hold, also with a new `Idempotency-Key`, succeeds again with the stored `releasedAt` and books nothing. A claimed hold cannot be released and answers `409 finance_hold_not_active`.

### Claim hold

A claim keeps the blocked money, for example when a rented item comes back damaged. It turns the hold into a regular charge.

```
POST /api/service/payment/claim-hold
X-Service-Token: <service-token>
Idempotency-Key: 5a2f7c90-1d3e-4b8a-9f61-c0d4e8b72a15
```

```json
{
  "serviceId": "svc_inst_004",
  "holdId": "fdh_000012",
  "amount": 1500,
  "accountNumber": "4000",
  "costCenterNumber": "100",
  "reason": "Drill returned without charger, order 311"
}
```

Only `serviceId` and `holdId` are required.

- `amount` is a positive integer in cents, at most the held amount. Without it the whole hold is claimed. The rest of a partly claimed hold is available to the member again.
- `accountNumber` and `costCenterNumber` book the charge as for a charge item; a missing one means the finance default.
- `reason`, at most 240 characters, is the description of the charge. Without it the hold's `reference` is used.

Claimed:

```json
{
  "claimed": true,
  "holdId": "fdh_000012",
  "paymentId": "ftx_000087",
  "serviceId": "svc_inst_004",
  "serviceName": "Screw shop",
  "amount": 1500,
  "currency": "EUR",
  "claimedAt": "2026-05-09T10:02:11Z"
}
```

`paymentId` identifies the charge and `amount` is the claimed amount. The claim needs no `paymentAuthorizationId`, and the balance minimum cannot deny it: it never takes the balance below where the hold left it. A hold can be claimed once.

Refusals book nothing:

- An unknown hold, another service's hold and an administrator's hold answer `404 deposit_hold_not_found`.
- A released or already claimed hold answers `409 finance_hold_not_active`; `error.details.status` says which.
- An `amount` of zero or less, or above the held amount, answers `400 finance_hold_claim_amount_invalid`.
- An unknown or retired number answers `400 general_ledger_account_invalid` or `cost_center_invalid`, and a field with neither a number nor a default answers `400 accounting_assignment_missing`. The claim books one charge item, so `error.details.fields` names it `items.0.accountNumber` or `items.0.costCenterNumber`.
- A blank `accountNumber` or `costCenterNumber`, a `reason` that is too long or a field of the wrong type answers `400 invalid_request_body`.

### Metadata

`GET /api/service/metadata?serviceId=svc_inst_002` returns what a terminal needs to label itself and its offer. It is read-only and needs no `Idempotency-Key`:

```json
{
  "service": { "serviceId": "svc_inst_002", "name": "Shop Holz", "serviceTypeId": "svc_type_payment" },
  "sections": [
    { "sectionId": "sec_006", "name": "Holzwerkstatt", "description": "Woodworking shop", "pictogram": "wood", "status": "active" }
  ],
  "machineServices": [
    { "serviceId": "svc_inst_001", "name": "FKS", "status": "active" }
  ],
  "accounting": {
    "generalLedgerAccounts": [
      { "number": "4000", "name": "Revenue" },
      { "number": "4100", "name": "Material sales" }
    ],
    "costCenters": [
      { "number": "100", "name": "General", "sectionId": null },
      { "number": "200", "name": "Woodworking", "sectionId": "sec_006" }
    ],
    "defaults": { "generalLedgerAccountNumber": "4000", "costCenterNumber": "100" }
  }
}
```

- `service` is the calling service itself. Show its `name` on the display.
- `sections` lists the makerspace sections with `pictogram` (or `null`). It contains no section leaders or other personal data. Only active sections are returned; add `includeRetired=true` to also get retired ones.
- `machineServices` lists the machine services this payment service references, with their current `status`. Today that is at most the one **Referenced machine service**; the list is empty when none is set.
- `accounting` lists the active general-ledger accounts and cost centers by `number` and `name`, ordered by number; a cost center carries the `sectionId` it belongs to (or `null`). Retired entries are left out. `defaults` holds the numbers of the global default account and cost center, or `null` when finance has none. Use it to pick `accountNumber` and `costCenterNumber` per charge item: a field left out of a charge item is booked against the default, so with a `null` default that field must be sent. `accounting` is `null` when the deployment runs without the finance module.

`serviceId` is a required query parameter; without it the call returns `400 invalid_query_parameter`. Trust problems return the same `401`/`403` errors as the payment endpoints (except `service_type_mismatch`: machine services may call it too), so a `200` also confirms that the token and service are usable.

## Error handling

A non-2xx status uses the standard error envelope (`error.code`, `error.category`, `error.message`, `error.correlationId`, `error.details`). Besides the trust errors listed under [Authentication](#authentication):

| Status | `code` | Cause |
| --- | --- | --- |
| `400` | `invalid_request_body` | A required field is missing or has the wrong type, or `pin` is present but empty (`error.details.fields.pin` is `invalid`). |
| `400` | `payment_authorization_mode_invalid` | `mode` is not one of the four modes. |
| `400` | `rfid_required` / `pin_required` | The mode needs `rfid` or `pin`. |
| `400` | `email_required` | `email` mode, but `email` is missing or blank. |
| `400` | `machine_service_required` | `machine_session` mode, but the service has no referenced machine service. |
| `400` | `amount_invalid`, `currency_invalid`, `items_invalid` | Malformed charge or hold payload (`items_invalid` applies to charges only). |
| `400` | `general_ledger_account_invalid`, `cost_center_invalid` | The `accountNumber` or `costCenterNumber` of a charge item or of a claim, or the default used for it, names an unknown or retired entry. `error.details.fields["items.<n>.accountNumber"]` (or `costCenterNumber`) is `unknown` or `retired`. |
| `400` | `accounting_assignment_missing` | A charge item, or a claim, has no number for a field and finance has no default for it. `error.details.fields["items.<n>.accountNumber"]` (or `costCenterNumber`) is `required`. |
| `400` | `item_total_mismatch`, `amount_total_mismatch` | Totals do not add up. |
| `400` | `finance_hold_claim_amount_invalid` | A claim's `amount` is zero or less, or above the held amount. |
| `400` | `idempotency_key_missing` | No `Idempotency-Key` header on a charge, hold, release or claim. |
| `403` | `email_authorization_not_allowed` | Authorize with mode `email`, but the service's e-mail switch is off. Nothing is stored. |
| `403` | `deposit_hold_not_allowed` | Hold, release or claim, but the service's **May block credit** switch is off. Nothing is stored. |
| `404` | `payment_authorization_not_found` | Unknown authorization id. |
| `404` | `deposit_hold_not_found` | Release or claim of an unknown hold, or of one another service or an administrator created. |
| `409` | `payment_authorization_service_mismatch` | The authorization belongs to another payment service. |
| `409` | `payment_authorization_expired` | Older than 300 seconds. Authorize again. |
| `409` | `payment_authorization_consumed` | Already charged. Also the answer of a hold on it. |
| `409` | `payment_authorization_cancelled` | Cancelled. |
| `409` | `email_authorization_not_allowed` | Charge of an `email` authorization after the service's e-mail switch was turned off. Nothing is booked. |
| `409` | `payment_authorization_user_mismatch` | The card or machine session no longer matches the authorized user. |
| `409` | `machine_session_not_active` | The machine session behind a `machine_session` authorization has ended or passed its heartbeat timeout. |
| `409` | `idempotency_payload_mismatch` | The key was reused with a different body. |
| `409` | `finance_hold_not_active` | Claim of a released or claimed hold, or release of a claimed one. |
| `500` | `backend_operation_failed` | A stored charge, hold, release or claim result could not be replayed. |
| `500` | `internal_server_error` | Unexpected failure. This body has no `correlationId`, so use the response header. |

Rules for the terminal:

- **Release only after `paid: true`.** A non-2xx response, a timeout or `paid: false` releases nothing.
- **Retry charges only with the same `Idempotency-Key`.**
- **Never decide locally.** Don't use a cached balance or user to decide anything.
- **Keep secrets out of logs.** Never log the token, raw card values, PINs or PIN envelopes. Log the correlation id, `serviceId`, `paymentAuthorizationId` and `reason` or `error.code`.

## Examples

Authorize by card:

```bash
curl -sS -X POST https://verwaltung.example.com/api/service/payment/authorize \
  -H "X-Service-Token: $SERVICE_TOKEN" \
  -H "X-Correlation-Id: kiosk-01-sale-311" \
  -H "Content-Type: application/json" \
  -d '{"serviceId": "svc_inst_004", "mode": "rfid", "rfid": "04AABBCCDD11"}'
```

Charge:

```bash
curl -sS -X POST https://verwaltung.example.com/api/service/payment/charge \
  -H "X-Service-Token: $SERVICE_TOKEN" \
  -H "X-Correlation-Id: kiosk-01-sale-311" \
  -H "Idempotency-Key: 7f5d0c72-8e68-4f30-9c14-6de7a80fa4f2" \
  -H "Content-Type: application/json" \
  -d '{"serviceId": "svc_inst_004", "paymentAuthorizationId": "pa_17", "amount": 250, "currency": "EUR",
       "items": [{"name": "M6 screws", "quantity": 2, "unitPrice": 125, "totalPrice": 250}]}'
```

Cancel:

```bash
curl -sS -X POST https://verwaltung.example.com/api/service/payment/cancel-authorization \
  -H "X-Service-Token: $SERVICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"serviceId": "svc_inst_004", "paymentAuthorizationId": "pa_17", "reason": "USER_CANCELLED"}'
```

### Runnable simulator

[`tools/simulate_payment_service_demo.py`](https://github.com/FREILab/easyVerwaltung/blob/main/tools/simulate_payment_service_demo.py) runs the full flow against a local backend with demo data and prints every request and response. It reads `.env` and derives the demo service tokens from `STANDARD_TOKEN`. The flow:

1. Health checks for the demo laser cutter, its payment service and an RFID payment service.
2. A heartbeat login at the laser cutter.
3. A `machine_session` authorization and charge, including an idempotent replay and a second charge on the consumed authorization.
4. An authorize-then-cancel round.
5. An `rfid` authorization and charge.

The simulator's items carry no numbers, so every charge is booked against the global default account and cost center. The demo seed group `finance_accounting` sets them; without it the charges are refused with `accounting_assignment_missing`.

Options: `--base-url`, `--timeout-seconds`, `--no-color`.
