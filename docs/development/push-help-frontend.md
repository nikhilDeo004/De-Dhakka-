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
