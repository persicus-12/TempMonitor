# Stage 6.3.2 — Clean dashboard navigation

Based on the Stage 6.3.1 live customization release.

- Removed the permanent Settings, Customize and Close footer from the main monitor.
- Moved all three existing commands into the hamburger drawer under Application.
- The full-height dashboard now uses the space previously occupied by the footer.
- Opening Settings or Customize dismisses the drawer first. Applying customization still updates the existing window immediately.
- Close retains its original behavior: closes the monitor window, without quitting the tray app or stopping monitoring.
- The drawer scrolls at short window heights or high DPI. Keyboard focus scrolls its target into view. Existing Escape, Ctrl+M and Ctrl+1–5 navigation remains unchanged.
- Both English and Persian labels and drawer placement remain supported.
- All monitoring, preferences, chart history and hardware code are otherwise unchanged.

## Validation
Python compilation and 54 automated unit tests passed (50 prior plus four new drawer focus/scroll checks). The GUI smoke test now checks the three menu actions, drawer dismissal, minimum-window action visibility and closing without setting the background stop event. The desktop smoke test was attempted but could not start because this environment has no display server. Verify live interactions and appearance on Windows before creating the final EXE.
