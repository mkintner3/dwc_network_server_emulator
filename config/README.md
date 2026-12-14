# config/

Mounted read-only into the `dwc` container at `/opt/dwc/config`.

- `adminpageconf.json`: credentials for the admin page
  (http://127.0.0.1:9009/banhammer). Create it from the template:

      cp config/adminpageconf.json.example config/adminpageconf.json

  and set a real password. This file is ignored by git, so never commit it.
  Without it the admin page stays disabled.
