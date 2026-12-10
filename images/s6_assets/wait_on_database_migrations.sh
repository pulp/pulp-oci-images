#!/bin/bash

FILE=/database/migrated
if test -f "$FILE"; then
    echo "Already migrated!"
    exit 0
fi

PULP_CONTENT_ORIGIN="${PULP_CONTENT_ORIGIN:-localhost}" /usr/bin/wait_on_database_migrations.py
exit_code=$?
if [ $exit_code -eq 0 ]; then
    touch "$FILE"
    cat /database/status
    exit 0
else
    echo "Database not migrated in time, exiting"
    exit "$exit_code"
fi
