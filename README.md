# Thermomax Cloud for Home Assistant (Kosner heat pumps)

[Leer en español](README.es.md)

Turn the **space heating** of a heat pump that you control with the **Thermomax** app
(for example **Kosner** air-to-water heat pumps sold in Spain) on and off from
Home Assistant.

> **Not official.** This project is not made, supported or endorsed by Thermomax,
> Kosner or any related company. It uses the **undocumented cloud API** of the
> Thermomax app, which can change or stop working at any time. Using unofficial
> software may go against the app's terms of service, and the provider could limit
> or close your account. **Use it at your own risk.**

## What it does

- Adds one switch per heat pump: **Heating**.
  - On: turns space heating on (it restores the zones that were on: zone 1, zone 2 or both).
  - Off: turns space heating off.
- The unit itself and the **domestic hot water are never touched**.
- Extra attributes: raw heating value (`heating_value`), unit on/off (`unit_on`) and `mode`.
- The state is read from the cloud every 60 seconds.

A typical use: an automation that turns the heating on when a room thermostat asks
for heat, and off when it does not.

## Requirements

- A heat pump that works with the **Thermomax** app (Android package
  `com.dotels.overseas.smart`) and is online in that app.
- The account (email or phone) and password you use in the app.
- Home Assistant 2024.11 or newer, with internet access.

## Installation

### Home Assistant 2026.11 or newer (Marketplace)

1. Go to **Settings → Marketplace**.
2. Top right: **Add from link**.
3. GitHub link: `oecheverr/ha-thermomax-cloud` → **Add**. If asked, connect a GitHub
   account (free; it gets no access to anything private) and choose type **Integration**.
4. Open **Thermomax Cloud** and install it.
5. Restart Home Assistant.

### Older versions, with HACS

1. In Home Assistant open **HACS**.
2. Menu (three dots, top right) → **Custom repositories**.
3. Repository: `https://github.com/oecheverr/ha-thermomax-cloud`, type **Integration** → **Add**.
4. Search for **Thermomax Cloud**, open it and press **Download**.
5. Restart Home Assistant.

### Manual

1. Download this repository (green **Code** button → **Download ZIP**).
2. Copy the folder `custom_components/thermomax_cloud` into the `custom_components`
   folder of your Home Assistant configuration (create it if it does not exist).
3. Restart Home Assistant.

## Setup

1. **Settings → Devices & services → Add integration → Thermomax Cloud**.
2. Enter the account and password of the Thermomax app. The password is stored
   encrypted the same way the app sends it, never in clear text.
3. Choose your heat pump from the list.

### My heat pump is not in the list

This can happen when the heat pump is in a home that someone **shared with you**
("Joined" in the app), or when the list shows an **old registration** of the
same heat pump that no longer works. In that case choose
**Other: enter the device key** and type the **12-character key of the heat
pump's WiFi module** (letters and numbers, without colons).

Where to find it:
- It is usually the **MAC address of the WiFi module** without the colons. You can
  see it in your router's list of connected devices.
- It may also appear in the device information inside the Thermomax app.

If the list shows two heat pumps and commands fail with a "no permission"
(无权限控制该设备) error, you probably chose the old registration: remove the
integration and add it again using the key.

## Limitations

- Cloud only: if the internet or the Thermomax cloud is down, it does not work.
- Only heating on/off. No temperatures, modes or hot water (yet).
- After a Home Assistant restart while the heating is off, "On" turns on zone 1
  until it sees which zones you use.
- Tested with one Kosner installation. Other models using the Thermomax app may
  behave differently: please open an issue if yours does.
- Do not lower the polling interval: hammering the cloud is unfair to the provider
  and is a good way to get your account blocked.

## Troubleshooting

Turn on debug logs by adding this to `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.thermomax_cloud: debug
```

When you open an issue, **remove your account, device ids and home names** from
the logs.

## Privacy

The integration only talks to the Thermomax cloud (`www.thermomax-hp.com`), the
same server the app uses. It sends nothing anywhere else.

## License

[MIT](LICENSE). Thermomax and Kosner are trademarks of their respective owners
and are used here only to describe compatibility.
