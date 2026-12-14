"""data.py sur une vraie base : le schéma et les données viennent du serveur de jeu (server/store.py), comme en
production où le bot lit la base que le serveur écrit. Base de test de server/testdb.py (TEST_DATABASE_URL) ; sans
base joignable, tests sautés (échec avec REQUIRE_DB=1, la CI)."""
import asyncio
import os
import sys

import psycopg
import pytest

SERVER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
                      "server")
sys.path.insert(0, SERVER)

import testdb  # noqa: E402  (server/testdb.py)


@pytest.fixture(scope="session")
def test_db_url():
    url = testdb.test_url()
    info = psycopg.conninfo.conninfo_to_dict(url)
    try:
        with psycopg.connect(psycopg.conninfo.make_conninfo(**dict(info, dbname="postgres")), connect_timeout=3):
            pass
    except psycopg.Error as e:
        message = "base de test injoignable (%s:%s, voir TEST_DATABASE_URL) : %s" % (info.get("host"), info.get("port"), e)
        if os.environ.get("REQUIRE_DB"):
            pytest.fail(message)
        pytest.skip(message)
    return url


@pytest.fixture
def fresh_db(test_db_url):
    return testdb.fresh_test_db(test_db_url)


def run(coro):
    return asyncio.run(coro)
