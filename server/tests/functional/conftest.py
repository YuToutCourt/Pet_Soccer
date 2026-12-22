"""Tests fonctionnels : server.py lancé pour de vrai (sous-processus), une base de test vidée au début du module."""
import os
import subprocess
import sys
import time

import pytest

import team_rules
import testdb
from helpers import Game, free_port

SERVER = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="module", autouse=True)
def functional_db(request, test_db_url, tmp_path_factory):
    """La base de test vidée une fois pour tout le module, et le fichier de stats que test_rules modifie."""
    module = request.module
    module.DB_URL = testdb.fresh_test_db(test_db_url)
    rules_file = tmp_path_factory.mktemp("regles") / "team_stats.scr"
    with open(team_rules.DEFAULT_FILE, encoding="cp1252") as f:
        module.TEST_STATS = f.read()
    with open(rules_file, "w", encoding="cp1252", newline="\r\n") as f:
        f.write(module.TEST_STATS)
    module.RULES_FILE = str(rules_file)
    return module.DB_URL


def start_server(port, db_url, args, log_path):
    # tous les faux jeux viennent de 127.0.0.1 : sans limites par adresse IP, sauf pour les tests qui les essaient
    log = open(log_path, "wb")
    proc = subprocess.Popen([sys.executable, "-u", os.path.join(SERVER, "server.py"), "--host", "127.0.0.1",
                             "--port", str(port), "--db", db_url, "--ip-rate", "0", "--ip-hello", "0",
                             "--ip-sessions", "1000"] + list(args), stdout=log, stderr=subprocess.STDOUT, cwd=SERVER)
    log.close()
    probe = Game(port, 999, "sonde", token="x")  # jeton refusé : la sonde n'a pas de compte
    try:
        for _ in range(50):
            if proc.poll() is not None:
                break
            if probe.hello() is not None:
                return proc
            time.sleep(0.1)
    finally:
        probe.sock.close()
    proc.kill()
    proc.wait()
    with open(log_path, encoding="utf-8", errors="replace") as f:
        pytest.fail("le serveur ne répond pas :\n" + f.read())


@pytest.fixture
def port(request, functional_db, tmp_path):
    """Port UDP d'un server.py lancé pour ce test, avec les options de son marqueur server_args."""
    marker = request.node.get_closest_marker("server_args")
    args = [a.format(rules_file=request.module.RULES_FILE) for a in (marker.args if marker else ())]
    number = free_port()
    log_path = tmp_path / "server.log"
    proc = start_server(number, functional_db, args, log_path)
    yield number
    proc.kill()
    proc.wait()
    call = getattr(request.node, "rep_call", None)
    if call is not None and call.failed:
        with open(log_path, encoding="utf-8", errors="replace") as f:
            print("--- journal du serveur (%s)\n%s" % (" ".join(args), f.read()))
