# Changelog

## v1.14.0
- **Pre-climate ends** countdown sensor for runs started from Home Assistant.
- The Pre-climate switch keeps the state you chose until the car confirms it, so it no longer flips back and forth.
- Home Assistant now enforces the pre-climate duration: when the countdown ends and the car still reports pre-climate on, it sends the stop. (The car itself usually runs its standard 30 minutes whatever duration is sent.)
- **Pre-climate level** is marked as under testing: the API accepts it, but it is not confirmed that the car uses it.
- New **Remote engine** switch (start / stop), disabled by default.
- Safety: every remote command except "stop pre-climate" first re-reads the car and is refused while the car is moving.

## v1.13.0
- New buttons: **Flash lights**, **Honk**, **Honk and flash**, **Refresh data**.
- New **Pre-climate** switch (pre-heating / cooling). It shows what the car reports and refreshes until the car confirms after you switch it.
- New **Pre-climate level** (low / medium / high) and **Pre-climate duration** (1–30 min) controls, used by the switch and remembered across restarts.
- Remote engine start stays available as a service only.

## v1.12.1
- Fix: "Login required" was always on.
- Proper units and device classes for every numeric field: 12V voltage in V (was tenths of a volt), altitude in m, fuel in L, odometer and trip meters in km, speeds in km/h, temperatures in °C, charge time in min, days and hours to service.
- Periodic re-checks now run in the event loop (fixes a thread-safety error in the log).

## v1.12.0
- Log in again without removing the integration: the integration's menu → **Reconfigure**.
- Expired logins are detected (refused refresh token, or the car-data server rejecting the login twice) and Home Assistant shows its re-authentication notice, instead of silently keeping old data.
- New **Login required** problem sensor.

## v1.11.0
- Built-in **Open** (unavailable while data is stale), **Data stale**, **Bulb fault**, **Service due soon** and **Needs charging** problem sensors, with thresholds in the options.
- All "updated" fields are real timestamps; new **VIN** sensor.

## v1.10.3
- Lock and unlock now refresh the car's data until the new state is reported, so Home Assistant shows the change within seconds instead of at the next poll.
- Fixed the expected-state monitor, which compared against entity IDs that never matched.
