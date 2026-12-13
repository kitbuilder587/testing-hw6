#!/usr/bin/env bash
set -euo pipefail

if [[ "$1" == init ]]; then
    : > report.md
    exit 0
fi

title=$1
shift
printf '%s\n' "$*" >> report.md
if "$@" 2>&1 | tee -a report.md; then
    printf '\n' >> report.md
    if [[ "$1" != pytest ]]; then
        exit 0
    fi
    status=0
else
    status=$?
fi

# Собираем отчёт после pytest или при первой ошибке.
log=$(mktemp)
trap 'rm -f "$log"' EXIT
cp report.md "$log"
{
    printf '# Результаты проверок\n\n'
    if [[ -n "${GITHUB_SHA:-}" ]]; then
        printf 'GitHub Actions, коммит %s. ' "${GITHUB_SHA:0:7}"
    else
        printf 'Локальный запуск. '
    fi
    printf '%s, %s, Java %s.\n\n' "$(date -u +%d.%m.%Y)" "$(python --version)" \
        "$(java -version 2>&1 | awk -F '"' 'NR==1 {print $2}')"

    if (( status != 0 )); then
        printf 'Шаг %s завершился с ошибкой %d.\n\n' "$title" "$status"
    else
        result=$(tail -n 2 "$log" | head -n 1)
        if [[ "$result" =~ ^([0-9]+)' passed in '([0-9.]+)s$ ]]; then
            printf 'Все %s тестов прошли за %s с.\n\n' "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]/./,}"
        else
            printf 'pytest завершился успешно.\n\n'
        fi
        files=$(awk '/files would be left unchanged/ {print $1}' "$log")
        if [[ -n "$files" ]]; then
            printf 'Black проверил %s файлов. Форматирование менять не пришлось. ' "$files"
        fi
        limit=$(sed -n 's/^flake8 .*--max-cognitive-complexity=\([0-9]*\).*/\1/p' "$log")
        if [[ -n "$limit" ]]; then
            printf 'Ни у одного метода когнитивная сложность не превысила %s.\n\n' "$limit"
        fi
        if grep -q '^bandit .*tests$' "$log"; then
            printf 'Flake8 и Pyrefly ошибок не нашли. Проверки Vulture и Bandit прошли и для исходников, и для тестов.\n\n'
        fi
    fi

    printf '<details>\n<summary>Команды и их вывод</summary>\n\n````text\n'
    awk '
        /^All done! / { $0 = "All done!" }
        /^Oh no! / { $0 = "Oh no!" }
        { if (i = index($0, ENVIRON["PWD"] "/"))
              $0 = substr($0, 1, i - 1) "." substr($0, i + length(ENVIRON["PWD"]))
          print }
    ' "$log"
    printf '````\n\n</details>\n'
} > report.md
exit "$status"
