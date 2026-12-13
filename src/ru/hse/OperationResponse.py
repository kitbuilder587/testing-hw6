from __future__ import annotations

import base64
from typing import Any, ClassVar

import javaobj


class OperationResponse:
    # Константы кодов
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: ClassVar[OperationResponse]
    CONNECTION_ERROR_RESPONSE: ClassVar[OperationResponse]

    def __init__(self, code: int, body: Any = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        return f"{self.code}|2|{_encode_number(self.body)}"

    @classmethod
    def from_string(cls, string: str) -> OperationResponse:
        try:
            parts = string.split("|", 2)
            code = int(parts[0])
            if code < 0:
                raise ValueError("Negative response code")
            if len(parts) == 1:
                return cls(code)
            _, mode, payload = parts
            if mode == "1":
                return cls(code, payload)
            if mode == "2":
                return cls(code, _decode_number(payload))
            if mode == "3":
                return cls(code, cls.from_string(payload))
        except (ValueError, RecursionError):
            return cls(cls.UNDEFINED_ERROR, string)
        return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is None:
            return message
        return f"{message}[{self.body}]"


class _JavaNumber(javaobj.JavaObject):
    value: int | float


def _encode_number(value: int | float) -> str:
    # Идентификаторы классов из потока ObjectOutputStream сервера.
    number = javaobj.JavaClass()
    number.name = "java.lang.Number"
    number.serialVersionUID = -8742448824652078965
    number.flags = 2

    descriptor = javaobj.JavaClass()
    descriptor.superclass = number
    descriptor.flags = 2
    descriptor.fields_names = ["value"]
    if isinstance(value, int):
        descriptor.name = "java.lang.Long"
        descriptor.serialVersionUID = 4290774380558885855
        descriptor.fields_types = ["J"]
    elif isinstance(value, float):
        descriptor.name = "java.lang.Double"
        descriptor.serialVersionUID = -9172774392245257468
        descriptor.fields_types = ["D"]
    else:
        raise TypeError("Expected a session number or balance")

    obj = _JavaNumber()
    obj.classdesc = descriptor
    obj.value = value
    return base64.b64encode(javaobj.dumps(obj)).decode("ascii")


def _decode_number(payload: str) -> int | float:
    data = base64.b64decode(payload, validate=True)
    try:
        obj = javaobj.loads(data)
    except Exception as exc:
        raise ValueError("Invalid Java object") from exc
    if hasattr(obj, "value") and type(obj.value) in (int, float):
        return obj.value
    raise ValueError("Expected a session number or balance")


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
