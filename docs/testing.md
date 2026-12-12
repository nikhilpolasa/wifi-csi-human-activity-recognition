# Verification and testing

## Software verification

The distribution was checked on Windows with Python 3.11.5 using the pinned recognition dependencies. No hardware was connected for these checks.

| Check | Result |
| --- | --- |
| Standard-library dashboard tests | 7 passed, covering HTTP assets, SSE delivery and latest-state replay, multiple clients, event ordering, bounded state, and shutdown |
| Original recognition test suites | 57 passed in an isolated copy with the original private fixtures, including the 13 four-phase protocol tests |
| Offline evaluation CLI | Rebuilt the two-stage model from checksummed calibration NPZ files and retained the three supported activity labels |
| Archived guided test replay | Reproduced 133/135 raw windows and the exact archived confusion matrix |
| Firmware | Both sketches and recorded toolchain/options inspected. This review did not rebuild, flash or exercise the hardware. |
| Local SSE transport benchmark | 0.058 ms median and 0.149 ms p95 for one Python client in one run, measured after software publication began |
| Dependency, syntax and documentation checks | Python imports and CLI, pip check, Python and JavaScript syntax, local Markdown links, and both Mermaid diagrams checked |

Run the included tests with the runtime dependencies installed. No separate test packages are necessary.

```powershell
.\.venv\Scripts\python.exe -m unittest -v dashboard.test_dashboard
.\.venv\Scripts\python.exe -m dashboard.benchmark_dashboard
.\.venv\Scripts\python.exe iota_csi_4class_har.py --help
```

For a locally captured complete session, run `iota_csi_4class_har.py --evaluate PATH` with the same Python executable. The command saves a new evaluation report in that session directory. To reproduce the November 24 archived guided test, use authorized copies of the calibration and test directories. The replay module does not write into either input directory.

```powershell
$session = 'path\to\har_three_class_20261124_171627_920919_UTC'
$guided = Join-Path $session 'hardware_test_20261124_171949_655863_UTC'
.\.venv\Scripts\python.exe -m scripts.replay_hardware_test $session $guided
```

For an actual guided test on the boards, add `--guided-test` to the calibration command and follow the four calibration prompts and five test prompts. Use `--no-live` to exit after the requested guided test. The report includes raw-window scores and stabilized display counts.

## Source integrity

[SHA-256 manifest](source-sha256.txt) records 14 source files hashed before copying. Run this check from the repository root to verify the distribution files.

```powershell
Get-Content docs/source-sha256.txt | ForEach-Object {
    $expected, $path = $_ -split '  ', 2
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash
    if ($actual -ine $expected) { throw "SHA-256 mismatch for $path" }
}
```

Git attributes preserve the original byte representation for Python, firmware, and dashboard asset files. The previous recognition experiments, raw recordings, and their data-dependent test files remain in the original workspace.
