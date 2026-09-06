"""A mobile login signs the account owner out of the Coros phone app.

These tests exist because that consequence is invisible from the code: the
mobile endpoints look like ordinary auth, and the "refresh" path is a login in
everything but name.
"""

import pytest

import coros_api
from models import StoredAuth


@pytest.fixture(autouse=True)
def _no_optin(monkeypatch):
    monkeypatch.delenv("COROS_ALLOW_MOBILE_LOGIN", raising=False)


async def test_mobile_login_is_refused_by_default():
    with pytest.raises(coros_api.MobileLoginBlocked):
        await coros_api._mobile_login("a@b.com", "pw", "us")


async def test_refresh_is_also_refused_because_it_replays_a_login():
    auth = StoredAuth(
        access_token="t", user_id="1", region="us", timestamp=0,
        mobile_login_payload={"account": "x"},
    )
    with pytest.raises(coros_api.MobileLoginBlocked):
        await coros_api._refresh_mobile_token(auth)


async def test_refresh_without_a_payload_returns_false_before_the_guard():
    auth = StoredAuth(access_token="t", user_id="1", region="us", timestamp=0)
    assert await coros_api._refresh_mobile_token(auth) is False


@pytest.mark.parametrize("value", ["1", "true", "YES"])
def test_explicit_optin_is_honoured(monkeypatch, value):
    monkeypatch.setenv("COROS_ALLOW_MOBILE_LOGIN", value)
    coros_api._assert_mobile_login_allowed("test")  # does not raise


@pytest.mark.parametrize("value", ["", "0", "no", "maybe"])
def test_anything_other_than_a_clear_yes_still_refuses(monkeypatch, value):
    monkeypatch.setenv("COROS_ALLOW_MOBILE_LOGIN", value)
    with pytest.raises(coros_api.MobileLoginBlocked):
        coros_api._assert_mobile_login_allowed("test")


def test_region_resolution_never_sweeps():
    # Each attempt is another logout on the phone, so exactly one host.
    assert len(coros_api._mobile_region_candidates("us")) == 1
