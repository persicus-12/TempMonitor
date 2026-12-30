# TempMonitor Stage 6.1 — Premium hamburger navigation

Based on the Stage 6 Premium Control Center archive. The previous Stage 6 archive remains unchanged.

## Navigation redesign
- Removed the permanent sidebar column from the application layout.
- Added a hamburger control to the main application header.
- Navigation now opens as an overlay drawer above the full-width dashboard.
- Added a dimmed backdrop; clicking outside requests drawer dismissal.
- Selecting a destination closes the drawer.
- Added Escape and Ctrl+M shortcuts.
- Added left/right drawer placement for LTR and RTL languages.
- Drawer width adapts to the available window width.
- Drawer animation is scheduled on Tk's event loop and cancelled on close/reversal.
- Pending drawer animation is cleaned up when the monitor window is closed.

## Professional polish
- Updated the drawer branding and workspace heading.
- Increased available content width while the drawer is closed.
- The main dashboard no longer reserves permanent horizontal space for navigation.
- Preserved existing navigation destinations, Ctrl+1–5 shortcuts, themes, translations and monitoring content.

## Validation
- Python compilation passed.
- Automated unit tests: 28 passed.
- UI smoke tests passed at 100% English/dark, 125% Persian/light and 150% English/dark.
- Floating widget smoke test passed.
- UI smoke tests updated for the full-width responsive dashboard and hidden-by-default navigation drawer.

## Notes
- Tkinter does not provide native blurred backdrop effects across platforms; the drawer uses a translucent-style solid dimming surface to avoid expensive rendering.
- Real Windows mouse/touch interaction and animation feel should receive a final check on the target PC.
