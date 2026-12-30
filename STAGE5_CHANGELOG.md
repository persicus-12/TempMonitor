# TempMonitor — Stage 5 advanced monitoring & analytics

Built on the Stage 4 project archive. The Stage 4 archive remains unchanged.

## Historical monitoring
- Added 1-hour, 24-hour and 7-day chart ranges, alongside the existing live 5-minute and 10-minute ranges.
- Long-range charts use the existing persisted temperature history (one sample per minute while history recording is enabled).
- Historical chart input is downsampled to a maximum of 1,000 display points to keep rendering responsive.
- Historical file reads and range slices are cached; unchanged historical charts skip redundant redraws and statistics calculations.
- The existing CSV history schema is unchanged, so previous history files remain readable.

## Analytics
- Added CPU/GPU average, peak, minimum and latest temperature summaries for the selected range.
- Added accurate source sample counts and time-series chart rendering.
- Added passive hardware collection duration measurement (`collection_ms`) to live snapshots. This measures the collector's elapsed wall time; it is not a synthetic CPU/GPU benchmark and does not stress hardware.

## Reporting
- Added an analytics CSV export from the dashboard.
- The report includes selected-range temperatures, sample count, CPU/GPU temperature statistics, available cooling-health scores, latest collection duration, and GPU thermal-throttle status.
- Export uses UTF-8 with BOM for spreadsheet compatibility and preserves missing values as blanks.

## Health
- Reuses the existing cooling-health scoring algorithm and includes its current CPU/GPU scores and status in the report.
- No new claim of component lifespan or hardware failure prediction is made.

## Tests and validation
- Python compilation passed.
- Automated unit suite: 28 tests passed, including new coverage for history summaries and downsampling.
- UI smoke tests passed at 100% English/dark and 125% Persian/light.
- The 150% smoke run did not complete within the available test window in this run; Stage 4 had passed 150% previously, but Stage 5 at 150% remains to be confirmed on the target Windows system.
- The floating-widget code path was not changed in Stage 5.

## Limitations
- Long-range history is available only when the existing history-recording setting is enabled; no old data can be reconstructed for periods when recording was disabled.
- Historical sampling remains one sample per minute and contains CPU/GPU temperatures and loads only. Power, clocks, VRAM and fan data are not retroactively stored.
- GPU metrics depend on the hardware sensors and NVIDIA driver support available on the target PC.
- The passive collection duration is an observation of sensor collection latency, not a standardized hardware performance benchmark.
- Real Windows hardware, long-running storage behavior and exported report appearance in Excel/LibreOffice should be validated on the target machine.
