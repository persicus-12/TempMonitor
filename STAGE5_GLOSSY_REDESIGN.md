# TempMonitor — Premium Glossy Visual Redesign

This visual refresh is based on the Stage 5 project. Earlier milestone archives remain unchanged.

## Visual direction
- Replaced the previous blue/slate palette with a coordinated premium graphite + cyan/teal dark theme.
- Reworked light mode around soft neutral backgrounds, clean white surfaces and restrained cyan/teal accents.
- Kept semantic green, amber and red states distinct from the primary brand accent.
- Improved font selection to prefer Segoe UI Variable Display/Text when installed, with existing fallbacks retained.

## Shared surfaces and controls
- Refined reusable cards with a larger corner treatment, lower-contrast borders and a subtle top-edge gloss highlight.
- Updated primary buttons for clearer contrast in both themes and refined padding/focus treatment.
- Restyled segmented controls with a soft selected state rather than a high-saturation block.
- Updated toggle track colors and shared ttk table, heading, combobox and scrollbar styles.
- Improved common page headings with a restrained accent rail and clearer title/subtitle hierarchy.

## Dashboard and charts
- Increased CPU/GPU/RAM value prominence.
- Refined gauge ring spacing, outline and typography.
- Added soft area fills and smoother CPU/GPU chart strokes.
- Preserved existing chart ranges, analytics, collection and export behavior.

## Other screens
- Process Monitor and Sensor Explorer inherit the shared page heading and ttk style updates.
- Settings and dialogs inherit the new palette and shared card/control styling.
- Floating widget palette was aligned to the new dark/light theme while retaining its existing Pillow rendering and behavior.

## Validation
- Python compilation passed.
- Unit suite: 28 tests passed.
- UI smoke tests passed at 100% English/dark, 125% Persian/light and 150% English/dark.
- Floating widget smoke test passed.

## Technical note
Tkinter does not provide general-purpose backdrop blur for ordinary widgets. The visual treatment therefore uses layered solid surfaces, fine borders, simulated gloss highlights, gradients in the floating widget, and soft color contrast rather than expensive real-time blur. No monitoring logic, settings schema, or stored history format was intentionally changed.
