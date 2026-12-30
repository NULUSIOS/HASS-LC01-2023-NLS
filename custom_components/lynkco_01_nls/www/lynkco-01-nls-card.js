/*
 * Lynk & Co car card — ships with the "Lynk & Co 01 (2023) · NLS" integration.
 *
 * type: custom:lynkco-01-nls-card
 * name: My car            (optional; the car does not send its nickname)
 * image: /local/car.png   (optional; a 600x375 top view, front to the left)
 * preview: open          (optional; draw everything open, for checking the drawing only)
 * photo: false           (optional; show the built-in drawing even if a photo was uploaded)
 * tank_size: 42           (litres; fuel % = litres / tank_size)
 * driver_side: left       (left = left-hand drive)
 * entry: <config entry id> (optional, when you have more than one car)
 * entities: { key: entity_id }  (optional overrides)
 */

const CARD_VERSION = "3.3.0";
const HOLD_MS = 1200;
const MOVE_PX = 10; // a finger that moves more than this is scrolling, not holding

// The Home Assistant app listens for "haptic" events; browsers can only vibrate.
const haptic = (type, ms) => {
  window.dispatchEvent(new CustomEvent("haptic", { detail: type }));
  const app = window.externalApp || window.externalAppV2 || window.webkit?.messageHandlers?.externalBus;
  if (!app && navigator.vibrate) navigator.vibrate(ms);
};

const TXT = {
  el: {
    home: "Σπίτι", away: "Εκτός", now: "τώρα", ago: "πριν",
    min: "′", hour: "ώ", day: "μ",
    battery: "Μπαταρία", fuel: "Καύσιμο", charging: "Φορτίζει", toFull: "ως πλήρης",
    plugged: "Καλώδιο συνδεδεμένο",
    locked: "Κλειδωμένο", unlocked: "Ξεκλείδωτο",
    lock: "Κλείδωμα", unlock: "Ξεκλείδωμα", flash: "Φώτα", honk: "Κόρνα",
    honkFlash: "Κόρνα + φώτα", refresh: "Ανανέωση", refreshing: "Ανανεώνεται…", refreshFailed: "Η ανανέωση απέτυχε", preclimate: "Προκλιματισμός",
    engine: "Κινητήρας", engineOn: "Κινητήρας σε λειτουργία", engineNote: "Χωρίς καλώδιο φόρτισης",
    endsIn: "Λήγει σε", duration: "Διάρκεια", level: "Ένταση (δοκιμαστικό)",
    cabin: "Καμπίνα", outside: "Έξω", health: "Υγεία", allOk: "Όλα OK",
    tyres: "Ελαστικά", oil: "Λάδι", washer: "Υγρό παρμπρίζ", service: "Σέρβις",
    bulbs: "Λάμπες", airbags: "Αερόσακοι", v12: "Μπαταρία 12V", coolant: "Ψυκτικό",
    odometer: "Οδόμετρο", consumption: "Μέση κατανάλωση", vin: "VIN",
    ok: "OK", check: "Έλεγχος!", normal: "Κανονικό", low: "Χαμηλό", fault: "Βλάβη!",
    days: "μέρες",
    connection: "Σύνδεση", loginNeeded: "Θέλει σύνδεση", staleData: "Παλιά δεδομένα",
    updated: "Ενημερώθηκε", locksWindows: "Κλειδαριές · Παράθυρα", charger: "Φορτιστής",
    position: "Θέση", maintenance: "Συντήρηση", autoRefresh: "Αυτόματη ανανέωση κάθε",
    hours: "ώρες", version: "Έκδοση", relogin: "Επανασύνδεση",
    holdHint: "Κράτα πατημένο",
    holdMore: "Κράτησε πατημένο μέχρι να γεμίσει η μπάρα",
    open: {
      door_driver: "Πόρτα οδηγού", door_driver_rear: "Πόρτα πίσω αριστερά",
      door_passenger: "Πόρτα συνοδηγού", door_passenger_rear: "Πόρτα πίσω δεξιά",
      win_driver: "Παράθυρο οδηγού", win_driver_rear: "Παράθυρο πίσω αριστερά",
      win_passenger: "Παράθυρο συνοδηγού", win_passenger_rear: "Παράθυρο πίσω δεξιά",
      sunroof: "Ηλιοροφή", hood: "Καπό", trunk: "Πορτμπαγκάζ", tank: "Τάπα ρεζερβουάρ",
    },
    bulbFault: "Βλάβη λάμπας", serviceIn: "Σέρβις σε", needsCharging: "Χρειάζεται φόρτιση",
    noCar: "Δεν βρέθηκε αυτοκίνητο Lynk & Co.",
  },
  en: {
    home: "Home", away: "Away", now: "now", ago: "",
    min: " min ago", hour: " h ago", day: " d ago",
    battery: "Battery", fuel: "Fuel", charging: "Charging", toFull: "to full",
    plugged: "Cable connected",
    locked: "Locked", unlocked: "Unlocked",
    lock: "Lock", unlock: "Unlock", flash: "Lights", honk: "Honk",
    honkFlash: "Honk + lights", refresh: "Refresh", refreshing: "Refreshing…", refreshFailed: "Refresh failed", preclimate: "Pre-climate",
    engine: "Engine", engineOn: "Engine running", engineNote: "Charging cable unplugged",
    endsIn: "Ends in", duration: "Duration", level: "Level (testing)",
    cabin: "Cabin", outside: "Outside", health: "Health", allOk: "All OK",
    tyres: "Tyres", oil: "Oil", washer: "Washer fluid", service: "Service",
    bulbs: "Bulbs", airbags: "Airbags", v12: "12V battery", coolant: "Coolant",
    odometer: "Odometer", consumption: "Avg consumption", vin: "VIN",
    ok: "OK", check: "Check!", normal: "Normal", low: "Low", fault: "Fault!",
    days: "days",
    connection: "Connection", loginNeeded: "Login needed", staleData: "Old data",
    updated: "Updated", locksWindows: "Locks · Windows", charger: "Charger",
    position: "Position", maintenance: "Maintenance", autoRefresh: "Auto refresh every",
    hours: "hours", version: "Version", relogin: "Log in again",
    holdHint: "Hold",
    holdMore: "Keep holding until the bar is full",
    open: {
      door_driver: "Driver door", door_driver_rear: "Rear left door",
      door_passenger: "Passenger door", door_passenger_rear: "Rear right door",
      win_driver: "Driver window", win_driver_rear: "Rear left window",
      win_passenger: "Passenger window", win_passenger_rear: "Rear right window",
      sunroof: "Sunroof", hood: "Hood", trunk: "Trunk", tank: "Tank flap",
    },
    bulbFault: "Bulb fault", serviceIn: "Service in", needsCharging: "Needs charging",
    noCar: "No Lynk & Co car found.",
  },
};

