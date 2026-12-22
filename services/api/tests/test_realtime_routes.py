from app.modules.realtime.router import router


def test_push_help_websocket_route_is_registered():
    assert any(route.path == "/ws/push-help/requests/{request_id}" for route in router.routes)


def test_garage_help_websocket_route_is_registered():
    assert any(route.path == "/ws/garage-help/requests/{request_id}" for route in router.routes)
