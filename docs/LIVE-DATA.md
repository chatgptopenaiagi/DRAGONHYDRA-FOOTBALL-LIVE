# Fixture acquisition and time

Today, tomorrow, seven-day and month filters use half-open local calendar intervals. The desktop obtains its time zone from the operating system. Change it in System. UTC timestamps accompany the local display. A month view means the observations available for that calendar month. Acquisition prioritizes yesterday through the remaining month and at least seven days ahead. Individual providers have coverage caps.

Event time is the provider kickoff. Retrieval time is the instant the response arrived. Observation time uses the published response date or file modification time where available. Availability is the time the client received the record, and normalization is the local validation time. These clocks remain present in source evidence.

A live state expires after five minutes. Other observations are fresh for 15 minutes, recent for one day and stale thereafter. The bundled offline snapshot is always marked stale. The software never advances scores or match clocks because time passed. A current empty response and a failed transport have separate meanings.

Manual, selective and fixture refresh share per-URL caches and a database acquisition lease. The active page schedules refresh, and the Windows launcher owns its startup worker. One provider failure leaves successful captures intact.

