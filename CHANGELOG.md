# Changelog

## v3.3.0
- Card: the "updated" time at the top right is now a refresh button, without opening the pop-up.
- Card: Refresh shows that it was pressed (spinning icon, "Refreshing…") and ignores further presses until it is done.
- Card: haptic feedback in the mobile app on every tap, not only on the hold buttons.
- Card: in the maintenance pop-up, "Log in again" lines up with the right edge, like Refresh with the left.

## v3.2.0
Security:
- **Certificate checks are on.** All connections now verify the server. The car's own servers use a private Geely certificate that no system knows, so the integration carries that certificate and accepts only that one.
- New option **Check the car servers' certificate** (at login and in Configure, on by default). Geely's certificate expires on 28 June 2028. If it is renewed before an update is out, you can turn the check off to keep going; the README explains the risk.
- The password is hidden while you type it.

New:
- **More than one car:** adding the integration again takes the next car on the account, and every action has a **Car** field. With one car nothing changes. With two or more, an action without a car is refused instead of going to the wrong one.
- Card: hold buttons stay filled until you let go, and the command is sent when you do. Moving your finger away cancels it. The mobile app also gives haptic feedback.

Fixed:
- If the first refresh failed, the integration stayed without entities until Home Assistant was restarted.
- A failed address lookup made all entities unavailable; now only the address shows "Unavailable".
- Without a saved login the integration crashed instead of asking you to log in again.
- The "is the car driving?" check before a command now looks at the car the command is for.

## v3.1.2
Fixed:
- Decimal values from the car are rounded to 2 decimals in all sensors (the fuel level could show 26.800001 L, the trip meter 7376.3003 km). GPS coordinates keep all their digits.
- Card: litres show at most one decimal, and long text in the battery and fuel boxes no longer runs over the edge.

## v3.1.1
Changed:
- Card drawing matched to a real 2023 01 seen from above: hood edges, door and window sizes, charge port and fuel door positions. The fuel door is now drawn as its real outline instead of a circle.
- Open hood and open tailgate are shaded over the panel itself, inside the car outline.

New:
- Card options `photo: false` (show the built-in drawing even when a photo is uploaded) and `preview: open` (draw every door, window and flap open, for checking the drawing; nothing is sent to the car).

Fixed:
- Browsers and the mobile app now load the new card after every update, without clearing their cache.

## v3.1.0
New:
- **Your own car photo on the card:** upload a top-view photo in the integration's options (Configure → Car photo). The card trims transparent margins and fits it by the car's length, so open or folded mirrors both work. The photo stays private (signed links for signed-in users only). See "Your own car photo" in the README.

Changed:
- Built-in drawing: the windscreen follows the hood line, and no wheels (seen from straight above, the 01's 20" wheels sit under the body).

## v3.0.0
First public release for the Home Assistant Marketplace.

Breaking:
- **New domain `lynkco_01_nls`** (was `lynkco`), so this integration can be installed next to any other Lynk & Co integration. A car set up under `lynkco` moves over from **Add integration → Lynk & Co 01 (2023) · NLS → Import my car from the old version**: the login is copied (no new login), every entity keeps its entity ID, name, area, labels and history, and the old entry is removed.
- The card is now `type: custom:lynkco-01-nls-card` (was `custom:lynkco-card`).
- Actions are now `lynkco_01_nls.<action>` (for example `lynkco_01_nls.force_update_data`).

New:
- Smoother car drawing on the card: one continuous body outline, smooth hood line (also used over your own `image:`), rounded mirrors and rear window, high-quality antialiasing.
- Brand icon for the integration.
- README with pictures of the dashboard card and an upgrade guide.

Tested on a real 01 (2023): unlock from the card, door open shown within seconds, door closed and lock from the card.

## v2.0.1
- Card: the pop-ups show the car's name from the integration (they showed "Lynk & Co" when the card had no `name:`).
- Card: dates in the pop-ups follow the card's `language` option.

## v2.0.0
New:
- **Dashboard card** (`type: custom:lynkco-card`), loaded automatically by the integration. Top view of the car with every door, window, the hood, tailgate, front sunroof pane, tank flap and charge port in teal (closed) or red (open); battery and fuel with the car's own ranges; hold-to-confirm lock / unlock / lights / honk; pop-ups for controls, health and data age. See "Dashboard card" in the README.
- The car's **name** is asked during setup and can be changed later in the options (the card shows it).

Fixed:
- After a restart during the "dark hours" the integration now still fetches once, so its entities are no longer unavailable until the dark hours end.
- No more "blocking call" warning at startup.

Still under testing (unchanged from v1.14.0):
- Home Assistant ending a pre-climate run at its countdown, and whether the car uses the pre-climate level.

## v1.14.0
Tested:
- **Pre-climate ends** countdown sensor for runs started from Home Assistant.
- The Pre-climate switch keeps the state you chose until the car confirms it, so it no longer flips back and forth; switches return to the car's real state when it doesn't confirm within 3 minutes.
- New **Remote engine** switch (start / stop), disabled by default. Start and stop are each confirmed in about 20 seconds. Remote start only works with the **charging cable unplugged**.
- Safety: every remote command except "stop pre-climate" first re-reads the car and is refused while the car is moving.

Under testing:
- Home Assistant ends a pre-climate run when its countdown ends (sends the stop if the car still reports it on). The car itself runs its standard 30 minutes whatever duration is sent.
- **Pre-climate level** (low / medium / high): the API accepts it, but it is not confirmed that the car uses it (the official app always runs at 22 °C).
- The driving check uses speed (reliable) and the car's usage mode (only the "parked" value has been seen so far).

Good to know:
- The car allows about two remote starts (engine and pre-climate together) before it needs a key start or a drive.
- Pre-climate stops by itself when the cabin is already near 22 °C, so on a warm car it ends within seconds.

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
