# DWC Network Server Emulator (Docker)

A Nintendo DS and Wii online multiplayer server emulator: it stands in
for the Nintendo Wi-Fi Connection / GameSpy servers (NAS login,
conntest, GPCM/GPSP profiles, QR master server, server browser,
NATNEG, gamestats, sake storage and DLS1 downloads).

This is a packaged release of
[barronwaffles/dwc_network_server_emulator](https://github.com/barronwaffles/dwc_network_server_emulator)
with a Docker Compose setup, a few fixes (see
[docs/FIXES_FROM_OLD_BUILD.md](docs/FIXES_FROM_OLD_BUILD.md)), and
**[patapancakes'](https://github.com/patapancakes/dwc_network_server_emulator)
fix for error 52200** (reconnecting without restarting the game).
Clone it, run `docker compose up -d`, and no special network setup is
needed.

**At a glance**

- 🐳 **Runs entirely in Docker** (Docker Compose v2). There's no Python 2.7 to
  install on your machine: the image pins everything it needs.
- 🔌 Plain Docker bridge networking: consoles and emulators reach it
  through your host's LAN IP. No macvlan or special network setup.
- 🌐 Optional built-in DNS server (`--profile dns`) that points the
  Nintendo WFC / GameSpy names at your host.
- ✅ Includes the **52200 fixes**: you can leave and rejoin online without
  restarting the game, including when a friend is online.

> **Thank you to barronwaffles and patapancakes.** This release is built
> on barronwaffles' DWC server emulator and uses patapancakes' 52200 fix.
> It couldn't have happened without them. Thanks also to WiiLink, whose
> wfc-server showed how to fix 52200 with friends.
> See [Credits](#credits-and-license).

## Changelog

### 2026-12-21

- **Fixed error 52200 when a friend is online.** Friend status messages
  now send `ip` as 0. Most IP addresses, written as one number, are above
  2^31-1, which appears to break DS games until they are relaunched. Same
  workaround as WiiLink's wfc-server.
- **Shorter gamestats session key** (8 digits instead of 10), so it always
  fits in a signed 32-bit integer too.
- **Mega Man Star Force 3** (Black Ace / Red Joker): documented the
  [supported versions](#mega-man-star-force-3) and added a test for their
  game list entries.
- **The database volume now has a fixed name, `dwc_data`**, so renaming or
  re-cloning the folder, or changing the Compose project name, doesn't
  start an empty database. **Updating an older install?** See
  [Moving your data](#moving-your-data-from-an-older-install) first.
- Added [Known issues / tips](#known-issues--tips) for connecting and DNS.
- **Added 16 DS and Wii games** to `gslist.cfg`, and stats keys for 4 games
  to `gamestats.cfg`, from WiiLink's wfc-server. Being listed doesn't mean
  every online feature of a game works.

## Tested so far

Not every game has been tested. What has been tested:

| Game | Emulator | Result |
|---|---|---|
| Mega Man Star Force 3: Black Ace / Red Joker (USA) | melonDS | Connected, reached the online lobby, disconnected and **got back into the lobby from the main screen without restarting the game**: no more error 52200 with the patapancakes fix. |

The two 52200 fixes from 2026-12-21 were tested with Star Force 3 (USA) on
a private server built from the same upstream code: two players who were
friends could each leave and reconnect. That server also has experimental
matchmaking changes that aren't in this release, so a full match between
two players **hasn't been tested on this release** yet. If you test it, or
other games, reports are welcome.

### Mega Man Star Force 3

| Region | Game IDs | GameSpy name | Status |
|---|---|---|---|
| USA | `CRBE` (Black Ace), `CRRE` (Red Joker) | `acejokerUSds` | Tested, see above |
| Japan | `CRBJ` (Black Ace), `CRRJ` (Red Joker) | `rman2blkredds` | In the game list, not tested |

Both entries, with their secret keys, are in `gslist.cfg`. No European
version is listed in GameTDB or the GameSpy game lists. Nothing has to be
enabled for these games: there is no [whitelist](#game-whitelisting).

## Requirements

- Linux host (tested on Ubuntu 24.04) with Docker Engine and the Compose
  v2 plugin (`docker compose`, not the old `docker-compose`).
- The console/emulator and the host on the same LAN (or otherwise able
  to reach the host's IP).
- A way to point the console's DNS at the server (see [DNS](#dns)).

## Quick start

```sh
git clone <this repo> dwc-server && cd dwc-server
cp .env.example .env
docker compose up -d --build
docker compose ps          # dwc and proxy should become "healthy"
```

Quick checks from the host (replace `192.168.1.10` with your host's IP):

```sh
curl -H 'Host: conntest.nintendowifi.net' http://192.168.1.10/   # -> ok
docker compose logs -f dwc
```

Databases (`gpcm.db`, `storage.db`), which hold profiles and friends, live
on the `dwc_data` volume and survive rebuilds. `docker compose down` keeps
them; **`docker compose down -v` deletes them**. Every copy of this project
on the same host uses this volume, so don't run two copies at once.

### Moving your data from an older install

Before 2026-12-21 the volume was called `dwc-server_dwc_data`. After
updating, copy it once, **before** starting the new version:

```sh
docker compose down        # without -v
docker volume create dwc_data
docker run --rm -v dwc-server_dwc_data:/from:ro -v dwc_data:/to alpine:3.21 cp -a /from/. /to/
docker compose up -d --build
```

Compose may warn that `dwc_data` wasn't created by Docker Compose; that's
fine. The old volume is left as it was.

### Ports

| Port | Proto | Service |
|---|---|---|
| 80 | TCP | HTTP proxy: NAS/naswii/conntest, DLS1, gamestats, sake |
| 28910 | TCP | Server browser |
| 29900 | TCP | GPCM (login, friends) |
| 29901 | TCP | GPSP (player search) |
| 29920 | TCP | Gamestats |
| 27900 | UDP | QR (master server / available check) |
| 27901 | UDP | NATNEG |
| 53 | UDP/TCP | DNS (only with `--profile dns`) |
| 9009, 9998 | TCP | Admin / register pages, **127.0.0.1 only** by default |

The HTTP backends (8000, 9000–9003) are only reachable through the proxy.
The internal backend manager (27500) is never published: it accepts
unauthenticated commands.

`HOST_IP` in `.env` chooses which host address the ports are bound to
(default `0.0.0.0`, all interfaces).

## DNS

The console has to resolve `*.nintendowifi.net` and `*.gamespy.com` to
your host's IP. Pick one:

1. **Built-in DNS (easiest).** Set `HOST_IP` in `.env` to the host's LAN
   IP, then:

   ```sh
   docker compose --profile dns up -d --build
   ```

   Set the console's primary DNS to that IP. Other names are forwarded
   to `DNS_UPSTREAM` (default 1.1.1.1, 8.8.8.8).

   **Port 53 and systemd-resolved (Ubuntu):** systemd-resolved listens on
   `127.0.0.53:53`, so a DNS bound to `0.0.0.0:53` fails with
   `address already in use`. Binding to the LAN IP (`HOST_IP`) avoids that
   with no host changes. If you really want 0.0.0.0, turn off the stub
   listener first:

   ```sh
   sudo mkdir -p /etc/systemd/resolved.conf.d
   printf '[Resolve]\nDNSStubListener=no\n' | sudo tee /etc/systemd/resolved.conf.d/no-stub.conf
   sudo ln -sf /run/systemd/resolve/resolv.conf /etc/resolv.conf
   sudo systemctl restart systemd-resolved
   ```

2. **Your own DNS server** (Pi-hole, router, dnsmasq, AdGuard…): add
   wildcard records `nintendowifi.net` → host IP and `gamespy.com` →
   host IP.

## Pointing a DS / Wii / emulator at it

- **Nintendo DS / DSi (WFC settings):** set the connection's Primary DNS
  to the DNS server above (Secondary DNS can be the same).
- **Wii:** same, in the connection's DNS settings. Note: Wii games log in
  to NAS over HTTPS, and this server only serves plain HTTP on port 80,
  so Wii games generally need a patch that makes them use HTTP.
- **Emulators (melonDS, DeSmuME, Dolphin, …):** set a custom DNS server in
  the emulator's network settings if it has one. Otherwise run it on a
  device (or Wi-Fi network) whose DNS points at the server.

## Game whitelisting

There is no whitelist: every game ID may log in (upstream behaviour).
To block a specific game for a specific IP, use the admin page's ban
list (`banned` table in `gpcm.db`).

## Admin page

```sh
cp config/adminpageconf.json.example config/adminpageconf.json   # set a real password
docker compose restart dwc
```

Then open http://127.0.0.1:9009/banhammer on the host.
`config/adminpageconf.json` is git-ignored, so don't commit it.

## Troubleshooting

| Symptom | Check |
|---|---|
| Error **20110** / can't reach server | Console DNS isn't pointing at the server: `dig @<HOST_IP> conntest.nintendowifi.net`. Is the proxy healthy? Is `curl -H 'Host: conntest.nintendowifi.net' http://<HOST_IP>/` → `ok`? |
| Error **23800** | The game was refused at login. This server has no game whitelist, so check `docker compose logs dwc` around the NAS `login` (banned IP/game? wrong DNS sending you to another server?). |
| Error **23301** right after creating a WFC ID | First check the DNS: seen when the game was reaching Nintendo's real server address instead of this one. `dig @<HOST_IP> nas.nintendowifi.net` must return your host's IP, and the console must use that DNS as both primary and secondary. Also seen with Mega Man Star Force 3: Red Joker when its online cheat/patch code wasn't enabled in the emulator. Enable the code for *that* game and region (Black Ace's code doesn't work for Red Joker) and try again. |
| Error **52200** on reconnect | Fixed by the changes included here, see [Known issues / tips](#known-issues--tips). If you still see it, please report the game. |
| `address already in use` on port 53 | systemd-resolved. Set `HOST_IP` to the LAN IP, or see [DNS](#dns). |
| `Invalid filter(s)` in the log | Fixed on `main`. Valid filters are no longer reported; a real warning now means a genuinely unsupported filter. |
| Ports 27900/27901 silent | UDP must reach the host: check the host firewall (`sudo ufw allow 27900:27901/udp`). |

Capture a session for debugging (replace the console IP):

```sh
sudo tcpdump -i any -n -s0 -w dwc-$(date +%F-%H%M).pcap 'host 192.168.1.50'
```

## Known issues / tips

- **Connect one at a time.** If two players connect at the same moment, it
  may take a few tries. Connecting one after the other works.
- **Re-enter the DNS after redoing the WFC setup** on a DS or emulator,
  both primary and secondary.
- **Not all games are tested** (see [Tested so far](#tested-so-far)).
- **52200 when reconnecting without relaunching the game**: fixed in
  testing. DS games appear to break on numbers above 2^31-1, and there
  were two causes: the 13-digit user ID (patapancakes' change sends the
  profile ID instead) and the IP address in friend status messages (now
  sent as 0). Tested with Mega Man Star Force 3 only. The
  full history is in
  [docs/FIXES_FROM_OLD_BUILD.md](docs/FIXES_FROM_OLD_BUILD.md#error-52200-whats-been-tried).
- **HTTP/0.9 requests aren't accepted** by the HAProxy front end (no known
  game needs them).
- **Emulators behind a shared VPN/NAT IP** can mis-detect peers as being on
  the same LAN and try a direct connection that fails.
- Python 2.7 is end-of-life; the image is pinned so it keeps building.

## Development

```sh
# unit tests (Python 2.7, inside the image)
docker compose run --rm --no-deps dwc python -m unittest discover -s tests -v
```

## Credits and license

Huge thanks to:

- **[barronwaffles](https://github.com/barronwaffles/dwc_network_server_emulator)**
  for maintaining the DWC network server emulator this release is built
  on, and to the original
  [polaris-/dwc_network_server_emulator](https://github.com/polaris-/dwc_network_server_emulator)
  authors and all of its contributors.
- **[patapancakes (maru)](https://github.com/patapancakes/dwc_network_server_emulator)**
  for the 52200 fix (commit `424c08d`, "Temporarily use profileid as
  userid in certain GameSpy responses"). That's what finally let me get
  out of and back into the lobby without restarting the game.
- **[WiiLink's wfc-server](https://github.com/WiiLink24/wfc-server)**
  (AGPL-3.0), whose friend status messages send `ip` as 0 and whose
  gamestats session keys stay small. Both workarounds here follow it; no
  code was copied. Its `game_list.tsv` is also the source of the 16 games
  and 4 stats keys added to `gslist.cfg` and `gamestats.cfg` on 2026-12-21.
- Open source projects referenced by the original authors:
  [OpenSpy Core](https://github.com/sfcspanky/Openspy-Core/),
  [Luigi Auriemma's Gslist and enctypex_decoder](http://aluigi.altervista.org/papers.htm).

Couldn't have done it without them.

The Docker packaging, the matchmaking-filter fix, the tests and these
docs were put together with help from **Claude** (Anthropic's AI
assistant, via Claude Code).

Licensed under the **GNU Affero General Public License v3.0**, see
[LICENSE](LICENSE). If you run a modified version as a public service,
the AGPL requires you to offer its source to its users.
