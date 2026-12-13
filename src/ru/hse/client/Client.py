from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    def __init__(
        self,
        auth_source: str | IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ):
        if isinstance(auth_source, str):
            api = ApiClient(auth_source)
            self.account_manager = AccountManager(api, data_source or api)
        else:
            self.account_manager = AccountManager(auth_source, data_source)

    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    def _check_errors(self, start: int, *specific: int) -> None:
        expected = (
            OperationResponse.NULL_ARGUMENT,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.CONNECTION_ERROR,
            *specific,
        )
        for error in self.account_manager.get_exceptions()[start:]:
            if error.response.code in expected:
                raise error
            print(error)

    def register(self, login: str, password: str) -> Account | None:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._check_errors(size, OperationResponse.ALREADY_INITIATED)
        return account

    def login(self, login: str, password: str) -> Account | None:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._check_errors(
                size,
                OperationResponse.ALREADY_LOGGED,
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
            )
        return account

    def logout(self, account: Account | None) -> bool:
        size = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            self._check_errors(
                size, OperationResponse.NOT_LOGGED, OperationResponse.INCORRECT_SESSION
            )
        return result

    @staticmethod
    def _balance(response: OperationResponse) -> float:
        if response.code == OperationResponse.SUCCEED:
            return response.body
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._balance(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._balance(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._balance(account.deposit(amount))
