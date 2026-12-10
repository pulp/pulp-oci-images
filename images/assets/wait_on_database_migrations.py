#!/usr/bin/env python3

import os
import sys
import time

import django
from django.db import DEFAULT_DB_ALIAS, DatabaseError, connections
from django.db.migrations.loader import MigrationLoader

POLL_INTERVAL_SECONDS = 5
MAX_CONSECUTIVE_DB_ERRORS = 60


class CachedDiskMigrationLoader(MigrationLoader):
    """MigrationLoader that loads disk migrations once and reuses them across checks."""

    def load_disk(self):
        if self.disk_migrations is None:
            super().load_disk()


def has_unapplied_migrations(loader):
    return any(node not in loader.applied_migrations for node in loader.graph.nodes)


def wait_for_migrations():
    connection = connections[DEFAULT_DB_ALIAS]

    print("Checking for database migrations", flush=True)
    loader = CachedDiskMigrationLoader(
        connection, load=False, ignore_no_migrations=True
    )
    loader.load_disk()

    consecutive_db_errors = 0
    while True:
        try:
            loader.build_graph()
            consecutive_db_errors = 0
            if not has_unapplied_migrations(loader):
                print("Database migrated!", flush=True)
                return 0
            print("Database migration in progress. Waiting...", flush=True)
        except DatabaseError as exc:
            consecutive_db_errors += 1
            print(
                f"Waiting for migration, database error "
                f"({consecutive_db_errors}/{MAX_CONSECUTIVE_DB_ERRORS}): {exc}",
                flush=True,
            )
            if consecutive_db_errors >= MAX_CONSECUTIVE_DB_ERRORS:
                print(
                    "Too many consecutive database errors while waiting for migrations; exiting.",
                    flush=True,
                )
                return 1
        finally:
            connection.close()
        time.sleep(POLL_INTERVAL_SECONDS)


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pulpcore.app.settings")
    django.setup()
    try:
        return wait_for_migrations()
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
