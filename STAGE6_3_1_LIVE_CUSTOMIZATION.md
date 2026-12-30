# Stage 6.3.1 — Apply customization live

Based on Stage 6.3 dashboard personalization. The previous archive is unchanged.

## Fixed
- Apply now commits the settings, updates the layout and recolors the existing Tk windows without closing, recreating, or restarting the application. This preserves current sensor data, monitoring workers, history, chart selections and other open view state.
- The Customize control is always available in the main window footer, including compact mode and when all seven customizable cards are hidden.
- A single responsive layout binding per grid reflows visible cards only. Hidden cards remain hidden across resizing; remaining cards fill the available space.
- Performance Trends uses the correct pack geometry manager. Showing and hiding it no longer conflicts with the grid-managed hardware panels.
- Section order remains stable when toggling compact/expanded modes or restoring cards.
- Compact/Standard/Large sizes adjust card padding and the responsive minimum column width. Larger sizes can reduce the number of columns to give cards more space.
- Accent changes update existing classic Tk widgets, canvas decorations and ttk styles; buttons use current accent colors on hover/press, the floating widget refreshes on its existing update cycle, and hardware/status colors remain distinct.
- Returning to the default accent also takes effect immediately.
- The customization dialog is scrollable and its Apply/Cancel buttons remain at the bottom. Preferences are saved before being applied and are rolled back in memory if persistence fails.

## Scope
The seven customizable panels are CPU, GPU, memory, storage, cooling, network and performance trends. The original health summary remains independent and available. There are no new dependencies or changes to sensor collection, alert evaluation, history format or user configuration schema.

## Validation
- Python compilation passed.
- 50 automated unit tests passed (43 previously existing, seven new).
- New checks cover visibility-safe responsive layout, compact/large capacity, palette contrast, preservation of hardware colors, live recoloring of existing widgets, and floating-widget image updates.
- The GUI smoke script now exercises the actual Customize/Apply dialog, compact mode, hidden trends and GPU cards, resizing, all-hidden state, restoring the defaults, and verifies that the window and network history remain alive.
- Full desktop interaction/RTL/DPI verification could not run in this execution environment: Tk fails at startup because no display server is available. The included GUI smoke script still needs to be run on the Windows target.

From the project directory on the target Windows PC, after installing the existing requirements:
```powershell
py -3.12 -m unittest discover -s tests -v
$env:PYTHONPATH = "."
py -3.12 tests/ui_smoke.py 1.0 en dark
py -3.12 tests/ui_smoke.py 1.25 fa light
py -3.12 tests/ui_smoke.py 1.5 en dark
py -3.12 tests/widget_smoke.py
```

Open TempMonitor, click Customize, choose the desired panels, size, mode and accent, then click Apply. Only the customization dialog closes; the main window remains open and monitoring continues.
