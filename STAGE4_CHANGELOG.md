# TempMonitor — Stage 4 UI/UX redesign

Built directly on the Stage 3 project archive. The Stage 3 archive and earlier milestone files remain unchanged.

## Visual system
- Introduced a shared `tempmonitor.ui.design_system` module for consistent ttk table, heading, combobox and scrollbar styling.
- Refreshed dark and light palettes with a calmer slate surface, clearer contrast and coordinated CPU/GPU accents.
- Refined card corner treatment, button sizing, segmented controls, selected states and focus visibility.
- Applied the shared design system to the monitor shell, Sensor Explorer and Process Monitor.

## Dashboard
- Reworked the monitor masthead into a surfaced product header with a clear app identity and live status pill.
- Added a bilingual System Overview heading and live telemetry marker.
- Added clearer section hierarchy for Resources & Cooling and Performance Trends.
- Increased chart breathing room and updated chart grid/tick spacing.
- Added interactive 5-minute / 10-minute chart range controls.
- Preserved responsive metric cards, fan animation, status banner and existing telemetry behavior.

## Sensor Explorer and Process Monitor
- Added consistent bilingual page headings and subtitles.
- Refined process summary surface and shared table styling.
- Improved table heading padding, row height, selection colors and combobox presentation.

## Settings and floating widget
- Settings inherit the refreshed global palette and button/segmented-control styles.
- Existing floating widget visuals and behavior are preserved to avoid changing its independent rendering pipeline.

## Validation
- Python compilation passed.
- Existing automated unit suite: 26 tests passed.
- Tk UI smoke test passed at 100% (English/dark), 125% (Persian/light) and 150% (English/dark) scaling.
- Floating widget smoke test passed.
- Existing interactions across Overview, System, Sensors and Processes were exercised by the UI smoke test.

## Scope and limitations
- Stage 4 is a visual and interaction polish pass; monitoring collection, alert evaluation, hardware detection and storage behavior remain based on Stage 3.
- Chart range controls select a 5-minute or 10-minute view from the in-memory chart samples; they do not imply that longer-term historical storage has been added.
- Windows-specific rendering, actual hardware data and high-DPI behavior should still be checked on the target Windows PC.
