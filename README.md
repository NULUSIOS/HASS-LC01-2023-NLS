# Lynk & Co 01 (2023) · NLS — Home Assistant integration

A maintained fork of [Donkie/Hass-Lynk-Co](https://github.com/Donkie/Hass-Lynk-Co) (originally by Tobias Laross and Daniel Hultgren) for the **pre-facelift Lynk & Co 01 (model years up to 2024/early 2025)**, the cars that still use the legacy `connectedcar.cloud` platform.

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
| Built-in **dashboard card** (`custom:lynkco-card`): top view of the car with every door, window, the hood, tailgate, sunroof, tank flap and charge port, battery and fuel, hold-to-confirm buttons and pop-ups for controls, health and data age | One card instead of a dozen helpers and templates |
| The car's **name** is asked at setup and can be changed in the options | The car does not send its nickname; the card shows this name |
| After a restart during the "dark hours" the first data fetch still happens | Entities no longer stay unavailable until the dark hours end |

The HA domain stays `lynkco`, so switching from upstream keeps your existing config entry and entities.

## Roadmap
- Ideas welcome: open an issue.

## Table of Contents
- [Introduction](#introduction)
- [Why this fork exists](#why-this-fork-exists)
- [What's different from upstream](#whats-different-from-upstream)
- [Installation](#installation)
  - [Prerequisites](#prerequisites)
  - [Installing from the Home Assistant Marketplace](#installing-from-the-home-assistant-marketplace)
- [Configuration](#configuration)
  - [Initial Setup](#initial-setup)
  - [Login Methods](#login-methods)
  - [Options Flow](#options-flow)
- [Features and Usage](#features-and-usage)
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
1. Go to **Settings → Marketplace**.
2. Select **Add from link** and enter `NULUSIOS/HASS-LC01-2023-NLS`.
3. Install **Lynk & Co 01 (2023) · NLS** and restart Home Assistant when asked.

Switching from the upstream integration: remove the upstream repository in the Marketplace only (not under Devices & services), install this one and restart. Your config entry and entities are kept.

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

## Dashboard card
The integration ships its own card; it loads automatically, nothing to add under Resources. Add it to a dashboard with:

```yaml
type: custom:lynkco-card
```

Options (all optional):

| Option | Default | What it does |
|---|---|---|
| `name` | the integration's car name | Name shown on the card |
| `image` | built-in drawing | Your own top view of the car (600×375, front to the left, transparent background), e.g. `/local/my-car.png` |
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
