"""Réglages communs des tests du serveur (voir notes/testing.md).

La base Postgres des tests d'intégration et fonctionnels est celle de testdb.py : TEST_DATABASE_URL, sinon la base
pet_soccer_test du Postgres de docker-compose.yml. Son nom doit contenir « test » : elle est vidée par les tests.
Sans base joignable, ces tests sont sautés ; avec REQUIRE_DB=1 (la CI), ils échouent.
"""
import os

import psycopg
import pytest

import testdb


def _db_reachable(url):
    info = psycopg.conninfo.conninfo_to_dict(url)
    admin = psycopg.conninfo.make_conninfo(**dict(info, dbname="postgres"))
    try:
        with psycopg.connect(admin, connect_timeout=3):
            return None
    except psycopg.Error as e:
        return str(e).strip()


@pytest.fixture(scope="session")
def test_db_url():
    """Adresse de la base de test, joignable (sinon test sauté, ou échec avec REQUIRE_DB=1)."""
    url = testdb.test_url()
    error = _db_reachable(url)
    if error:
        info = psycopg.conninfo.conninfo_to_dict(url)
        where = "%s:%s/%s" % (info.get("host", "?"), info.get("port", 5432), info.get("dbname", "?"))
        message = "base de test injoignable (%s, voir TEST_DATABASE_URL) : %s" % (where, error)
        if os.environ.get("REQUIRE_DB"):
            pytest.fail(message)
        pytest.skip(message)
    return url


@pytest.fixture
def fresh_db(test_db_url):
    """La base de test vidée (schéma public recréé), pour un test."""
    return testdb.fresh_test_db(test_db_url)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    # garde le rapport de chaque phase sur le test : les fixtures savent ainsi si le test a échoué
    rep = yield
    setattr(item, "rep_" + rep.when, rep)
    return rep
