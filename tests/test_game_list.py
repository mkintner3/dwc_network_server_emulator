"""Checks gslist.cfg and gamestats.cfg with the server's own parsers.

Run from the repository root (Python 2.7):

    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)  # the config files are read from the working directory

import gamestats_server_http  # noqa: E402
from gamespy import gs_utility  # noqa: E402

# Entries added from WiiLink's wfc-server (game_list.tsv).
ADDED = {
    'bittripwii': 'Sz414M',
    'codprojorlds': 'HfhmfO',
    'jockracereu': 'eG1kq5',
    'jockracerwii': 'haVAVM',
    'jockracerna': 'yNVo3W',
    'fishresortwii': 'B8FKk1',
    'gokakufs2ds': '',  # no key known
    'gokakuds': '',     # no key known
    'ppropocket14': 'L1AZBB',
    'puyowii': 'M8k3Hd',
    'puyo2wii': 'S33ip8',
    'rpgtkoolds': 'GJPRBX',
    'reloadeuwii': 'Tk8lxo',
    'sshalaskawii': 'EtP1aw',
    'supsf2wii': 'G8pxAo',
    'winterstarwii': 'DyPH54',
}


class GameListTest(unittest.TestCase):
    def setUp(self):
        self.keys = gs_utility.generate_secret_keys("gslist.cfg")

    def test_added_games(self):
        for name, key in ADDED.items():
            self.assertEqual(self.keys.get(name), key, name)

    def test_existing_games_kept(self):
        self.assertEqual(len(self.keys), 4713)
        self.assertEqual(self.keys['mariokartwii'], '9r3Rmy')
        self.assertEqual(self.keys['bldragonNAds'], 'JfXyGi')
        self.assertEqual(self.keys['sonic2010wii'], 'LhuHFv')
        self.assertEqual(self.keys['cardgamesds'], '6iGEJe')


class GamestatsListTest(unittest.TestCase):
    def test_added_stats_keys(self):
        parse = gamestats_server_http.GameStatsHTTPServer.parse_key_file
        games = parse.im_func(FakeServer())
        for name in ('MSolympicwii', 'unowii', 'gokakuds', 'gokakufs2ds'):
            self.assertEqual(len(games[name]['key']), 20, name)
            self.assertIs(games[name]['class'],
                          gamestats_server_http.GameStatsVersion3)
        self.assertEqual(len(games), 14)


class FakeServer(object):
    gamestats_list = gamestats_server_http.GameStatsHTTPServer.gamestats_list


if __name__ == "__main__":
    unittest.main()
