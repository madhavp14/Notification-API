"""Automated tests for Notification API endpoints, business rules, and error cases."""

from fastapi.testclient import TestClient


USER_101_UNREAD_ID = "11111111-1111-4111-8111-111111111102"
USER_101_READ_ID = "11111111-1111-4111-8111-111111111101"


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_auth_missing_and_invalid_key(client: TestClient) -> None:
    missing = client.get("/api/v1/users/user_101/notifications")
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "UNAUTHORIZED"

    wrong = client.get(
        "/api/v1/users/user_101/notifications",
        headers={"X-API-Key": "wrong-key"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "UNAUTHORIZED"


def test_list_notifications_for_user(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/users/user_101/notifications", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == "user_101"
    assert body["total"] == 3
    assert body["unread_count"] == 2
    assert len(body["items"]) == 3
    # Every item must belong strictly to user_101
    assert all(item["user_id"] == "user_101" for item in body["items"])


def test_list_notifications_filters(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    unread_resp = client.get(
        "/api/v1/users/user_101/notifications?is_read=false",
        headers=auth_headers,
    )
    assert unread_resp.status_code == 200
    unread_body = unread_resp.json()
    assert unread_body["total"] == 2
    assert all(item["is_read"] is False for item in unread_body["items"])

    alert_resp = client.get(
        "/api/v1/users/user_101/notifications?type=alert",
        headers=auth_headers,
    )
    assert alert_resp.status_code == 200
    alert_body = alert_resp.json()
    assert alert_body["total"] == 1
    assert alert_body["items"][0]["id"] == USER_101_UNREAD_ID


def test_list_notifications_unknown_user_returns_empty(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/users/user_999/notifications", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["unread_count"] == 0
    assert body["items"] == []


def test_list_notifications_pagination_and_validation_boundaries(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    page = client.get(
        "/api/v1/users/user_101/notifications?limit=1&offset=1",
        headers=auth_headers,
    )
    assert page.status_code == 200
    assert len(page.json()["items"]) == 1
    assert page.json()["total"] == 3

    invalid_limit_zero = client.get(
        "/api/v1/users/user_101/notifications?limit=0",
        headers=auth_headers,
    )
    assert invalid_limit_zero.status_code == 422
    assert invalid_limit_zero.json()["error"]["code"] == "VALIDATION_ERROR"

    invalid_limit_high = client.get(
        "/api/v1/users/user_101/notifications?limit=101",
        headers=auth_headers,
    )
    assert invalid_limit_high.status_code == 422
    assert invalid_limit_high.json()["error"]["code"] == "VALIDATION_ERROR"

    invalid_user = client.get(
        "/api/v1/users/invalid@user!/notifications",
        headers=auth_headers,
    )
    assert invalid_user.status_code == 422
    assert invalid_user.json()["error"]["code"] == "VALIDATION_ERROR"


def test_mark_notification_read_and_idempotency(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    first = client.patch(
        f"/api/v1/users/user_101/notifications/{USER_101_UNREAD_ID}/read",
        headers=auth_headers,
    )
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["already_read"] is False
    assert first_body["notification"]["is_read"] is True
    assert first_body["notification"]["read_at"] is not None
    original_read_at = first_body["notification"]["read_at"]

    # Repeated request must be idempotent and preserve the original read_at timestamp
    second = client.patch(
        f"/api/v1/users/user_101/notifications/{USER_101_UNREAD_ID}/read",
        headers=auth_headers,
    )
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["already_read"] is True
    assert second_body["notification"]["is_read"] is True
    assert second_body["notification"]["read_at"] == original_read_at

    # Unread count should now be 1 (down from 2)
    listing = client.get("/api/v1/users/user_101/notifications", headers=auth_headers)
    assert listing.json()["unread_count"] == 1


def test_mark_notification_read_enforces_user_ownership(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    # user_102 attempts to mark user_101's notification as read
    cross_user = client.patch(
        f"/api/v1/users/user_102/notifications/{USER_101_UNREAD_ID}/read",
        headers=auth_headers,
    )
    assert cross_user.status_code == 404
    assert cross_user.json()["error"]["code"] == "NOTIFICATION_NOT_FOUND"

    # Confirm user_101's notification is still unread
    listing = client.get(
        "/api/v1/users/user_101/notifications?is_read=false",
        headers=auth_headers,
    )
    unread_ids = [item["id"] for item in listing.json()["items"]]
    assert USER_101_UNREAD_ID in unread_ids


def test_mark_nonexistent_notification_returns_404(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.patch(
        "/api/v1/users/user_101/notifications/99999999-9999-4999-8999-999999999999/read",
        headers=auth_headers,
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOTIFICATION_NOT_FOUND"


def test_mark_all_notifications_read(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    first = client.patch(
        "/api/v1/users/user_101/notifications/read-all",
        headers=auth_headers,
    )
    assert first.status_code == 200
    assert first.json()["updated_count"] == 2

    # Repeated call should report 0 updated
    second = client.patch(
        "/api/v1/users/user_101/notifications/read-all",
        headers=auth_headers,
    )
    assert second.status_code == 200
    assert second.json()["updated_count"] == 0

