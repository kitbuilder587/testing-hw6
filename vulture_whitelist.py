from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from unittest.mock import Mock

    from javaobj import JavaClass, JavaObject

    from ru.hse.client.Client import Client

    # Точка входа и доступ к менеджеру в тестах клиента.
    Client.get_account_manager

    # Эти поля читает javaobj.dumps при записи Long и Double.
    JavaClass.name
    JavaClass.flags
    JavaClass.serialVersionUID
    JavaClass.superclass
    JavaClass.fields_names
    JavaClass.fields_types
    JavaObject.classdesc

    # Mock читает последовательность ответов во время вызова.
    Mock.side_effect
