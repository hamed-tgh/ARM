# Safety review

Reviewed upstream commit: `a112b78` (upstream tag `v1.0.1`). The original repository has five commits and no automated tests. Its MIT license permits this derivative with attribution retained.

## Original findings and changes

| Finding | Change |
| --- | --- |
| Passwords saved to JSON in plaintext | Passwords are session-only; save/load sanitization strips password fields |
| Password supplied as a command argument | Login uses stdin only; login subprocess output is suppressed |
| Any executable with the expected name could run | Exact CLI filename, both required files, valid Authenticode signatures and allowed publisher names required |
| Destructive registry cleanup and broad process matching | Registry cleanup, service control, and process termination removed |
| Automatic administrator elevation | Removed; installer and application run as the current user |
| No Windscribe prerequisite validation | Startup and per-operation checks; Windows installer uses the same preflight |
| Linux/macOS packages implied control support | Explicit account-record-only support; Windows commands never run there |
| No tests; release workflow had broad write permission | Cross-platform tests, dependency audit, packaged GUI smoke checks, minimal job permissions, immutable Action references |
| No application version consistency check | Version file and application version checked against release tags |

No network exfiltration, embedded downloader, obfuscated payload, or shell-based command injection was found in the reviewed Python source. This is a source review, not a guarantee of safety. Existing upstream release binaries were not executed or certified.

## Validation

Local Windows checks: 14 regression tests, Python compilation, GUI initialization smoke test, and missing-Windscribe preflight rejection passed. `pip-audit` reported no known vulnerabilities in the resolved runtime and build requirements at review time. Test execution uses mocks and temporary files and does not change VPN state, credentials, services, or registry keys.

GitHub Actions is responsible for native Windows, Ubuntu, and macOS tests/builds. Its results must be checked before trusting downloadable artifacts. Release creation is draft-only and includes checksums.

The [v1.1.1 release workflow](https://github.com/hamed-tgh/ARM/actions/runs/52343062476) completed successfully: all 14 tests passed on each platform, the dependency audit passed, all three native builds and packaged GUI smoke tests passed, and the Windows installer rejected the runner without Windscribe. The draft release contains the Windows portable executable and installer, Ubuntu archive, macOS archive, and SHA-256 checksums.

## Limits

A real signed Windscribe installation is not available on the review host. Successful detection of a genuine install, real account login/logout, 2FA/CAPTCHA, custom installer locations, and end-to-end VPN behavior have not been tested. Authentic Windscribe publisher names are restricted to `Windscribe Limited` and `Windscribe Inc.`; unexpected legitimate publisher changes fail closed. Local malware could replace files after verification or read session memory. The app does not promise protection against an already compromised host.

Windows installer success requires a detected standard/registered installation. The portable Windows app supports selecting a custom location. Linux/macOS builds do not control Windscribe and have no installation prerequisite gate because they only manage account records.

Legacy plaintext credential files beside older executables are not automatically deleted or imported. Users must remove those files and any copies themselves. Build dependencies include transitive dependencies resolved at build time; top-level version pins and Action SHAs improve repeatability but are not a fully locked, reproducible supply chain.
