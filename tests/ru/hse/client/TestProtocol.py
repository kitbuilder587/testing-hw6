import secrets
from unittest.mock import Mock, create_autospec, patch

import pytest
import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client


@pytest.mark.parametrize(
    "value, wire",
    [
        (None, "0"),
        ("one|two", "0|1|one|two"),
        (
            0,
            "0|2|rO0ABXNyAA5qYXZhLmxhbmcuTG9uZzuL5JDMjyPfAgABSgAFdmFsdWV4cgAQ"
            "amF2YS5sYW5nLk51bWJlcoaslR0LlOCLAgAAeHAAAAAAAAAAAA==",
        ),
        (
            5.0,
            "0|2|rO0ABXNyABBqYXZhLmxhbmcuRG91YmxlgLPCSilr+wQCAAFEAAV2YWx1ZXhy"
            "ABBqYXZhLmxhbmcuTnVtYmVyhqyVHQuU4IsCAAB4cEAUAAAAAAAA",
        ),
    ],
)
def test_wire_format(value, wire):
    result = OperationResponse.from_string(wire)
    assert result.code == OperationResponse.SUCCEED
    assert type(result.body) is type(value)
    assert result.body == value
    assert result.to_result_string() == wire


def test_nested_response():
    result = OperationResponse.from_string("4|3|5|1|bad|reply")
    assert result.code == OperationResponse.INCORRECT_RESPONSE
    assert result.body.code == OperationResponse.UNDEFINED_ERROR
    assert result.body.body == "bad|reply"
    exc = OperationException(result)
    assert exc.to_result_string() == "4|3|5|1|bad|reply"
    assert "UNDEFINED ERROR[bad|reply]" in str(exc)


@pytest.mark.parametrize("wire", ["", "-1", "x", "0|", "0|9|x", "0|2|!", "0|2|AQ=="])
def test_invalid_response(wire):
    result = OperationResponse.from_string(wire)
    assert result.code == OperationResponse.UNDEFINED_ERROR
    assert result.body == wire


def test_zero_session():
    auth = create_autospec(IAuthorizationSource)
    data = create_autospec(IAccountDataSource)
    auth.register.return_value = OperationResponse(OperationResponse.SUCCEED, 0)
    auth.logout.return_value = OperationResponse(OperationResponse.SUCCEED)
    client = Client(auth, data)
    password = secrets.token_hex(12)
    account = client.register("user", password)
    auth.register.assert_called_once_with("user", f"encoded_{password}")
    assert account.active_session == 0
    assert client.logout(account)
    auth.logout.assert_called_once_with("user", 0)
    assert account.active_session is None
    with pytest.raises(OperationException) as exc:
        client.withdraw(account, 1.0)
    assert exc.value.response.code == OperationResponse.NOT_LOGGED
    data.withdraw.assert_not_called()


@pytest.mark.parametrize("session", [None, True, -1, "0", 1.5])
def test_bad_session_is_not_cached(session):
    auth = create_autospec(IAuthorizationSource)
    data = create_autospec(IAccountDataSource)
    auth.register.return_value = OperationResponse(OperationResponse.SUCCEED, session)
    manager = Client(auth, data).get_account_manager()
    assert manager.register("user", secrets.token_hex(12)) is None
    assert "user" not in manager.active_accounts
    error = manager.get_exceptions()[0].response
    assert error.code == OperationResponse.INCORRECT_RESPONSE
    assert error.body is auth.register.return_value


def test_api_deposit():
    with patch("requests.post") as post:
        post.return_value = Mock(text="0")
        result = ApiClient("https://example.org/").deposit("user", 0, balance=2.5)
    assert result.code == OperationResponse.SUCCEED
    post.assert_called_once_with(
        "https://example.org/account/deposit",
        json={"login": "user", "session": 0, "amount": 2.5},
        timeout=5,
    )
    post.return_value.raise_for_status.assert_called_once_with()


@pytest.mark.parametrize(
    "failure, code",
    [
        (requests.Timeout, OperationResponse.CONNECTION_ERROR),
        (requests.ConnectionError, OperationResponse.CONNECTION_ERROR),
        (requests.HTTPError, OperationResponse.UNDEFINED_ERROR),
    ],
)
def test_api_errors(failure, code):
    with patch("requests.post", side_effect=failure):
        result = ApiClient("https://example.org").withdraw("user", 1, 2.5)
    assert result.code == code


def test_ping_retries():
    with patch(
        "ru.hse.client.ApiClient.ping", return_value=Mock(is_alive=True)
    ) as ping:
        assert ApiClient("https://example.org").ping("localhost", retry_count=2)
    ping.assert_called_once_with("localhost", count=3, timeout=2, privileged=False)


def test_repeat_registration_does_not_replace_account():
    auth = create_autospec(IAuthorizationSource)
    data = create_autospec(IAccountDataSource)
    auth.register.return_value = OperationResponse(OperationResponse.SUCCEED, 42)
    client = Client(auth, data)
    password = secrets.token_hex(12)
    account = client.register("user", password)
    with pytest.raises(OperationException) as exc:
        client.register("user", password)
    assert exc.value.response.code == OperationResponse.ALREADY_INITIATED
    assert client.get_account_manager().active_accounts["user"] is account
    auth.register.assert_called_once()


def test_invalid_balance_response():
    auth = create_autospec(IAuthorizationSource)
    data = create_autospec(IAccountDataSource)
    auth.login.return_value = OperationResponse(OperationResponse.SUCCEED, 42)
    data.get_balance.return_value = OperationResponse(OperationResponse.SUCCEED, "100")
    account = Client(auth, data).login("user", secrets.token_hex(12))
    response = account.get_balance()
    assert response.code == OperationResponse.INCORRECT_RESPONSE
    assert response.body is data.get_balance.return_value
