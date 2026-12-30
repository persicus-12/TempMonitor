# TempMonitor Stage 6.3 — Dashboard personalization

Built on Stage 6.2 Premium Dashboard. Earlier milestone archives remain unchanged.

## Dashboard personalization
- Added a dashboard customization dialog accessible from the Overview introduction panel.
- Added independent show/hide controls for CPU, GPU, Memory, Storage, Cooling, Network and Performance Trends panels.
- Added Compact, Standard and Large card density preferences.
- Added Compact and Expanded dashboard modes.
- Added five accent presets: Cyan, Violet, Emerald, Blue and Amber.
- Preferences are stored in the existing configuration file and validated with backward-compatible defaults.
- Saved accent selection is applied by the shared theme palette on next application launch.
- Card size and panel visibility are applied immediately; selected dashboard mode hides nonessential introductory/section headings for a denser view.
- Responsive reflow is applied after preference changes while preserving hidden panel state.

## Safety and compatibility
- No sensor collection, alert evaluation, history format, or hardware integration logic was changed.
- No new third-party dependencies.
- Invalid preference values are normalized to safe defaults.
- Existing user configuration files receive defaults through the existing nested configuration merge.

## Validation
- Python compilation passed.
- Unit suite: 43 tests passed, including dashboard preference defaulting, validation, and persistence coverage.
- UI smoke tests passed at 100% English/dark, 125% Persian/light and 150% English/dark.
- Floating widget smoke test passed.

## Notes
- Accent color changes are persisted and take full effect after restarting the application so that every screen and shared component receives a consistent palette.
- Adjustable card size currently changes dashboard card spacing/density, not the underlying sensor sampling rate or chart data resolution.
