# Local dashboard

The recognition script starts the dashboard with `--dashboard`. Visit [the default dashboard](http://127.0.0.1:8000/) on the same computer. Use `--dashboard-port 8002` if port 8000 is in use. Terminal recognition continues if the dashboard cannot start.

The standard-library HTTP server serves the frontend and an `/events` SSE stream. An `EventSource` client receives the latest lifecycle and prediction on connection, then receives subsequent events as the server publishes them. Publication uses bounded state and is independent of how quickly a browser reads. The frontend uses increasing prediction IDs, handles reconnects, and marks the display stale 2.5 seconds after the last fresh prediction. The browser renders the finalized result from Python.

Run the visual demo without hardware. Its labels and confidence values come from a software test sequence.

```powershell
.\.venv\Scripts\python.exe -m dashboard.demo_dashboard
```

Open [the software-only demo server](http://127.0.0.1:8001/). Ctrl+C stops the process. Both supported launch paths bind to loopback. SSE timings measure the transport portion after a finalized prediction and exclude physical sensing, confirmation, and browser rendering.
