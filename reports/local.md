# Результаты проверок

Локальный запуск. 13.12.2026, Python 3.12.13, Java 17.0.14.

Все 97 тестов прошли за 4,21 с.

Black проверил 18 файлов. Форматирование менять не пришлось. Ни у одного метода когнитивная сложность не превысила 7.

Flake8 и Pyrefly ошибок не нашли. Проверки Vulture и Bandit прошли и для исходников, и для тестов.

<details>
<summary>Команды и их вывод</summary>

````text
black --check --diff src tests vulture_whitelist.py
All done!
18 files would be left unchanged.

flake8 --extend-ignore=CCR001 src

flake8 --select=CCR001 --max-cognitive-complexity=7 src

pyrefly check
 INFO Checking project configured at `./pyrefly.toml`
 INFO 0 errors

vulture src vulture_whitelist.py

vulture tests vulture_whitelist.py

bandit -q -r src

bandit -q -r -c bandit-tests.yaml tests

pytest -q
........................................................................ [ 74%]
.........................                                                [100%]
97 passed in 4.21s

````

</details>
