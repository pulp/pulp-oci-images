#!/bin/bash

exec /usr/bin/wait_on_database_migrations.py "$@"
