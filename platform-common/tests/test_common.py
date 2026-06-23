"""Tests for platform-common."""

import pytest

from platform_common.api.response import ApiResponse
from platform_common.auth.password import hash_password, verify_password
from platform_common.auth.rbac import has_permission, require_permission
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import ForbiddenError, NotFoundError
from platform_common.utils.helpers import calc_total_pages


def test_api_response_success():
    resp = ApiResponse.success(data={"ok": True}, trace_id="t-1")
    assert resp.code == 0
    assert resp.data == {"ok": True}
    assert resp.trace_id == "t-1"


def test_api_response_error():
    resp = ApiResponse.error(code=10001, message="fail")
    assert resp.code == 10001
    assert resp.message == "fail"


def test_password_hash_and_verify():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed)
    assert not verify_password("wrong", hashed)


def test_rbac_has_permission():
    perms = ["dataset:read", "training:write"]
    assert has_permission(perms, "dataset:read")
    assert not has_permission(perms, "admin:write")
    assert has_permission(["*"], "anything:write")


def test_rbac_require_permission_raises():
    with pytest.raises(ForbiddenError):
        require_permission(["dataset:read"], "admin:write")


def test_not_found_error():
    err = NotFoundError("missing")
    assert err.status_code == 404
    assert err.code == ErrorCode.NOT_FOUND


def test_calc_total_pages():
    assert calc_total_pages(0, 10) == 0
    assert calc_total_pages(25, 10) == 3
