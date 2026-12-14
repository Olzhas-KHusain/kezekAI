#!/bin/sh
set -eu

node_path=$(command -v node)
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
exec env -i "ORCHESTRATOR_DATABASE_URL=${ORCHESTRATOR_DATABASE_URL-}" "$node_path" "$project_dir/dist/src/cli.js" "$@"
