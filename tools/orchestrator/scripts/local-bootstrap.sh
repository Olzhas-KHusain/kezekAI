#!/bin/sh
set -eu
export LC_ALL=C

runtime_password=${ORCHESTRATOR_RUNTIME_PASSWORD-}
test_password=${ORCHESTRATOR_TEST_RUNTIME_PASSWORD-}
unset ORCHESTRATOR_RUNTIME_PASSWORD ORCHESTRATOR_TEST_RUNTIME_PASSWORD

validate_password() {
    case "$1" in
        *[!0-9a-f]*) return 1 ;;
    esac
    [ "${#1}" -ge 32 ] && [ "${#1}" -le 128 ]
}

if ! validate_password "$runtime_password" || ! validate_password "$test_password" || [ "$runtime_password" = "$test_password" ]; then
    printf '%s\n' 'Provide two distinct lowercase hexadecimal runtime passwords of 32 to 128 characters.' >&2
    exit 2
fi

# Use no terminal so psql reads its password prompts from this pipe. SQL is read from the mounted file.
printf '%s\n' "$runtime_password" "$runtime_password" "$test_password" "$test_password" |
    docker compose exec -T postgres psql -X -w -U orchestrator_setup -d kezekai_orchestrator -f /stage1/local-bootstrap.psql

verify_login() {
    if ! PGPASSWORD="$1" docker compose exec -T -e PGPASSWORD postgres \
        psql -X -q -w -h postgres -U "$2" -d "$3" -c 'SELECT 1' >/dev/null; then
        printf '%s\n' 'Runtime login failed. Existing credentials are preserved; use the original password pair.' >&2
        return 1
    fi
}

verify_login "$runtime_password" orchestrator_runtime kezekai_orchestrator
verify_login "$test_password" orchestrator_test_runtime kezekai_orchestrator_test
