# Device plugin template

1. Copy this directory to `devices/example` (or place a Git submodule there).
2. Set `plugin_id`, `title`, and `entry` in `manifest.json`. The directory name is the name shown by the setup API and must match `[a-z][a-z0-9_]*`.
3. Keep `plugin.py` as supplied to use the sample counter. For custom behavior, implement async `operate(name, parameters)` and `monitors()` (a mapping of monitor names to JSON values). `BaseDevice` loads the manifest and built UI asset.
4. Keep or customize `Contents.vue`. The shared `devices/entry.js` passes the host client as the `client` prop; `client.request(operation, parameters)` sends an operation and `client.subscribe(monitor, onValue)` returns a cleanup function.
5. From the node project root, run `pnpm install --frozen-lockfile` and `pnpm build`. This builds every installed device plugin. To build only this plugin, use `pnpm build:device example`. Include `dist/example.js` in your plugin repository or build it after checkout.
6. Restart the node. `/api/config` now lists `example` in `available_plugins`; select it in `/setup`.

`BaseDevice.status()` returns `DeviceStatus.UNDEFINED`, which leaves the device out of state aggregation. Override it to report `HEALTHY`, `WARNING`, `CRITICAL`, or `UNKNOWN`.

`read_times()` returns when values were read from the hardware or another program, as `{"example/channels": time.time()}` with paths of `monitors()`. Take the time where you read, and leave it unchanged while reading fails: the monitor history then keeps the time of the reading, and can tell "still the same" from "not read". Without it, values count as read each time the node calls `monitors()`.

`history_kinds()` tells the monitor history how to keep values, e.g. `{"example": "change", "example/channels/*/voltage": "series"}`. Without it, every number gets a row per reading: declare settings and rarely changing numbers as `"change"`. See `devices/base.py`.

Other optional hooks: `tick()` updates local values once per second, and `observe(catalog, own_id)` receives the local node's current visible device catalog whenever local/descendant data changes. The catalog maps device ID to `connected`, `state`, `monitors`, and plugin metadata. Implement `settings()` to return JSON-serializable configuration and `restore_settings(settings)` to restore it after a node restart; the framework saves it after a successful local operation. See `devices/counter_summary` for a plugin that observes selected descendant IDs, including IDs that have not connected yet.

For a Git submodule, an example installation command from the node project root is `git submodule add <repository-url> devices/example`. The installed plugin is trusted Python and JavaScript code; review it before installing. The node does not download arbitrary code through its settings API.

Declare operation names in the manifest's `operations` object. Each value has a
`description` and a `parameters` JSON Schema for the POST request's parameters object.
The framework advertises this metadata upstream. Discover it with
`GET /api/devices/{device_id}/operations` (also linked from `GET /api/devices` as
`operations_url`). An omitted declaration is returned as `null`. Runtime
requirements and validation remain in `operate()`.

To support bulk configuration with `metis_config.py`, declare and handle two operations:

- `read_config` (no parameters) returns `{"device": {item: value}, "channels": {channel: {item: value}}, "error": ""}` with values read from the hardware now. Leave out items that could not be read and set `error` when the device does not answer.
- `write_config` takes `{"device": {...}, "channels": {...}}` with only the items to change. Its `parameters` schema is the declaration of the available items: describe them under `properties.device.properties` and `properties.channels.additionalProperties.properties`. Mark items that are only compared `"readOnly": true`, items that cannot be read back `"writeOnly": true`, and items that decide which hardware is addressed `"x-connection": true` (these are written first). `"x-bits": {"1": "meaning"}` (values to add up) and `"x-choices"` explain numbers in the output of `metis_config.py items`. `BaseDevice.config_changes(parameters)` rejects undeclared and read-only items.

- `write_config` with `"validate": true` writes nothing and returns `{"errors": [...]}`: values this particular device cannot take although the schema allows them (e.g. a range that depends on the firmware).

A device with an `initialize` operation that returns a job `{"id", "state"}` can be reset with `apply --initialize`; report that job as `job` in `read_config`. See `devices/rph034` for a small example.
