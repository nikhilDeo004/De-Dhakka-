# Push Help frontend

The signed-in member view includes the first Push Help web experience.

## Rider flow
- Describe the breakdown, enter a landmark/location label and optional destination.
- Browser geolocation supplies the request coordinates after the rider submits.
- Set an offered fare (minimum ₹50).
- Refresh the request to check its current state; cancel while the backend permits it.

## Helper flow
- Enable helper mode with licence, vehicle and (if not already saved) UPI details.
- Share current browser location to list matching open requests.
- Accept a request, then mark arrived, in progress and completed.

## Current limitations
- The browser geolocation permission is required for request creation and helper matching.
- Location is shared on explicit actions; there is no background or continuous tracking.
- While the screen is open, rider and assigned-helper status refresh about every 10 seconds; the nearby helper list refreshes about every 15 seconds. This is polling, not WebSocket-based real-time delivery. Push notifications are not implemented.
- The helper dashboard keeps its accepted task in component state; refreshing the page loses that local task view, although the server-side assignment remains.
- Licence fields are collected but are not independently verified. UPI payment is arranged directly and is not collected or confirmed by the API.
- The OTP development adapter and browser session storage are not production-ready authentication infrastructure.

## Live helper location (foreground-only)
- After accepting a Push Help request, the helper can explicitly start or stop live location sharing.
- While the accepted/arrived task is open in the browser, the page watches foreground geolocation and sends a location update at most every 10 seconds.
- The API accepts these updates only from the assigned helper and only while the request is accepted or arrived.
- The authenticated request WebSocket exposes a helper location only to the rider/helper participants and only when the last update is no older than 2 minutes.
- The rider can open a Google Maps directions link from the helper's latest position to the original request location.
- Sharing stops when the helper turns it off, the task advances beyond the travel stage, or the page closes. There is no background tracking, no location sharing before opt-in, and no guaranteed route/ETA.
- The live location endpoint uses the existing user location columns; it does not create a permanent location history.
