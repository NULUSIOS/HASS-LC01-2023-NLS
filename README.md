# Lynk & Co 01 (2023) · NLS — Home Assistant integration

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NULUSIOS&repository=HASS-LC01-2023-NLS&category=integration)

Home Assistant integration **and dashboard card** for the **pre-facelift Lynk & Co 01 (model years up to 2024/early 2025)**, the cars that still use the legacy `connectedcar.cloud` platform. It started as a fork of [Donkie/Hass-Lynk-Co](https://github.com/Donkie/Hass-Lynk-Co) (originally by Tobias Laross and Daniel Hultgren) and is maintained for owners of the older 01.

<p align="center">
  <img src="https://raw.githubusercontent.com/NULUSIOS/HASS-LC01-2023-NLS/main/docs/images/card-locked.png" width="300" alt="The dashboard card: top view of a locked car with battery, fuel and the lock, unlock, lights and honk buttons">
  &nbsp;
  <img src="https://raw.githubusercontent.com/NULUSIOS/HASS-LC01-2023-NLS/main/docs/images/card-open-charging.png" width="300" alt="The same card with the driver door, a window and the trunk open in red, unlocked and charging">
</p>

> **Upgrading from 2.x?** From 3.0.0 the integration has its own domain, `lynkco_01_nls`, so it can't clash with other Lynk & Co integrations. Your car moves over in one step with its login, settings, entity IDs and history: see [Upgrading from 2.x (domain `lynkco`)](#upgrading-from-2x-domain-lynkco).

## The dashboard card
The integration ships its own card, built for the 01. It loads automatically; nothing to add under Resources.

- **Top view of your car**, as a drawing or [your own photo](#your-own-car-photo): every door, window, the hood, tailgate, front sunroof pane, tank flap and charge port. Closed parts are teal, open ones red, and a line under the car names what is open or wrong.
- **Battery and fuel** with the car's own ranges, charging state and time to full.
- **Hold-to-confirm** lock, unlock, lights and honk, so a stray tap never unlocks the car.
- **Tap the car** for honk + lights, refresh, pre-climate with its countdown, remote engine start, duration and level, and a health list: tyres, oil, washer fluid, service, bulbs, airbags, 12V battery, coolant, odometer and consumption.
- **Tap the name** to see how fresh each part of the data is, the connection state, and Refresh / Log in again.

<p align="center">
  <img src="https://raw.githubusercontent.com/NULUSIOS/HASS-LC01-2023-NLS/main/docs/images/card-controls-health.png" width="300" alt="The controls and health pop-up">
  &nbsp;
  <img src="https://raw.githubusercontent.com/NULUSIOS/HASS-LC01-2023-NLS/main/docs/images/card-data-age.png" width="300" alt="The data age pop-up with Refresh and Log in again">
</p>

Tested on a real 01 (2023): unlocking from the card, opening a door and seeing it turn red within seconds, closing it and locking again from the card. The cloud is not instant, but every step showed up on the card on its own.

## Why this fork exists
- **The older 01 is no longer a focus upstream.** Upstream development is not focused on the older 01, and the newer integrations target cars released in or after 2025.
- **HA didn't notice lock/unlock from its own buttons.** The lock entity sent the command but never re-read the car, so Home Assistant only saw the change at the next scheduled poll (every few hours by default).
- **Stale data looked like an open car.** When a parked car goes to sleep, the cloud keeps returning an old snapshot with door and window states set to `UNKNOWN`, and those were easy to read as "open" or "unlocked".
- **Common checks needed template helpers.** Things like "is the car open?", "is a bulb broken?", "service due soon?" and proper units and timestamps all needed hand-made helpers in every install.

## What's different from upstream
| Change | Why |
|---|---|
| Lock / unlock now refresh the car's data every 5–30 s until the new state is reported (max 3 min) | HA shows the new lock state within seconds instead of hours |
| Fixed the "expected state" monitor (it compared against hard-coded entity IDs that never matched) | Engine, climate and lock services now stop polling as soon as the car confirms |
| New **Data stale** problem sensor: on when the car hasn't reported for N hours (default 24) or statuses are `UNKNOWN` | Makes a sleeping car or broken cloud session visible |
| New **Open** problem sensor: on when the parked car is unlocked or any door, window, trunk or sunroof is open; **unavailable while data is stale** | One sensor for "did I leave the car open?" that never reports old data as open |
| New **Bulb fault**, **Service due soon** and **Needs charging** problem sensors, with thresholds in the integration options | Replaces the usual template helpers |
| All `…Updated` / `…UpdatedAt` sensors are real timestamps | HA shows them in your time zone and format |
| Proper units and device classes for every numeric field (12V voltage in V, altitude in m, fuel in L, speeds, distances, temperatures, durations) | Correct units, graphs, statistics and unit conversion |
| New **VIN** diagnostic sensor | Handy for dashboards and support |
| Buttons for **Flash lights**, **Honk**, **Honk and flash**, **Refresh data**, plus a **Pre-climate** switch with level and duration controls | Upstream offered these only as services, so they couldn't simply be put on a dashboard |
| **Log in again** without removing the integration: Settings → Devices & services → the integration → ⋮ → **Reconfigure** | A login problem no longer means delete + re-add (and re-checking every entity) |
| Expired logins are detected (refused refresh token, or repeated HTTP 401) and HA shows its **re-authentication** notice | Upstream silently kept serving the last data when the login died |
| New **Login required** problem sensor | Show the re-login need on a dashboard or send a notification from an automation |
| Built-in **dashboard card** (`custom:lynkco-01-nls-card`): top view of the car with every door, window, the hood, tailgate, sunroof, tank flap and charge port, battery and fuel, hold-to-confirm buttons and pop-ups for controls, health and data age | One card instead of a dozen helpers and templates |
| The car's **name** is asked at setup and can be changed in the options | The car does not send its nickname; the card shows this name |
| After a restart during the "dark hours" the first data fetch still happens | Entities no longer stay unavailable until the dark hours end |

| Its own domain, `lynkco_01_nls`, with a one-step import of a car set up under `lynkco` | Installs next to any other Lynk & Co integration without a clash |

## Roadmap
- Ideas welcome: open an issue.

## Table of Contents
- [The dashboard card](#the-dashboard-card)
- [Why this fork exists](#why-this-fork-exists)
- [What's different from upstream](#whats-different-from-upstream)
- [Installation](#installation)
  - [Prerequisites](#prerequisites)
  - [Installing from the Home Assistant Marketplace](#installing-from-the-home-assistant-marketplace)
  - [Upgrading from 2.x (domain `lynkco`)](#upgrading-from-2x-domain-lynkco)
- [Configuration](#configuration)
  - [Initial Setup](#initial-setup)
  - [Login Methods](#login-methods)
  - [Options Flow](#options-flow)
- [Features and Usage](#features-and-usage)
  - [Your own car photo](#your-own-car-photo)
  - [Dashboard card options](#dashboard-card-options)
  - [Services](#services)
  - [Entities](#entities)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgements](#acknowledgements)

## Installation

### Prerequisites
Before installing this component, make sure you have:
- Home Assistant running.
- Access to your Lynk & Co account credentials.
- Your vehicle's VIN.

### Installing from the Home Assistant Marketplace
1. Click the **Open in Marketplace** button at the top of this page, or go to **Settings → Marketplace** and search for **Lynk & Co 01 (2023) · NLS**. While it is not listed yet, choose **Add from link** and enter `NULUSIOS/HASS-LC01-2023-NLS`.
2. Install it and restart Home Assistant when asked.
3. Add the integration: **Settings → Devices & services → Add integration → Lynk & Co 01 (2023) · NLS**.

### Upgrading from 2.x (domain `lynkco`)
Versions up to 2.0.1 used the domain `lynkco`, shared with other Lynk & Co integrations. 3.0.0 has its own domain, `lynkco_01_nls`. The Marketplace can't update across a domain change, so the upgrade takes a few steps. Your car keeps its login, settings, entity IDs and history.

> ⚠️ If the Marketplace offers **Delete and uninstall**, choose **Cancel**: that deletes your car's setup. The steps below never need it.

1. **Put 3.0.0 next to the old version.** Open the **Terminal** add-on (or any shell on your HA) and run:
   ```bash
   cd /tmp && rm -rf lc && git clone -q --depth 1 -b v3.0.0 https://github.com/NULUSIOS/HASS-LC01-2023-NLS lc && cp -r lc/custom_components/lynkco_01_nls /config/custom_components/
   ```
   No shell? Download the source zip of the [v3.0.0 release](https://github.com/NULUSIOS/HASS-LC01-2023-NLS/releases/tag/v3.0.0) and copy its `custom_components/lynkco_01_nls` folder into your `config/custom_components` (Samba share or File editor).
2. **Restart Home Assistant.** The car keeps working on the old version for now.
3. **Import the car:** **Settings → Devices & services → Add integration → Lynk & Co 01 (2023) · NLS → Import my car from the old version**, and confirm.
   - The Lynk & Co login is copied, so you don't log in again.
   - Every entity keeps its entity ID, name, area, labels and history.
   - The old `lynkco` entry is removed.
4. **Let the Marketplace track 3.0.0:** open this repository in **Settings → Marketplace**, choose **⋮ → Uninstall** (now it only removes the old 2.0.1 files), then **Install** and restart.
5. **Rename on your side:**
   - dashboards: `type: custom:lynkco-card` → `type: custom:lynkco-01-nls-card`
   - automations and scripts: `lynkco.<action>` → `lynkco_01_nls.<action>` (for example `lynkco_01_nls.force_update_data`)

The import also works for a car set up with the integration this one was forked from, as long as it used the domain `lynkco`.

## Configuration
Configure this integration through the Home Assistant UI.

### Initial Setup
1. Navigate to Configuration > Integrations in Home Assistant.
2. Click on "Add Integration" and search for "Lynk & Co".
3. Follow the on-screen instructions to enter your vehicle details and complete the setup.

### Login Methods
During setup you're offered two ways to log in:

- **Browser Login (recommended)** — you open a link, log in on Lynk & Co's own login page (including any CAPTCHA or 2FA), and then copy an authorization link/code back into Home Assistant. This is currently the only login method that reliably works.
- **Direct Login (legacy)** — you enter your email and password directly into Home Assistant, and the integration logs in on your behalf in the background. Lynk & Co added a CAPTCHA to this login flow, which the integration cannot solve, so this method fails for most people. It's kept around only in case it starts working again for some accounts.

**Why Browser Login needs manual copy-pasting:** normally, integrations like this redirect you straight back into Home Assistant after login, with no copy-pasting involved. That requires the vehicle manufacturer to allow Home Assistant's standard OAuth callback URL. Lynk & Co has not done this — the login flow only recognizes their own mobile app's internal link, which a browser can't open automatically, so you have to grab it by hand and paste it back in. This is a limitation on Lynk & Co's side, not something this integration can work around on its own.

I'm in contact with Lynk & Co and have asked them to allow that standard callback URL. If they do, Browser Login can become a normal one-click login with no manual copying required. There's no timeline for this, and it depends entirely on Lynk & Co — if you'd like to help move it along, a polite nudge to Lynk & Co support referencing this integration can't hurt.

### Options Flow
Options can be configured through the Options Flow in the Home Assistant UI:

1. Navigate to Configuration > Integrations.
2. Find the Lynk & Co integration and click "Configure".
3. Adjust settings such as scan interval and dark hours:
   - Configure the scan interval (in minutes) to control how frequently your vehicle's data is updated.
   - Set the start and end times for "dark hours" to limit automatic data updates during certain hours.
   - Hours without a report before data counts as stale (default 24).
   - "Service due soon" thresholds in km (default 500) and days (default 15).
   - "Needs charging" battery threshold in % (default 70).
   - Check the car servers' certificate (default on, also asked at login). These servers use a private Geely certificate, so the integration carries it and accepts only that one. It expires on 28 June 2028; if it is renewed before an update is out, you can turn the check off to keep going. While it is off, someone on the network path could read or change the traffic, including the lock and engine commands.

## Features and Usage
The device will auto-update once every other hour by default and is configurable in the options flow to update every 1-24 hours.
The system seems to be more stable with longer intervals, use force_update_data service to update when needed instead. The device will also
update itself when expecting a new state after a service has been called.

### Services
This component offers various services to interact with your vehicle, including:
- `start_climate` / `stop_climate`: Starts or stops the climate control system.
- `lock_doors` / `unlock_doors`: Locks or unlocks the doors.
- `start_flash_lights` / `stop_flash_lights`: Activates or deactivates hazard lights.
- `start_honk` / `stop_honk`: Activates or deactivates honk.
- `start_honk_flash`: Activates honk and hazard lights.
- `start_engine` / `stop_engine`: Starts or stops the engine.
- `force_update_data`: Forcing update data from the vehicle, bypassing night limit.
- `refresh_tokens`: Refreshes authentication tokens, this should not be needed, handled automatically.

#### More than one car

With one car nothing changes: leave the **Car** field (`config_entry_id`) empty. With two or more, every command needs it, and a call without it is refused instead of going to the wrong car.
To add another car, add the integration again: it takes the next car on the account. All cars must be on the same Lynk & Co account, because the login is stored once.

#### Detailed Service Information

- **start_engine / stop_engine**: This service allows you to remotely start or stop your vehicle's engine. It's not officially supported by the Lynk & Co app.
Use with caution, as it may not always perform as expected. My observations are that the EV engine will be started and climate will be set to your latest configuration in the car.
Based on discussions in #53 it seems that this command will not work without sufficient fuel in the tank.
This has not been tested without sufficient EV battery.

### Entities
The integration creates entities for comprehensive monitoring and control of the Lynk & Co vehicle, including both sensors and binary sensors.

#### Sensors
Sensors provide detailed information about various aspects of the vehicle's status and environment. These include:

- **Lynk & Co Odometer**: Measures the total distance the vehicle has traveled in kilometers.
- **Lynk & Co Battery**: Shows the current battery charge level as a percentage.
- **Lynk & Co Fuel Level**: Displays the current fuel level in liters.
- **Lynk & Co Fuel Level Status**: Indicates the status of the fuel level.
- **Lynk & Co Fuel Distance**: Reports the estimated distance (in kilometers) that can be traveled with the remaining fuel.
- **Lynk & Co Time Until Charged**: Provides the estimated time (in minutes) until the battery is fully charged.
- **Lynk & Co Battery Distance**: Shows the estimated distance (in kilometers) that can be traveled on battery power alone.
- **Lynk & Co Interior Temperature**: Reports the temperature inside the vehicle in degrees Celsius.
- **Lynk & Co Exterior Temperature**: Displays the temperature outside the vehicle in degrees Celsius.
- **Lynk & Co Charger Connection Status**: Indicates whether the charger is connected or disconnected.
- **Lynk & Co Charge State**: Shows the current charging state of the vehicle.
- **Lynk & Co Address**: Displays the vehicle's current address in a human-readable format.
- **Lynk & Co Address Raw**: Provides the vehicle's current address in a format that includes raw data, potentially useful for integration with mapping services.
- **Lynk & Co Door Lock Status**: Indicates the current lock status of the vehicle's doors.
- **Lynk & Co Last Updated by Car**: Timestamp of the last update received from the vehicle.

#### Binary Sensors
Binary sensors indicate specific vehicle states that have a true or false condition. These include:

- **Pre Climate Active**: Indicates whether the pre-climate control system is active, ensuring the vehicle's interior is at a comfortable temperature before you enter. It uses the icon `mdi:air-conditioner` to visually represent this feature in the Home Assistant UI.
- **Vehicle is Running**: Shows if the vehicle's engine is currently running. This sensor is on if car is running either normally or by start engine service.
- **Open** *(problem)*: the parked car is unlocked or a door, window, trunk or sunroof is open. Unavailable while data is stale.
- **Data stale** *(problem)*: no report from the car for the configured hours, or door/window statuses are unknown.
- **Bulb fault** *(problem)*: a bulb reports a fault while the car is parked.
- **Service due soon** *(problem)*: distance or days to service below the configured thresholds.
- **Needs charging** *(problem)*: battery below the configured %, charger idle, car parked.

For a comprehensive list of all entities, including detailed descriptions and additional sensors, please refer to [Detailed Entities Information](entities.md).

### Your own car photo
The card can show a real top-view photo of your car instead of the built-in drawing. Upload it in **Settings → Devices & services → Lynk & Co 01 (2023) · NLS → Configure → Car photo** (PNG, WebP or JPEG, up to 10 MB). Use **Remove the car photo** to go back to the drawing.

How to prepare it:
- A straight view from directly above, **front pointing left**, not mirrored.
- **Left and right are exact:** crop so the tip of the front bumper touches the left edge and the tip of the rear bumper touches the right edge.
- **Top and bottom are flexible:** cut at the body or at the mirror tips; folded or open mirrors both work. The card fits the photo by its length (the 2023 01 is 4541 mm long, 1857 mm wide without mirrors) and centres it, so doors, windows, hood and tailgate line up.
- A **transparent background** (PNG or WebP) looks best; fully transparent margins are trimmed automatically. With a normal background, crop tight on all sides.
- Without mirrors the crop is about **2.44 : 1** (for example 1600 × 655 px). Use at least 1200 px across for clean edges.

The photo is stored in your config folder (`lynkco_01_nls/`) and only signed-in users can load it, so a picture showing your number plate is not public. The card option `image:` still works and wins over the uploaded photo; it expects a 600×375 frame laid out like the built-in drawing.

### Dashboard card options
Add the card to a dashboard with:

```yaml
type: custom:lynkco-01-nls-card
```

Options (all optional):

| Option | Default | What it does |
|---|---|---|
| `name` | the integration's car name | Name shown on the card |
| `image` | your uploaded photo, else the built-in drawing | A 600×375 picture laid out like the built-in drawing, e.g. `/local/my-car.png`. For a real photo, use **Car photo** in the integration's options instead (see above) |
| `photo` | `true` | `false` shows the built-in drawing even when a photo is uploaded |
| `preview` | off | `open` draws every door, window and flap open, to check how the drawing looks. Nothing is sent to the car |
| `tank_size` | `42` | Fuel tank in litres; fuel % = litres / tank size |
| `driver_side` | `left` | `right` for right-hand drive |
| `language` | your HA language | `el` or `en` |
| `entry` | first car | Config entry ID, when you have more than one car |
| `entities` | found automatically | Override single entities, e.g. `{ locks: lock.my_car }` |

- Closed parts are drawn in teal, open ones in red, and a line under the car names what is open or wrong (login needed, old data, bulbs, service, charging).
- Lock, unlock, lights and honk need a press-and-hold.
- Tap the car for honk + lights, refresh, pre-climate (with countdown), remote engine, duration, level and the health list.
- Tap the name for the connection state, when each part of the data was last updated, and the Refresh / Log in again buttons.
- Distances are always the car's own figures; the card never estimates them.

## Troubleshooting

- **"Login required" is on / HA asks to re-authenticate**: open the integration and choose **Reconfigure** (or follow the notice), then log in with Browser Login. Settings and entities are kept.
- **Direct Login fails / gets stuck**: This is expected — see [Login Methods](#login-methods). Use Browser Login instead.
- **2FA Code Issues**: Ensure the code is entered correctly and within its validity period. Generate a new code if issues persist.
- **Connection Issues**: Check that your vehicle is in an area with good cellular reception and that your Lynk & Co account is active and not facing any service disruptions.

## Contributing
Contributions are welcome! You can contribute by reporting issues, suggesting features, or submitting pull requests. Please adhere to existing coding standards and commit message guidelines.

## License
This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgements
- Based on [Donkie/Hass-Lynk-Co](https://github.com/Donkie/Hass-Lynk-Co) by Tobias Laross, Daniel Hultgren and contributors. All credit for the original integration goes to them.
- Thanks to everyone who has contributed to this project by reporting issues, suggesting features, or submitting pull requests.
- Appreciation to the Home Assistant community for their continuous support and contributions to the ecosystem.
