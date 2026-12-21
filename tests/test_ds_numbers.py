"""Numbers sent to DS games must fit in a signed 32-bit integer.

Larger ones appear to break the game's networking until it is relaunched
(error 52200 on reconnect). Also checks the game list entries for Mega Man
Star Force 3. Run from the repository root (Python 2.7):

    python -m unittest discover -s tests -v
"""

import logging
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)  # altwfc.cfg is read from the working directory

import gamespy_gamestats_server  # noqa: E402
import gamespy_profile_server  # noqa: E402
from gamespy import gs_utility  # noqa: E402

gamespy_gamestats_server.logger.setLevel(logging.CRITICAL)
gamespy_profile_server.logger.setLevel(logging.CRITICAL)

INT32_MAX = 2 ** 31 - 1
PlayerSession = gamespy_profile_server.PlayerSession
Gamestats = gamespy_gamestats_server.Gamestats


class FakeTransport(object):
    def __init__(self):
        self.sent = ""

    def write(self, data):
        self.sent += data


class FakeAddress(object):
    host = "192.0.2.10"  # above 2^31-1 when written as one number
    port = 1234


class FakeDatabase(object):
    def __init__(self, friend):
        self.friend = friend

    def get_buddy_list(self, profileid):
        return [{'buddyProfileId': self.friend, 'status': 1}]

    def get_profile_from_profileid(self, profileid):
        return {'profileid': 1, 'userid': '1459322550569',
                'uniquenick': 'nick', 'email': 'nick@nds', 'pid': '11',
                'firstname': '', 'lastname': '', 'lon': '0.000000',
                'lat': '0.000000', 'loc': ''}


class FakeSession(object):
    """Just enough of a connection to call the real methods on."""

    def __init__(self, profileid=0, friend=0, sessions=None):
        self.profileid = profileid
        self.sessions = sessions if sessions is not None else {}
        self.db = FakeDatabase(friend)
        self.address = FakeAddress()
        self.transport = FakeTransport()
        self.gameid = "CRBE"
        self.status = "1"
        self.statstring = ""
        self.locstring = "AAAA"

    def log(self, *args, **kwargs):
        pass

    def crypt(self, data):
        return data

    def get_ip_as_int(self, address):
        return PlayerSession.get_ip_as_int.im_func(self, address)


class DSNumbersTest(unittest.TestCase):
    def setUp(self):
        self.sessions = {}
        self.sessions[1] = FakeSession(1, 2, self.sessions)
        self.sessions[2] = FakeSession(2, 1, self.sessions)

    def check(self, sent):
        self.assertTrue(sent)
        for number in re.findall(r'(?<=[\\|])\d+(?=[\\|])', sent):
            self.assertLessEqual(int(number), INT32_MAX, sent)

    def test_status_sent_to_friends(self):
        PlayerSession.send_status_to_friends.im_func(self.sessions[1])
        sent = self.sessions[2].transport.sent
        self.assertIn("|ip|0|", sent)
        self.check(sent)

    def test_status_received_from_friends(self):
        PlayerSession.get_status_from_friends.im_func(self.sessions[1])
        sent = self.sessions[1].transport.sent
        self.assertIn("|ip|0|", sent)
        self.check(sent)

    def test_profile_reply(self):
        PlayerSession.perform_getprofile.im_func(
            self.sessions[1], {'profileid': '1', 'id': '2'})
        self.check(self.sessions[1].transport.sent)

    def test_gamestats_session_key(self):
        for _ in range(200):
            session = FakeSession()
            Gamestats.perform_auth.im_func(session,
                                           {'gamename': 'acejokerUSds'})
            self.check(session.transport.sent)


class StarForce3GameListTest(unittest.TestCase):
    def test_secret_keys(self):
        keys = gs_utility.generate_secret_keys("gslist.cfg")
        self.assertEqual(keys.get('acejokerUSds'), 'ZS4JZy')   # CRBE, CRRE
        self.assertEqual(keys.get('rman2blkredds'), 'c2ZOsn')  # CRBJ, CRRJ


if __name__ == "__main__":
    unittest.main()
