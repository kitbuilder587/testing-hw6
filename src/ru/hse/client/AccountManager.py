from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ):
        self.exceptions_list: list[OperationException] = []
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if hasattr(self, "server_auth_data"):
            raise OperationException(
                OperationResponse(OperationResponse.ALREADY_INITIATED)
            )
        if auth_source is None or data_source is None:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(login, password, registering=True)

    def login(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(login, password, registering=False)

    def _authenticate(
        self, login: str | None, password: str | None, *, registering: bool
    ) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self._record_error(OperationResponse(OperationResponse.NULL_ARGUMENT))
            return None

        with self.accounts_lock:
            active = self.active_accounts.get(login)
            if active is not None:
                self._record_error(self._duplicate(active, registering))
                return None
            request = self.call_register if registering else self.call_login
            response = request(login, encoded)
            if response.code != OperationResponse.SUCCEED:
                self._record_error(response)
                return None
            account: Account = response.body
            self.active_accounts[login] = account
            return account

    @staticmethod
    def _duplicate(account: Account, registering: bool) -> OperationResponse:
        if registering:
            return OperationResponse(OperationResponse.ALREADY_INITIATED)
        return OperationResponse(
            OperationResponse.ALREADY_LOGGED, account.active_session
        )

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self.server_auth_data.register(login, password)
        return self._session_response(
            login, response, {OperationResponse.ALREADY_INITIATED}
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self.server_auth_data.login(login, password)
        return self._session_response(
            login,
            response,
            {
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            },
        )

    def _session_response(
        self, login: str, response: OperationResponse, allowed_errors: set[int]
    ) -> OperationResponse:
        if response.code in allowed_errors or response.code in (
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
        ):
            return response
        session = response.body
        if (
            response.code != OperationResponse.SUCCEED
            or type(session) is not int
            or session < 0
        ):
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.server_auth_data.logout(account.get_login(), session)
        if response.code in (
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self._record_error(OperationResponse(OperationResponse.NULL_ARGUMENT))
            return False
        with self.accounts_lock:
            active = self.active_accounts.get(account.get_login())
            if active is None:
                self._record_error(OperationResponse.NOT_LOGGED_RESPONSE)
                return False
            response = self.call_logout(active)
            if response.code != OperationResponse.SUCCEED:
                self._record_error(response)
                return False
            del self.active_accounts[account.get_login()]
            active.active_session = None
            return True

    def _record_error(self, response: OperationResponse) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(OperationException(response))

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return self.exceptions_list.copy()
