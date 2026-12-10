#!/usr/bin/env python3

import os
import sys
import time

import django
from django.db import DEFAULT_DB_ALIAS, DatabaseError, connections
from django.db.migrations.loader import MigrationLoader

POLL_INTERVAL_SECONDS = 5


class CachedDiskMigrationLoader(MigrationLoader):
    """MigrationLoader that loads disk migrations once and reuses them across checks."""

    def load_disk(self):
        if self.disk_migrations is None:
            super().load_disk()


def has_unapplied_migrations(loader):
    return any(node not in loader.applied_migrations for node in loader.graph.nodes)


def wait_for_migrations(
    connection=None,
    poll_interval=POLL_INTERVAL_SECONDS,
    loader_cls=CachedDiskMigrationLoader,
):
    if connection is None:
        connection = connections[DEFAULT_DB_ALIAS]

    print("Checking for database migrations", flush=True)
    loader = loader_cls(connection, load=False, ignore_no_migrations=True)
    loader.load_disk()

    while True:
        try:
            loader.build_graph()
            if not has_unapplied_migrations(loader):
                print("Database migrated!", flush=True)
                return 0
            print("Database migration in progress. Waiting...", flush=True)
        except DatabaseError as exc:
            print(f"Waiting for migration, database error: {exc}", flush=True)
        finally:
            connection.close()
        time.sleep(poll_interval)


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pulpcore.app.settings")
    django.setup()
    return wait_for_migrations()


if __name__ == "__main__":
    sys.exit(main())