/* Parts of the car, in the 600x375 picture (front left, right side of the car at the top). */
const PARTS = {
  // Measured on a real 2023 01 photo fitted bumper-to-bumper (x 18 → 586).
  door_passenger: { side: "R", x1: 182, x2: 318 },
  door_passenger_rear: { side: "R", x1: 322, x2: 456 },
  door_driver: { side: "L", x1: 182, x2: 318 },
  door_driver_rear: { side: "L", x1: 322, x2: 456 },
  win_passenger: { side: "R", x1: 213, x2: 316 },
  win_passenger_rear: { side: "R", x1: 328, x2: 430 },
  win_driver: { side: "L", x1: 213, x2: 316 },
  win_driver_rear: { side: "L", x1: 328, x2: 430 },
};

const ENTITY_KEYS = {
  door_driver: "door_open_status_driver",
  door_driver_rear: "door_open_status_driver_rear",
  door_passenger: "door_open_status_passenger",
  door_passenger_rear: "door_open_status_passenger_rear",
  win_driver: "window_status_driver",
  win_driver_rear: "window_status_driver_rear",
  win_passenger: "window_status_passenger",
  win_passenger_rear: "window_status_passenger_rear",
  sunroof: "window_status_sunroof",
  hood: "door_engine_hood_status",
  trunk: "door_trunk_status",
  tank: "tank_flap_status",
};

const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const BAD = ["unknown", "unavailable", "", undefined, null];

class LynkCoCard extends HTMLElement {
  static getStubConfig() {
    return { tank_size: 42 };
  }

