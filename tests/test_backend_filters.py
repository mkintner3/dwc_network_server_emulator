"""Matchmaking filter tests for GameSpyBackendServer.find_servers.

Run from the repository root (Python 2.7):

    python -m unittest discover -s tests -v
"""

import logging
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)  # altwfc.cfg is read from the working directory

import gamespy_backend_server  # noqa: E402

gamespy_backend_server.logger.setLevel(logging.CRITICAL)

# Real filter seen from Mega Man Star Force 3 (CRB) on dwc_mver 3.
MMSF3_FILTER = ("dwc_mver = 3 and dwc_pid != 5 and maxplayers = 2 and"
                " numplayers < 2 and dwc_mtype = 0 and dwc_mresv != dwc_pid")


def make_server(session, **fields):
    server = {'publicip': '1', '__session__': session, '__console__': 0}
    server.update(fields)
    return server


def dwc_server(session, pid, **fields):
    server = make_server(session, dwc_mver='3', dwc_pid=str(pid),
                         maxplayers='2', numplayers='0', dwc_mtype='0',
                         dwc_mresv='0')
    server.update(fields)
    return server


class FindServersTest(unittest.TestCase):
    def setUp(self):
        self.backend = gamespy_backend_server.GameSpyBackendServer()
        self.warnings = []
        logger = gamespy_backend_server.logger
        original_log = logger.log

        def log(level, msg, *args, **kwargs):
            if level >= logging.WARNING:
                self.warnings.append(msg % args)
            return original_log(level, msg, *args, **kwargs)

        logger.log = log
        self.addCleanup(setattr, logger, 'log', original_log)

    def find(self, servers, filters, max_count=10):
        self.backend.server_list = {'game': servers}
        found = self.backend.find_servers('game', filters, ['dwc_pid'],
                                          max_count)
        return [s['__session__'] for s in found]

    def test_not_equal_and_less_than_parse(self):
        servers = [dwc_server(1, 5), dwc_server(2, 12)]
        self.assertEqual(self.find(servers, MMSF3_FILTER), [2])
        self.assertEqual(self.warnings, [])

    def test_less_than_excludes_full_server(self):
        servers = [dwc_server(2, 12, numplayers='2')]
        self.assertEqual(self.find(servers, MMSF3_FILTER), [])
        self.assertEqual(self.warnings, [])

    def test_field_compared_to_field(self):
        # dwc_mresv != dwc_pid: a server reserved by itself doesn't match.
        servers = [dwc_server(2, 12, dwc_mresv='12'), dwc_server(3, 13)]
        self.assertEqual(self.find(servers, MMSF3_FILTER), [3])

    def test_server_missing_fields_is_skipped_quietly(self):
        # A QR session that hasn't reported its dwc_* keys yet.
        servers = [make_server(1), dwc_server(2, 12)]
        self.assertEqual(self.find(servers, MMSF3_FILTER), [2])
        self.assertEqual(self.find(servers, "dwc_pid = 12"), [2])
        self.assertEqual(self.warnings, [])

    def test_empty_and_odd_values_do_not_break_search(self):
        servers = [dwc_server(1, 7, dwc_mresv=''),
                   dwc_server(2, 8, dwc_mresv='1.5'),
                   dwc_server(3, 9, dwc_mresv='a"b')]
        self.assertEqual(self.find(servers, MMSF3_FILTER), [1, 2, 3])

    def test_other_upstream_examples(self):
        mkw = make_server(1, dwc_mver='90', dwc_pid='2', maxplayers='11',
                          numplayers='3', dwc_mtype='0', dwc_hoststate='2',
                          dwc_suspend='0', rk='vs_123', ev='5000', p='0')
        self.assertEqual(self.find(
            [mkw],
            "dwc_mver = 90 and dwc_pid != 1 and maxplayers = 11 and"
            " numplayers < 11 and dwc_mtype = 0 and dwc_hoststate = 2 and"
            " dwc_suspend = 0 and (rk = 'vs_123' and (ev > 4263 or"
            " ev <= 5763) and p = 0)"), [1])

        fortune = make_server(1, dwc_mver='90', dwc_pid='3', maxplayers='3',
                              numplayers='1', dwc_mtype='0', dwc_suspend='0',
                              dwc_hoststate='2', zvar='102', zmtp='EU',
                              zrule='1', zpnum='2', zaddc='0', rel='1')
        self.assertEqual(self.find(
            [fortune],
            "dwc_mver = 90 and dwc_pid != 15 and maxplayers = 3 and"
            " numplayers < 3 and dwc_mtype = 0 and dwc_suspend = 0 and"
            " dwc_hoststate = 2 and ((zvar LIKE '102') AND (zmtp LIKE 'EU')"
            " AND (zrule LIKE '1') AND (zpnum LIKE '2') AND (zaddc LIKE '0')"
            " AND rel='1')"), [1])

    def test_unsafe_filter_is_still_rejected(self):
        servers = [dwc_server(1, 5)]
        # Unknown names never reach eval().
        self.assertEqual(self.find(servers, "dwc_pid = len('x')"), [])
        # Known fields used as something other than a value are rejected
        # by validate_ast.
        self.assertEqual(self.find(servers, "dwc_pid(1) = 1"), [])
        self.assertTrue(any('Invalid filter' in w for w in self.warnings))


if __name__ == '__main__':
    unittest.main()
