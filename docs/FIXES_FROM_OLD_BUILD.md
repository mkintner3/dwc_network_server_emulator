# Fixes harvested from the old build

This release was rebuilt from a fresh clone of
[barronwaffles/dwc_network_server_emulator](https://github.com/barronwaffles/dwc_network_server_emulator)
(`2c65a9f`). No code was copied from the old private build. Each change
below was re-done as its own commit, or deliberately left out.

Sources that were read (read-only):

| Source | What it is |
|---|---|
| Current private build | The working build at the time (upstream `2c65a9f` + uncommitted edits, macvlan + HAProxy + dnsmasq) |
| Backups | Backups of that same tree (2026-09-22/23/28) |
| Older private builds | Older bridge-network variants of the build (May 2026) |

Status key: **carried** = re-implemented on `main` · **replaced** =
same goal, different implementation · **dropped** = intentionally not
applied.

## Infrastructure

| # | Old fix | Status | Notes |
|---|---|---|---|
| a | Python 2.7 base image is EOL, buster apt repos gone (old fix: rewrite `sources.list` to archive.debian.org) | **replaced** | The image doesn't need apt at all. `python:2.7.18-slim-buster` is pinned by digest, pip/setuptools/wheel are pinned to their last Py2 releases, and every dependency is pinned in `requirements.txt` (Twisted 20.3.0, zope.interface 5.5.2, …). Nothing depends on a Debian mirror. If apt is ever needed, use `deb http://archive.debian.org/debian buster main`. |
| b | Services bound to 127.0.0.1; old build edited `altwfc.cfg` to `0.0.0.0` | **carried** | Commit "Config: listen on all interfaces…": a config change, not a sed at build time. **Exception:** `GameSpyManager` (27500) stays on 127.0.0.1. It is a pickle-based `BaseManager` with an empty authkey, and exposing it would allow remote code execution. |
| c | DBs in `data/` (`gpcm.db`, `storage.db`) on a named volume | **carried** | Commit "Store databases in a data folder": all paths go through `utils.get_data_path()` / `$DWC_DATA_DIR` (the old build only patched two of the eight places that open `gpcm.db`). Volume: `dwc_data` (a fixed name since 2026-12-21, before that `dwc-server_dwc_data`). |
| d | Reverse proxy on :80 by Host header; DS sends odd HTTP (`HttpProtocolOptions Unsafe LenientMethods Allow0.9` on Apache) | **carried (HAProxy)** | The old build actually used HAProxy 2.8, not Apache, and the owner chose to keep it. Kept: duplicate-Host collapsing and Host routing. Added: `option accept-invalid-http-request` (HAProxy's equivalent of Apache's `Unsafe`), Docker DNS re-resolution, and the **sake** route. The latest old `haproxy.cfg` had lost the sake backend, so `sake.gs.nintendowifi.net` went to the NAS server; an older build still had it. Limitation: HAProxy doesn't accept HTTP/0.9 requests (no client has needed it so far). |
| — | dnsmasq pointing `nintendowifi.net` / `gamespy.com` at the server | **replaced** | Optional `--profile dns` service built from Alpine (the old `andyshinn/dnsmasq` image is 5+ years old). It needs no NET_ADMIN and binds port 53 on `HOST_IP` only, so it coexists with systemd-resolved. |
| — | macvlan network, static LAN IP, `mac_address`, NET_ADMIN | **dropped** | Replaced by bridge networking with published ports. |
| e | Game-ID whitelist (`allowed_games`, CRB + AMC; error 23800) | **dropped (not needed)** | No `allowed_games` table exists in upstream, in any old build, or in the old or live databases. Upstream lets **every** game log in, so CRB and AMC already work. The owner decided to keep "all games allowed". The meaning of 23800 couldn't be confirmed from the code. |
| f | supervisord "session_cleaner" wiping `nas_logins` every 5 min | **dropped** | Not found in any of the sources above. Must not be added: it didn't fix 52200. |
| — | Admin and register pages disabled in `master_server.py` | **replaced** | Left enabled. Admin credentials come from `config/adminpageconf.json` (`$DWC_ADMIN_CONF`, template in the repo, real file git-ignored), and both pages are published on 127.0.0.1 only. |

## Protocol / game-behaviour changes

| # | Old change (file) | Status | Notes |
|---|---|---|---|
| g | Logout fix: don't delete the session/login ticket on GPCM logout or disconnect, reply `\lo\`, accept `\login\lt\` on the same connection (older build, `gamespy_profile_server.py`) | **dropped** | It did **not** fix 52200. Recorded only. |
| g2 | `generate_authtoken` always INSERTs and adds `delete_nas_login()` (older build, `gs_database.py`) | **dropped** | Part of the same 52200 experiment. |
| h | "Invalid filter(s)" on matchmaking filters with `!=` / `<` | **carried (real cause fixed)** | Root cause: it was never the operators. Servers missing a referenced field (QR sessions without `dwc_*` keys yet) leave a bare name in the expression, which the AST validator rejects; even `dwc_pid = 12` was logged as invalid. Empty or non-integer values could also crash the search. Commit "Backend: don't report valid matchmaking filters as invalid" plus `tests/test_backend_filters.py`. |
| — | conntest reply in a single write with `Content-Length` (`nas_server.py`) | **dropped** | A 52200 experiment that didn't help; the patapancakes fix solved 52200 instead. |
| — | Store `publicip` as unsigned instead of signed (`utils.get_ip_uint*`, QR, NATNEG, SB) | **dropped** | Upstream is internally consistent (signed everywhere). There's no evidence it was needed, and it changes the wire format of server lists. |
| — | Server browser: replace `localip0` with the public IP, zero localIP in forwarded SBCM packets | **dropped** | Workaround for emulators behind a shared VPN address. Environment-specific; documented under *Known issues*. |
| — | Server browser: spoof `dwc_mresv`, `player_level`, `product_name` for `dwc_mver=3` (Mega Man Star Force 3) | **dropped** | Game-specific matchmaking hack. Not suitable for a general release. |
| — | Proactive NATNEG / "connect phase" helpers in the server browser | **dropped** | Already disabled in the old build (dead code). |
| — | `udp_spy` on UDP 27902 in `master_server.py`, extra hex logging in QR/NATNEG/SB | **dropped** | Diagnostics only. |
| — | Sake: answer unknown tables with an empty success (older build, `storage_server.py`) | **dropped** | Only in the May build, not in the current one. Revisit if a game needs it. |

## Error 52200: what's been tried

- **Symptom:** the first connection and matchmaking work. After
  disconnecting, reconnecting in the **same** game session fails with
  52200, and relaunching the game fixes it.
- **Didn't help:** keeping the session/login ticket on GPCM logout (g/g2);
  keep-alive/TCP stale-connection tweaks; wiping `nas_logins` on a timer
  (f); single-write conntest response.
- **pcap (melonDS direct mode):** the conntest HTTP exchange succeeds on
  reconnect, but the game never moves on to
  `<game>.available.gs.nintendowifi.net`. Theory: the client rejects
  the conntest response (header case, HTTP/1.0 vs 1.1, body).
- **Fixed (in testing) by patapancakes `424c08d`**, now on `main`: the
  GPCM `\lc\2` login reply and the `getprofile` reply send `profileid`
  in the `userid` field (the 13-digit userid likely overflows on the DS).
  Tested 2026-12-14 with Mega Man Star Force 3 (Black Ace / Red Joker,
  USA) on melonDS: connected, searched for a match, disconnected and got
  back into the lobby from the main screen **without restarting the
  game**. No 52200.
- **Came back once a friend was online** (2026-12-21). Profiles without
  friends reconnected; profiles that had received a friend status message
  (`\bm\100`) didn't. Those messages carried the friend's IP address as
  one number, above 2^31-1 for most addresses, so it was the same kind of
  overflow as the 13-digit userid.
- **Fixed by sending `ip` as 0** in both friend status messages, as
  WiiLink's wfc-server does. The 10-digit gamestats session key could
  overflow too, so it is now 8 digits. Tested on the private build with two
  friends on Mega Man Star Force 3 (USA): both reconnected repeatedly.
  `tests/test_ds_numbers.py` checks these messages.
- If 52200 comes back for some game, the next idea is matching the
  conntest response to Nintendo's real one (headers, HTTP version, body).