  setConfig(config) {
    this._config = { tank_size: 42, driver_side: "left", ...config };
    this._popup = null;
    this._render();
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || !this._map) this._loadMap();
    if (this._changed()) this._render();
  }

  connectedCallback() {
    this._tick = setInterval(() => {
      if (this._climateRunning() || this._popup === "info") this._render();
    }, 1000);
    this._agoTimer = setInterval(() => this._render(), 60000);
  }

  disconnectedCallback() {
    clearInterval(this._tick);
    clearInterval(this._agoTimer);
    this._popup = null;
    this._renderDialog("");
  }

  /* ---------- data ---------- */

  async _loadMap() {
    if (this._loading || !this._hass) return;
    this._loading = true;
    try {
      const res = await this._hass.callWS({ type: "lynkco_01_nls/entities" });
      const cars = res.cars || [];
      const car = cars.find((c) => c.entry_id === this._config.entry) || cars[0];
      this._version = res.version;
      this._car = car || null;
      this._map = { ...((car && car.entities) || {}), ...(this._config.entities || {}) };
      this._preparePhoto(car);
    } catch (e) {
      this._error = String(e && e.message ? e.message : e);
      this._map = { ...(this._config.entities || {}) };
    }
    this._loading = false;
    this._render(true);
  }

  /* The owner's photo from the integration options (not the `image:` card option).
     Placed by length: front bumper at x=18, rear bumper at x=586, centred on the car's
     axis, so open or folded mirrors only change how far it reaches up and down. */
  async _preparePhoto(car) {
    const version = car && car.image_version;
    if (this._config.image || this._config.photo === false || !version) {
      this._photo = null;
      return;
    }
    const key = `${car.entry_id}/${version}`;
    if (this._photo && this._photo.key === key && Date.now() < this._photo.expires) return;
    try {
      const signed = await this._hass.callWS({
        type: "auth/sign_path",
        path: `/api/lynkco_01_nls/car_image/${car.entry_id}/${version}`,
        expires: 86400,
      });
      const img = new Image();
      img.src = signed.path;
      await img.decode();
      const W = img.naturalWidth, H = img.naturalHeight;
      // Trim fully transparent margins.
      let box = { x: 0, y: 0, w: W, h: H };
      try {
        const c = document.createElement("canvas");
        c.width = W; c.height = H;
        const g = c.getContext("2d", { willReadFrequently: true });
        g.drawImage(img, 0, 0);
        const a = g.getImageData(0, 0, W, H).data;
        let x0 = W, y0 = H, x1 = -1, y1 = -1;
        for (let y = 0; y < H; y++) {
          const row = y * W * 4;
          for (let x = 0; x < W; x++) {
            if (a[row + x * 4 + 3] > 24) {
              if (x < x0) x0 = x; if (x > x1) x1 = x;
              if (y < y0) y0 = y; if (y > y1) y1 = y;
            }
          }
        }
        if (x1 >= x0 && y1 >= y0) box = { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
      } catch (e) { /* keep the whole image */ }
      const s = 568 / box.w;
      this._photo = {
        key,
        expires: Date.now() + 23 * 3600 * 1000,
        url: signed.path,
        x: 18 - box.x * s,
        y: 187 - (box.y + box.h / 2) * s,
        w: W * s,
        h: H * s,
        ratio: box.w / box.h,
      };
    } catch (e) {
      console.warn("lynkco-01-nls-card: car photo not loaded", e);
      this._photo = null;
    }
    this._render(true);
  }

  _id(key) {
    return this._map && this._map[key];
  }

  _st(key) {
    const id = this._id(key);
    return id && this._hass ? this._hass.states[id] : undefined;
  }

  _v(key) {
    const s = this._st(key);
    return s ? s.state : undefined;
  }

  _num(key) {
    const v = parseFloat(this._v(key));
    return isNaN(v) ? null : Math.round(v * 100) / 100; // no 26.800001
  }

  _changed() {
    if (!this._map || !this._hass) return false;
    const sig = Object.values(this._map)
      .map((id) => {
        const s = this._hass.states[id];
        return s ? s.state + s.last_updated : "-";
      })
      .join("|");
    if (sig === this._sig) return false;
    this._sig = sig;
    return true;
  }

  get _t() {
    const lang =
      this._config?.language || (this._hass && (this._hass.locale?.language || this._hass.language)) || "en";
    return TXT[String(lang).slice(0, 2)] || TXT.en;
  }

  _state(part) {
    // preview: open shows every door, window and flap open (for checking the
    // drawing); it does not change anything on the car.
    if (this._config.preview === "open") return "open";
    const v = this._v(ENTITY_KEYS[part]);
    if (BAD.includes(v) || /UNKNOWN/i.test(v)) return "unknown";
    return /CLOSED/i.test(v) ? "closed" : "open";
  }

  _carName() {
    return this._config.name || (this._car && this._car.title) || "Lynk & Co";
  }

  _climateRunning() {
    return this._v("preclimate_switch") === "on";
  }

  _engineRunning() {
    return this._v("remote_engine_switch") === "on";
  }

  _ago(iso) {
    const t = this._t;
    if (BAD.includes(iso)) return "—";
    const m = Math.floor((Date.now() - new Date(iso)) / 60000);
    if (isNaN(m)) return "—";
    if (m < 1) return t.now;
    const pre = t.ago ? t.ago + " " : "";
    if (m < 60) return pre + m + t.min;
    if (m < 1440) return pre + Math.floor(m / 60) + t.hour;
    return pre + Math.floor(m / 1440) + t.day;
  }

  _time(iso) {
    if (BAD.includes(iso)) return "—";
    const d = new Date(iso);
    if (isNaN(d)) return "—";
    const lang = this._config?.language || this._hass?.locale?.language || "en";
    const today = new Date().toDateString() === d.toDateString();
    return today
      ? d.toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", hour12: false })
      : d.toLocaleString(lang, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: false });
  }

  _old(iso) {
    if (BAD.includes(iso)) return true;
    const hours = (Date.now() - new Date(iso)) / 3600000;
    return hours > 24;
  }

  /* ---------- actions ---------- */

  _call(domain, service, key, data = {}) {
    const id = this._id(key);
    if (!id) return;
    this._hass.callService(domain, service, { entity_id: id, ...data });
  }

  /* Shows that the press was taken (spinning icon + haptic) until Home Assistant
     has asked the car's cloud. Further presses are ignored meanwhile. */
  async _refresh() {
    const id = this._id("button_refresh_data");
    if (!id || this._refreshing) return;
    this._refreshing = true;
    this._refreshFailed = false;
    haptic("light", 20);
    this._render(true);
    const started = Date.now();
    let ok = true;
    try {
      await this._hass.callService("button", "press", { entity_id: id });
    } catch (e) {
      ok = false; // Home Assistant shows the error itself
    }
    // Keep it visible for a moment even when the answer comes at once.
    await new Promise((done) => setTimeout(done, Math.max(0, 700 - (Date.now() - started))));
    this._refreshing = false;
    this._refreshFailed = !ok;
    haptic(ok ? "success" : "failure", ok ? 20 : 80);
    this._render(); // not forced: while a button is held, its release redraws the card
  }

  _do(action) {
    switch (action) {
      case "lock": return this._call("lock", "lock", "locks");
      case "unlock": return this._call("lock", "unlock", "locks");
      case "flash": return this._call("button", "press", "button_flash_lights");
      case "honk": return this._call("button", "press", "button_honk");
      case "honk_flash": return this._call("button", "press", "button_honk_flash");
      case "refresh": return this._refresh();
      case "climate":
        return this._call("switch", this._climateRunning() ? "turn_off" : "turn_on", "preclimate_switch");
      case "engine":
        return this._call("switch", this._engineRunning() ? "turn_off" : "turn_on", "remote_engine_switch");
      case "relogin":
        history.pushState(null, "", "/config/integrations/integration/lynkco_01_nls");
        window.dispatchEvent(new CustomEvent("location-changed"));
        return;
    }
  }

  _bind(root) {
    root.querySelectorAll("[data-hold]").forEach((el) => {
      // Hold until the bar is full: the button then stays filled until it is
      // released, and only the release sends the command. Moving away (or
      // scrolling) at any point cancels it.
      let press = null;
      const end = () => {
        clearTimeout(press.timer);
        press = null;
        el.classList.remove("holding", "full");
        this._holding = false;
        this._render(true);
      };
      el.addEventListener("pointerdown", (ev) => {
        if (press || ev.button > 0) return;
        this._holding = true;
        el.classList.add("holding");
        press = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, t: Date.now(), full: false };
        press.timer = setTimeout(() => {
          press.full = true;
          el.classList.add("full");
          haptic("medium", 40);
        }, HOLD_MS);
      });
      el.addEventListener("pointermove", (ev) => {
        if (!press || ev.pointerId !== press.id) return;
        if (Math.abs(ev.clientX - press.x) > MOVE_PX || Math.abs(ev.clientY - press.y) > MOVE_PX) end();
      });
      el.addEventListener("pointerup", (ev) => {
        if (!press || ev.pointerId !== press.id) return;
        const { full, t } = press;
        if (full) {
          haptic("success", 20);
          this._do(el.dataset.hold);
        } else if (Date.now() - t > 80) {
          this.dispatchEvent(
            new CustomEvent("hass-notification", {
              detail: { message: this._t.holdMore },
              bubbles: true,
              composed: true,
            })
          );
        }
        end();
      });
      ["pointerleave", "pointercancel"].forEach((type) =>
        el.addEventListener(type, (ev) => {
          if (press && ev.pointerId === press.id) end();
        })
      );
      el.addEventListener("contextmenu", (e) => e.preventDefault());
    });
    root.querySelectorAll("[data-tap]").forEach((el) => {
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const a = el.dataset.tap;
        if (a !== "refresh") haptic("light", 20); // refresh gives its own
        if (a === "car") this._popup = "car";
        else if (a === "info") this._popup = "info";
        else if (a === "close") this._popup = null;
        else this._do(a);
        this._render(true);
      });
    });
    const backdrop = root.querySelector(".backdrop");
    if (backdrop)
      backdrop.addEventListener("click", (ev) => {
        if (ev.target === backdrop) {
          this._popup = null;
          this._render(true);
        }
      });
    const slider = root.querySelector("input[type=range]");
    if (slider) {
      slider.addEventListener("pointerdown", () => (this._busy = true));
      slider.addEventListener("input", () => {
        root.querySelector(".dur-val").textContent = slider.value + "′";
      });
      slider.addEventListener("change", () => {
        this._busy = false;
        this._call("number", "set_value", "climate_minutes", { value: Number(slider.value) });
      });
    }
    const sel = root.querySelector("select");
    if (sel)
      sel.addEventListener("change", () =>
        this._call("select", "select_option", "climate_level", { option: sel.value })
      );
  }

  /* ---------- drawing ---------- */

  _carSvg() {
    const L = this._config.driver_side !== "right";
    // Which picture edge is the driver's: bottom for left-hand drive.
    const sideY = (side) => {
      const driverBottom = L;
      const isDriver = side === "L";
      return isDriver === driverBottom ? "B" : "T";
    };
    const out = [];
    for (const [part, g] of Object.entries(PARTS)) {
      const st = this._state(part);
      const edge = sideY(g.side);
      const isDoor = part.startsWith("door");
      if (isDoor) {
        const y = edge === "T" ? 74 : 296;
        if (st === "open") {
          const pts =
            edge === "T"
              ? `${g.x1},${y + 5} ${g.x2},${y + 5} ${g.x2 - 12},${y - 50} ${g.x1 + 4},${y - 10}`
              : `${g.x1},${y} ${g.x2},${y} ${g.x2 - 12},${y + 56} ${g.x1 + 4},${y + 16}`;
          out.push(`<polygon class="bad" points="${pts}"/>`);
        } else {
          out.push(`<rect class="${st === "closed" ? "okf" : "unk"}" x="${g.x1}" y="${y}" width="${g.x2 - g.x1}" height="5" rx="2.5"/>`);
        }
      } else {
        const y = edge === "T" ? 87 : 281;
        out.push(
          st === "open"
            ? `<rect class="bad" x="${g.x1}" y="${y - 2}" width="${g.x2 - g.x1}" height="10" rx="4"/>`
            : `<rect class="${st === "closed" ? "ok thin" : "unk thin"}" x="${g.x1}" y="${y}" width="${g.x2 - g.x1}" height="7" rx="3.5"/>`
        );
      }
    }
    const cls = (part) => ({ open: "bad", closed: "ok", unknown: "unk" }[this._state(part)]);
    // Sunroof: only the front pane opens; the rear pane is fixed glass.
    const sr = this._state("sunroof");
    out.push(
      sr === "open"
        ? `<rect class="badfill" x="266" y="133" width="90" height="106" rx="8"/>`
        : `<rect class="${cls("sunroof")}" x="266" y="133" width="90" height="106" rx="8"/>`
    );
    // Hood and tailgate.
    out.push(
      this._state("hood") === "open"
        ? `<path class="badfill" d="M95 89 L169 89 C150 104 133.5 140 133.5 187 C133.5 234 150 270 169 285 L95 285 C52 281 30 250 27 187 C30 124 52 93 95 89 Z"/>`
        : `<path class="${cls("hood")}" d="M169 89 C150 104 133.5 140 133.5 187 C133.5 234 150 270 169 285"/>`
    );
    out.push(
      this._state("trunk") === "open"
        ? `<path class="badfill" d="M495 100 L570 100 Q597 187 570 274 L495 274 Z"/>`
        : `<path class="${cls("trunk")}" d="M570 98 Q598 187 570 280"/>`
    );
    // Tank flap: rear, passenger side. Charge port: front, driver side (cable state only).
    // Fuel door outline as it shows in a top view (long and thin, on the rear
    // fender); mirrored to the other side when the driver sits on the right.
    const tankD = "M469 71.8 C478 71 500 72.5 507 75.5 C509.5 77 507.5 78.6 503 78.6 C490 78.6 475 77.2 469 75.6 C466 74.6 466 72.4 469 71.8 Z";
    const tankT = L ? "" : ` transform="translate(0 374) scale(1 -1)"`;
    out.push(
      this._state("tank") === "open"
        ? `<path class="badfill"${tankT} d="${tankD}"/>`
        : `<path class="${cls("tank")} thin"${tankT} d="${tankD}"/>`
    );
    const cable = this._v("charger_connection_status");
    const charging = /charg/i.test(this._v("charge_state") || "") && !/idle|not/i.test(this._v("charge_state") || "");
    const plugged = cable && !/disconnect|not/i.test(cable) && !BAD.includes(cable);
    const portY = L ? 290 : 74;
    out.push(
      `<rect class="${this._config.preview === "open" ? "badfill" : charging ? "port charging" : plugged ? "port on" : "port"}" x="158" y="${portY}" width="16" height="10" rx="3"/>`
    );
    return out.join("");
  }

  _defaultCar() {
    // Our own simple drawing, same size and position as a 600x375 photo.
    // No wheels: seen from straight above, the 01's 20" wheels sit under the body.
    return `
      <g class="draw">
        <path class="body" d="M18 187 C18 110 40 70 90 70 C250 70 440 68 530 74 C574 77 588 104 588 187 C588 270 574 297 530 300 C440 306 250 304 90 304 C40 304 18 264 18 187 Z"/>
        <path class="glass" d="M250 86 C222 85 194 87 169 89 C150 104 133.5 140 133.5 187 C133.5 234 150 270 169 285 C194 287 222 289 250 288 Z"/>
        <path class="roof" d="M250 86 C340 87 440 89 518 92 C534 130 536 160 536 187 C536 214 534 244 518 282 C440 285 340 287 250 288 Z"/>
        <rect class="pane" x="360" y="133" width="82" height="106" rx="8"/>
        <rect class="pane" x="266" y="133" width="90" height="106" rx="8"/>
        <path class="glass" d="M518 92 C552 99 566 136 566 187 C566 238 552 275 518 282 C534 244 536 214 536 187 C536 160 534 130 518 92 Z"/>
        <rect class="mirror" x="199" y="56" width="12" height="19" rx="6" transform="rotate(38 205 70)"/><rect class="mirror" x="199" y="299" width="12" height="19" rx="6" transform="rotate(-38 205 304)"/>
        <path class="lamp" d="M34 118 C40 100 54 88 78 83"/><path class="lamp" d="M34 256 C40 274 54 286 78 291"/>
      </g>`;
  }

  _ring(pct, color) {
    const r = 20, c = 2 * Math.PI * r;
    const p = pct == null ? 0 : Math.max(0, Math.min(100, pct));
    return `<svg viewBox="0 0 50 50" class="ring" aria-hidden="true">
      <circle cx="25" cy="25" r="${r}" class="track"/>
      <circle cx="25" cy="25" r="${r}" style="stroke:${color}" class="val"
        stroke-dasharray="${((p / 100) * c).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 25 25)"/>
      <text x="25" y="29.5" text-anchor="middle">${pct == null ? "—" : Math.floor(pct)}</text></svg>`;
  }

  /* ---------- problems ---------- */

  _problems() {
    const t = this._t;
    const list = [];
    if (this._v("login_required") === "on") list.push(["red", t.loginNeeded]);
    if (this._v("data_stale") === "on") list.push(["orange", t.staleData]);
    for (const part of Object.keys(ENTITY_KEYS)) {
      if (this._state(part) === "open") list.push(["red", t.open[part]]);
    }
    if (this._v("bulb_fault") === "on") list.push(["orange", t.bulbFault]);
    if (this._v("service_due_soon") === "on") {
      const d = this._num("days_to_service");
      list.push(["orange", d != null ? `${t.serviceIn} ${d} ${t.days}` : t.service]);
    }
    if (this._v("needs_charging") === "on") list.push(["orange", t.needsCharging]);
    return list;
  }

  _health() {
    const t = this._t;
    const rows = [];
    const tyres = ["driver_front_tyre_pressure", "passenger_front_tyre_pressure", "driver_rear_tyre_pressure", "passenger_rear_tyre_pressure"]
      .map((k) => this._v(k)).filter((v) => v !== undefined);
    if (tyres.length) {
      const bad = tyres.filter((v) => v !== "NO_WARNING" && !BAD.includes(v));
      rows.push([t.tyres, bad.length ? t.check : t.ok, bad.length ? "bad" : "good"]);
    }
    const oilL = this._v("engine_oil_level_status"), oilP = this._v("engine_oil_pressure_status");
    if (oilL !== undefined) {
      const good = /NORMAL/.test(oilL || "") && (oilP === undefined || /NORMAL/.test(oilP || ""));
      rows.push([t.oil, good ? t.normal : t.check, good ? "good" : "bad"]);
    }
    const w = this._v("washer_fluid_level_status");
    if (w !== undefined) rows.push([t.washer, /NORMAL/.test(w) ? t.normal : t.low, /NORMAL/.test(w) ? "good" : "warn"]);
    const sw = this._v("service_warning_status") || "";
    const days = this._num("days_to_service"), km = this._num("distance_to_service");
    if (days != null || km != null) {
      const txt = [days != null ? `${days} ${t.days}` : null, km != null ? `${(km / 1000).toFixed(1)}k km` : null].filter(Boolean).join(" · ");
      rows.push([t.service, txt, /ALMOST/.test(sw) ? "warn" : /NO_WARNING|NORMAL/.test(sw) || !sw ? "" : "bad"]);
    }
    const bulb = this._v("bulb_fault");
    if (bulb !== undefined) rows.push([t.bulbs, bulb === "on" ? t.fault : t.ok, bulb === "on" ? "warn" : "good"]);
    const srs = this._v("srs_status");
    if (srs !== undefined) {
      const good = srs === "SRS_STATUS_NOT_DEPLOYED";
      rows.push([t.airbags, good ? t.ok : String(srs).replace("SRS_STATUS_", "").toLowerCase(), good ? "good" : "bad"]);
    }
    const v12 = this._num("12v_battery_voltage");
    if (v12 != null) rows.push([t.v12, `${v12.toFixed(1)} V`, v12 < 11.8 ? "bad" : v12 < 12.3 ? "warn" : "good"]);
    const cool = this._num("engine_coolant_temperature");
    if (cool != null) rows.push([t.coolant, `${Math.round(cool)} °C`, ""]);
    const odo = this._num("odometer");
    if (odo != null) rows.push([t.odometer, `${Math.round(odo).toLocaleString()} km`, ""]);
    const cons = this._num("fuel_avg_consumption");
    if (cons != null) rows.push([t.consumption, `${cons} L/100 km`, ""]);
    const vin = this._v("vin");
    if (vin && !BAD.includes(vin)) rows.push([t.vin, vin, "mono"]);
    return rows;
  }

  /* ---------- render ---------- */

  _render(force) {
    if (!this._config) return;
    if (!force && (this._holding || this._busy)) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const root = this.shadowRoot;
    const t = this._t;

    if (!this._hass || !this._map) {
      root.innerHTML = `<ha-card><div style="padding:16px">…</div></ha-card>`;
      return;
    }
    if (!this._id("locks") && !this._id("battery")) {
      root.innerHTML = `<ha-card><div style="padding:16px">${esc(t.noCar)} ${esc(this._error || "")}</div></ha-card>`;
      return;
    }

    const name = this._carName();
    const tracker = this._v("vehicle_tracker");
    const home = tracker === "home";
    const where = tracker === undefined ? "" : home ? t.home : tracker === "not_home" ? t.away : tracker;
    const stale = this._v("data_stale") === "on";
    const lastIso = this._v("last_updated_by_car");

    const batt = this._num("battery");
    const fuelL = this._num("fuel_level");
    const tank = Number(this._config.tank_size) || 42;
    const fuelPct = fuelL == null ? null : Math.floor((fuelL / tank) * 100);
    const bKm = this._num("battery_distance"), fKm = this._num("fuel_distance");
    const cs = this._v("charge_state") || "";
    const charging = /charg/i.test(cs) && !/idle|not/i.test(cs);
    const cable = this._v("charger_connection_status");
    const plugged = cable && !BAD.includes(cable) && !/disconnect|not/i.test(cable);
    const ttf = this._num("time_until_charged");
    let battSub = bKm != null ? `${bKm} km` : "";
    if (charging) battSub = `${t.charging}${ttf ? ` · ${Math.floor(ttf / 60)}:${String(Math.round(ttf % 60)).padStart(2, "0")} ${t.toFull}` : ""}`;
    else if (plugged) battSub = `${battSub} · <ha-icon icon="mdi:power-plug"></ha-icon>`;

    const problems = this._problems();
    const locked = this._v("locks") === "locked";
    const unlocked = this._v("locks") === "unlocked";

    // Climate strip
    const cab = this._num("interior_temperature"), ext = this._num("exterior_temperature");
    let chip = `<span class="chip" data-tap="car"><ha-icon icon="mdi:fan"></ha-icon>${t.preclimate}</span>`;
    if (this._climateRunning()) {
      const ends = this._v("climate_ends");
      let txt = t.preclimate;
      if (!BAD.includes(ends)) {
        const s = Math.max(0, Math.round((new Date(ends) - Date.now()) / 1000));
        txt = `${t.endsIn} ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
      }
      chip = `<span class="chip active" data-tap="car"><ha-icon icon="mdi:fan"></ha-icon>${txt}</span>`;
    } else if (this._engineRunning()) {
      chip = `<span class="chip active" data-tap="car"><ha-icon icon="mdi:engine"></ha-icon>${t.engineOn}</span>`;
    }

    const canRefresh = !!this._id("button_refresh_data");
    const img = this._config.image;
    const holdBtn = (action, icon, label, on, cls = "", fill = "") => `
      <div class="hb ${fill} ${on ? "on " + cls : ""}" data-hold="${action}" role="button" aria-label="${esc(label)}" title="${esc(t.holdHint)}">
        <span class="fill"></span><ha-icon icon="${icon}"></ha-icon></div>`;

    let popup = "";
    if (this._popup === "car") popup = this._carPopup();
    if (this._popup === "info") popup = this._infoPopup(lastIso);

    root.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="hd">
          <span class="nm" data-tap="info" role="button">${esc(name)} <ha-icon icon="mdi:chevron-down"></ha-icon></span>
          <span class="sub ${stale || this._refreshFailed ? "stale" : ""} ${canRefresh ? "rf" : ""}" ${canRefresh ? `data-tap="refresh" role="button" aria-label="${esc(t.refresh)}" title="${esc(t.refresh)}"` : ""}>
            ${where ? `<ha-icon icon="${home ? "mdi:home" : "mdi:map-marker"}" class="${home ? "home" : ""}"></ha-icon>${esc(where)} · ` : ""}${esc(this._refreshing ? t.refreshing : this._refreshFailed ? t.refreshFailed : this._ago(lastIso))}
            ${canRefresh ? `<ha-icon icon="mdi:refresh" class="${this._refreshing ? "spin" : ""}"></ha-icon>` : ""}
          </span>
        </div>
        <div class="car" data-tap="car" role="button">
          <svg viewBox="0 0 600 375" aria-hidden="true">
            ${img
              ? `<image href="${esc(img)}" x="0" y="0" width="600" height="375"/>`
              : this._photo
                ? `<image href="${esc(this._photo.url)}" x="${this._photo.x.toFixed(2)}" y="${this._photo.y.toFixed(2)}" width="${this._photo.w.toFixed(2)}" height="${this._photo.h.toFixed(2)}" preserveAspectRatio="none"/>`
                : this._defaultCar()}
            ${this._carSvg()}
          </svg>
        </div>
        <div class="problems">${problems
          .map(([c, txt]) => `<span class="${c}">${esc(txt)}</span>`)
          .join('<span class="dot">·</span>')}</div>
        <div class="gauges">
          <div class="g">${this._ring(batt, "var(--lc-teal)")}<div><div class="gt"><ha-icon icon="mdi:lightning-bolt"></ha-icon>${t.battery}</div><div class="gv">${battSub}</div></div></div>
          <div class="g">${this._ring(fuelPct, "var(--lc-blue)")}<div><div class="gt"><ha-icon icon="mdi:gas-station"></ha-icon>${t.fuel}</div><div class="gv">${fKm != null ? fKm + " km" : ""}${fuelL != null ? ` <small>· ${Math.round(fuelL * 10) / 10} L</small>` : ""}</div></div></div>
        </div>
        <div class="btns">
          <div>${holdBtn("lock", "mdi:lock", t.lock, locked, "green", "f-green")}<div class="lb">${locked ? t.locked : "&nbsp;"}</div></div>
          <div>${holdBtn("unlock", "mdi:lock-open-variant", t.unlock, unlocked, "orange", "f-orange")}<div class="lb">${unlocked ? t.unlocked : "&nbsp;"}</div></div>
          <div>${holdBtn("flash", "mdi:car-light-high", t.flash, false)}<div class="lb">&nbsp;</div></div>
          <div>${holdBtn("honk", "mdi:bullhorn", t.honk, false)}<div class="lb">&nbsp;</div></div>
        </div>
        <div class="climate">
          <span>${cab != null ? `<ha-icon icon="mdi:car-seat"></ha-icon>${Math.round(cab)}°` : ""}${ext != null ? ` · ${t.outside} ${Math.round(ext)}°` : ""}</span>
          ${this._id("preclimate_switch") ? chip : ""}
        </div>
      </ha-card>`;
    this._bind(root);
    this._renderDialog(popup);
  }

  /* Pop-ups live on the page itself, not inside the card: a theme that gives
     cards a glass effect (backdrop-filter) would trap a fixed overlay inside
     the card's frame. They copy the card's own look so they match the theme. */
  _renderDialog(html) {
    if (!html) {
      if (this._dlg) {
        this._dlg.remove();
        this._dlg = null;
        document.removeEventListener("keydown", this._onKey);
      }
      return;
    }
    if (!this._dlg) {
      this._dlg = document.createElement("div");
      this._dlg.attachShadow({ mode: "open" });
      document.body.appendChild(this._dlg);
      this._onKey = (ev) => {
        if (ev.key === "Escape") {
          this._popup = null;
          this._render(true);
        }
      };
      document.addEventListener("keydown", this._onKey);
    }
    const host = getComputedStyle(this);
    const card = this.shadowRoot && this.shadowRoot.querySelector("ha-card");
    const cs = card ? getComputedStyle(card) : null;
    const vars = [
      "--primary-text-color", "--secondary-text-color", "--secondary-background-color",
      "--divider-color", "--primary-color", "--card-background-color", "--ha-card-background",
    ]
      .map((v) => [v, host.getPropertyValue(v)])
      .filter(([, val]) => val && val.trim())
      .map(([v, val]) => `${v}:${val.trim()};`)
      .join("");
    let sheet = "";
    if (cs) {
      const bg = cs.backgroundColor && cs.backgroundColor !== "rgba(0, 0, 0, 0)" ? cs.backgroundColor : "";
      sheet = [
        bg ? `background-color:${bg};` : "",
        cs.backgroundImage && cs.backgroundImage !== "none" ? `background-image:${cs.backgroundImage};` : "",
        cs.backdropFilter && cs.backdropFilter !== "none"
          ? `backdrop-filter:${cs.backdropFilter};-webkit-backdrop-filter:${cs.backdropFilter};`
          : "backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);",
        cs.borderTopWidth !== "0px" ? `border:${cs.borderTopWidth} ${cs.borderTopStyle} ${cs.borderTopColor};` : "",
        cs.boxShadow && cs.boxShadow !== "none" ? `box-shadow:${cs.boxShadow};` : "",
      ].join("");
    }
    const radius = cs ? cs.borderTopLeftRadius : "16px";
    this._dlg.style.cssText = `position:relative;z-index:9;${vars}font-family:${host.fontFamily};color:${host.color};`;
    const root = this._dlg.shadowRoot;
    root.innerHTML = `<style>${STYLE}
      .sheet { ${sheet} --lc-radius:${radius}; }</style>${html}`;
    this._bind(root);
    // On wider screens, open the window over the card itself, same width.
    const el = root.querySelector(".sheet");
    if (el && window.innerWidth > 600) {
      const r = this.getBoundingClientRect();
      const w = Math.min(420, Math.max(320, r.width));
      el.style.position = "absolute";
      el.style.width = w + "px";
      el.style.maxWidth = "none";
      const h = el.offsetHeight;
      const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi));
      el.style.left = clamp(r.left + r.width / 2 - w / 2, 12, window.innerWidth - w - 12) + "px";
      el.style.top = clamp(r.top, 12, Math.max(12, window.innerHeight - h - 12)) + "px"; // starts where the card starts
    }
  }

  _carPopup() {
    const t = this._t;
    const mins = this._num("climate_minutes");
    const lvl = this._st("climate_level");
    const hb = (action, icon, label, on, note) => `
      <div class="pb ${["climate", "engine"].includes(action) ? (on ? "f-red" : "f-green") : ""} ${on ? "on green" : ""}" data-hold="${action}" role="button">
        <span class="fill"></span><ha-icon icon="${icon}"></ha-icon>
        <div><div>${esc(label)}</div>${note ? `<small>${esc(note)}</small>` : ""}</div></div>`;
    let climateNote = mins != null ? `${mins}′` : "";
    if (this._climateRunning()) {
      const ends = this._v("climate_ends");
      if (!BAD.includes(ends)) {
        const s = Math.max(0, Math.round((new Date(ends) - Date.now()) / 1000));
        climateNote = `${t.endsIn} ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
      }
    }
    const health = this._health();
    return `
      <div class="backdrop"><div class="sheet">
        <div class="sh"><span>${esc(this._carName())}</span><ha-icon icon="mdi:close" data-tap="close" role="button"></ha-icon></div>
        <div class="pgrid">
          ${this._id("button_honk_flash") ? hb("honk_flash", "mdi:car-search", t.honkFlash, false, "") : ""}
          ${this._id("button_refresh_data") ? `<div class="pb" data-tap="refresh" role="button"><ha-icon icon="mdi:refresh" class="${this._refreshing ? "spin" : ""}"></ha-icon><div><div>${t.refresh}</div><small>${esc(this._refreshing ? t.refreshing : this._refreshFailed ? t.refreshFailed : this._ago(this._v("last_updated_by_car")))}</small></div></div>` : ""}
          ${this._id("preclimate_switch") ? hb("climate", "mdi:fan", t.preclimate, this._climateRunning(), climateNote) : ""}
          ${this._id("remote_engine_switch") ? hb("engine", "mdi:engine", t.engine, this._engineRunning(), this._engineRunning() ? t.engineOn : t.engineNote) : ""}
        </div>
        ${mins != null ? `<div class="row"><span>${t.duration}</span><span class="dur"><input type="range" min="1" max="30" step="1" value="${mins}"><b class="dur-val">${mins}′</b></span></div>` : ""}
        ${lvl ? `<div class="row"><span>${t.level}</span><select>${(lvl.attributes.options || []).map((o) => `<option ${o === lvl.state ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>` : ""}
        <div class="sec">${t.health}</div>
        ${health.map(([k, v, c]) => `<div class="row"><span>${esc(k)}</span><span class="${c}">${esc(v)}</span></div>`).join("")}
      </div></div>`;
  }

  _infoPopup(lastIso) {
    const t = this._t;
    const login = this._v("login_required") === "on";
    const stale = this._v("data_stale") === "on";
    const conn = login ? [t.loginNeeded, "bad"] : stale ? [t.staleData, "warn"] : [t.ok, "good"];
    const rows = [
      [t.updated, lastIso],
      [t.locksWindows, this._v("door_lock_updated") ?? this._v("window_status_updated")],
      [t.battery, this._v("battery_updated")],
      [t.fuel, this._v("fuel_updated")],
      [t.charger, this._v("charger_updated")],
      [t.position, this._v("position_updated")],
      [t.maintenance, this._v("maintenance_status_updated")],
    ].filter(([, v]) => v !== undefined);
    const scan = this._car && this._car.scan_minutes;
    return `
      <div class="backdrop"><div class="sheet">
        <div class="sh"><span>${esc(this._carName())}</span><ha-icon icon="mdi:close" data-tap="close" role="button"></ha-icon></div>
        <div class="row"><span>${t.connection}</span><span class="${conn[1]}">${conn[0]}</span></div>
        ${rows.map(([k, v]) => `<div class="row"><span>${esc(k)}</span><span class="${this._old(v) ? "warn" : ""}">${esc(this._time(v))}</span></div>`).join("")}
        ${scan ? `<div class="row"><span>${t.autoRefresh}</span><span>${scan >= 60 ? scan / 60 + " " + t.hours : scan + "′"}</span></div>` : ""}
        <div class="row"><span>${t.version}</span><span>${esc(this._version || CARD_VERSION)}</span></div>
        <div class="pgrid">
          <div class="pb" data-tap="refresh" role="button"><ha-icon icon="mdi:refresh" class="${this._refreshing ? "spin" : ""}"></ha-icon><div>${this._refreshing ? t.refreshing : t.refresh}</div></div>
          <div class="pb end ${login ? "on orange" : ""}" data-tap="relogin" role="button"><ha-icon icon="mdi:login"></ha-icon><div>${t.relogin}</div></div>
        </div>
      </div></div>`;
  }
}

const STYLE = `
  :host { --lc-teal:#4fd1a5; --lc-blue:#6aa0ff; --lc-red:#ff5a52; --lc-orange:#ffa726; --lc-green:#66bb6a; }
  ha-card { padding:14px 14px 12px; position:relative; overflow:hidden; }
  ha-icon { --mdc-icon-size:18px; }
  .hd { display:flex; justify-content:space-between; align-items:center; gap:8px; }
  .nm { font-size:17px; font-weight:500; cursor:pointer; display:flex; align-items:center; gap:2px; }
  .nm ha-icon { --mdc-icon-size:18px; color:var(--secondary-text-color); }
  .sub { font-size:12px; color:var(--secondary-text-color); display:flex; align-items:center; gap:3px; white-space:nowrap; }
  .sub ha-icon { --mdc-icon-size:15px; } .sub ha-icon.home { color:var(--lc-green); }
  .sub.rf { background:var(--secondary-background-color); border-radius:12px; padding:4px 9px; margin:-2px 0; cursor:pointer;
    user-select:none; -webkit-user-select:none; -webkit-tap-highlight-color:transparent; }
  .sub.rf:active, .pb[data-tap]:active, .chip:active { filter:brightness(1.35); }
  .spin { animation:lc-spin 0.9s linear infinite; }
  @keyframes lc-spin { to { transform:rotate(360deg); } }
  .sub.stale { color:var(--lc-orange); }
  .car { margin:2px -6px 0; cursor:pointer; -webkit-tap-highlight-color:transparent; }
  .car svg { width:100%; display:block; shape-rendering:geometricPrecision; }
  .car svg path, .car svg rect, .car svg circle, .car svg polygon { stroke-linejoin:round; stroke-linecap:round; }
  .ok { fill:none; stroke:var(--lc-teal); stroke-width:3; opacity:.85; }
  .ok.thin, .unk.thin { stroke-width:2; }
  .okf { fill:var(--lc-teal); opacity:.9; }
  .unk { fill:none; stroke:var(--secondary-text-color); stroke-width:2; opacity:.5; }
  rect.unk:not(.thin) { fill:var(--secondary-text-color); stroke:none; }
  .bad { fill:var(--lc-red); opacity:.95; } circle.bad, path.bad { fill:none; stroke:var(--lc-red); stroke-width:4; }
  rect.bad.thin { fill:var(--lc-red); stroke:none; }
  .badfill { fill:var(--lc-red); opacity:.45; stroke:var(--lc-red); stroke-width:2; }
  .port { fill:none; stroke:var(--lc-teal); stroke-width:2; opacity:.85; }
  .port.on { fill:var(--lc-teal); opacity:1; } .port.charging { fill:var(--lc-teal); stroke:var(--lc-teal); opacity:1; animation:pulse 1.6s infinite; }
  @keyframes pulse { 50% { opacity:.35; } }
  .draw .body { fill:#2f4f9e; stroke:#1d2f60; stroke-width:2; }
  .draw .glass { fill:#151a22; } .draw .roof { fill:#1a1a1a; } .draw .pane { fill:#0d0f14; stroke:#333; }
  .draw .tyre { fill:#0b0b0b; } .draw .mirror { fill:#2f4f9e; stroke:#1d2f60; stroke-width:2; } .draw .lamp { fill:none; stroke:#e8eef8; stroke-width:3; stroke-linecap:round; }
  .problems { text-align:center; font-size:13px; min-height:6px; margin:0 0 8px; line-height:1.5; }
  .problems .red { color:var(--lc-red); } .problems .orange { color:var(--lc-orange); } .problems .dot { color:var(--secondary-text-color); margin:0 5px; }
  .gauges { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:8px; }
  .g { display:flex; align-items:center; gap:10px; background:var(--secondary-background-color); border-radius:12px; padding:8px 10px; min-width:0; } .g > div { min-width:0; }
  .ring { width:44px; height:44px; flex:none; } .ring .track { fill:none; stroke:var(--divider-color); stroke-width:5; }
  .ring .val { fill:none; stroke-width:5; stroke-linecap:round; } .ring text { fill:var(--primary-text-color); font-size:13px; }
  .gt { font-size:12px; color:var(--secondary-text-color); display:flex; align-items:center; gap:2px; } .gt ha-icon { --mdc-icon-size:14px; }
  .gv { font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .gv small { color:var(--secondary-text-color); font-size:12px; }
  .gv ha-icon { --mdc-icon-size:14px; color:var(--lc-teal); }
  .btns { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; }
  .hb, .pb { position:relative; overflow:hidden; background:var(--secondary-background-color); border-radius:12px; cursor:pointer;
    user-select:none; -webkit-user-select:none; touch-action:pan-y; -webkit-touch-callout:none; -webkit-tap-highlight-color:transparent; }
  .hb { height:46px; display:flex; align-items:center; justify-content:center; } .hb ha-icon { --mdc-icon-size:24px; position:relative; }
  .fill { position:absolute; left:0; bottom:0; width:0; height:5px; background:var(--primary-color); border-radius:0 3px 3px 0; pointer-events:none; }
  .holding .fill { width:100%; transition:width ${HOLD_MS}ms linear; }
  .full .fill { height:100%; border-radius:0; transition:none; background:var(--lc-fill, var(--primary-color)); }
  .full, .full ha-icon, .full small { color:#fff !important; }
  .f-green { --lc-fill:#2e7d32; } .f-orange { --lc-fill:#c75b00; } .f-red { --lc-fill:#8b1a1a; }
  .on.green { box-shadow:0 0 0 1px var(--lc-green) inset, 0 0 12px -2px var(--lc-green); } .on.green ha-icon { color:var(--lc-green); }
  .on.orange { box-shadow:0 0 0 1px var(--lc-orange) inset, 0 0 12px -2px var(--lc-orange); } .on.orange ha-icon { color:var(--lc-orange); }
  .lb { font-size:11px; color:var(--secondary-text-color); text-align:center; margin-top:3px; white-space:nowrap; }
  .climate { display:flex; justify-content:space-between; align-items:center; margin-top:8px; font-size:13px; color:var(--secondary-text-color); }
  .climate ha-icon { --mdc-icon-size:16px; }
  .chip { background:var(--secondary-background-color); border-radius:10px; padding:5px 10px; color:var(--primary-text-color); cursor:pointer; display:flex; align-items:center; gap:4px; }
  .chip.active { color:var(--lc-teal); box-shadow:0 0 0 1px var(--lc-teal) inset; }
  .backdrop { position:fixed; inset:0; z-index:9; display:flex; align-items:center; justify-content:center;
    background:rgba(0,0,0,.4); backdrop-filter:blur(3px); -webkit-backdrop-filter:blur(3px); }
  .sheet { background-color:var(--ha-card-background, var(--card-background-color, #1c1c1c)); color:var(--primary-text-color);
    width:calc(100% - 32px); max-width:380px; max-height:80vh; overflow:auto; border-radius:var(--lc-radius, 16px);
    padding:12px 16px 14px; box-sizing:border-box; }
  @media (max-width:600px) { .backdrop { align-items:flex-end; }
    .sheet { width:100%; max-width:none; border-radius:var(--lc-radius, 16px) var(--lc-radius, 16px) 0 0; padding-bottom:22px; max-height:85vh; } }
  .sh { display:flex; justify-content:space-between; align-items:center; font-size:16px; font-weight:500; margin-bottom:6px; }
  .sh ha-icon { cursor:pointer; --mdc-icon-size:22px; }
  .pgrid { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin:4px 0 8px; }
  .pb { padding:10px; display:flex; align-items:center; gap:8px; font-size:14px; } .pb ha-icon { --mdc-icon-size:22px; position:relative; }
  .pb.end { justify-content:flex-end; } /* mirrors the button on its left */
  .pb > div { position:relative; } .pb small { display:block; font-size:11px; color:var(--secondary-text-color); }
  .row { display:flex; justify-content:space-between; align-items:center; gap:10px; font-size:14px; line-height:1.3; padding:5px 0; border-bottom:1px solid var(--divider-color); }
  .row:last-of-type { border-bottom:none; }
  .row .good { color:var(--lc-green); } .row .warn { color:var(--lc-orange); } .row .bad { color:var(--lc-red); fill:none; }
  .row .mono { font-family:monospace; font-size:12px; }
  .sec { font-size:12px; color:var(--secondary-text-color); margin:10px 0 0; }
  .dur { display:flex; align-items:center; gap:8px; } .dur input { width:140px; accent-color:var(--lc-teal); }
  select { background:var(--secondary-background-color); color:var(--primary-text-color); border:none; border-radius:8px; padding:5px 8px; }
`;

if (!customElements.get("lynkco-01-nls-card")) {
  customElements.define("lynkco-01-nls-card", LynkCoCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "lynkco-01-nls-card",
    name: "Lynk & Co car",
    description: "Top view of your Lynk & Co with doors, windows, battery, fuel and controls.",
    preview: false,
  });
  console.info(`%c LYNKCO-01-NLS-CARD %c ${CARD_VERSION} `, "background:#4fd1a5;color:#000", "");
}
