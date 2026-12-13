# ДЗ 6. Статический анализ и CI

В [разборе](ANALYSIS.md) описаны исправления. Отдельно можно посмотреть [результаты проверок](reports/local.md) и [настройки GitHub Actions](.github/workflows/static-analysis.yml).

Для запуска нужны Python 3.12 и Java 17. Команды выполняются из корня проекта.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Для запуска всех тестов достаточно `pytest -q`. Системные тесты сами запускают JAR из папки `server`. Они используют свободный порт и создают базу во временной папке. Чтобы подключить уже запущенный сервер, можно задать переменную `SERVER_URL`.

## Полная проверка

```bash
set -e
bash scripts/check.sh init
bash scripts/check.sh "1. Black" black --check --diff src tests vulture_whitelist.py
bash scripts/check.sh "2. Flake8" flake8 --extend-ignore=CCR001 src
bash scripts/check.sh "3. Когнитивная сложность" flake8 --select=CCR001 --max-cognitive-complexity=7 src
bash scripts/check.sh "4. Pyrefly" pyrefly check
bash scripts/check.sh "5.1. Vulture (src)" vulture src vulture_whitelist.py
bash scripts/check.sh "5.2. Vulture (tests)" vulture tests vulture_whitelist.py
bash scripts/check.sh "6.1. Bandit (src)" bandit -q -r src
bash scripts/check.sh "6.2. Bandit (tests)" bandit -q -r -c bandit-tests.yaml tests
bash scripts/check.sh "7. Pytest" pytest -q
```

Результат появится в `report.md`. На GitHub после `push` или `pull_request` тот же отчёт появится на странице запуска в Summary и в архиве `static-analysis-report`.
