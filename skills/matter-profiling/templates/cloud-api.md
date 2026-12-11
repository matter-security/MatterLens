# Cloud APIs: <vendor>

## Client

How the app reaches the cloud: hosts, request builder (`class#method`),
authentication (tokens, cookies), signing and encryption of requests and
responses. Evidence for each.

## Endpoints

### `<METHOD> <path or RPC name>`

- **Purpose**:
- **Callers seen**: owner / guest (<role>) / removed guest; and when (user
  action, background on start, ...)
- **Request**: fields; mark those the caller chooses freely (node id, CSR,
  uid, home id, ...)
- **Response**: fields; credentials it contains (NOC, ICAC, RCAC, private
  keys, IPK, fabric id, node id, CATs), decoded
- **Role differences**: what each role gets, or how it is refused
- **Code**: `class#method` that builds the request
- **Evidence**: links; each fact labelled observed / code / inferred

## Open questions
