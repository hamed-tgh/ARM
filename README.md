# ARM

Account Record Manager, based on [rasool-mrr/ARM](https://github.com/rasool-mrr/ARM) under the MIT license. Original Git history and license are preserved.

This version removes the registry reset and process termination features. It runs without administrator rights. Passwords are kept only for the current session, sent to the official CLI on standard input, and excluded from saved files and login output.

## Security review and test results

Before sharing this version, I reviewed the original source for security issues, fixed the issues documented in the [security review](SECURITY_REVIEW.md), and ran the automated safety checks. All 14 regression tests passed on Windows, Ubuntu, and macOS. The dependency audit reported no known vulnerabilities in the checked runtime and build dependencies. Native builds and packaged GUI smoke tests passed on all three platforms, and the Windows installer correctly rejected a machine without Windscribe.

The completed checks support using this revised approach within the documented scope: passwords stay out of saved files and process arguments, and Windows Windscribe operations require publisher signature verification. See the [successful v1.1.1 test and build run](https://github.com/hamed-tgh/ARM/actions/runs/52343062476) for the recorded results.

This is not a claim that every possible security issue has been tested or that the app is guaranteed safe. A genuine Windscribe installation and real login/logout were not available for end-to-end testing. Read the [remaining limits](SECURITY_REVIEW.md#limits) before using the app. These results apply to the reviewed revision, not to the original upstream binaries or every future update.

## Platforms

| Build | Behavior |
| --- | --- |
| Windows x64 | Account records and verified Windscribe Open, Login, Logout |
| Ubuntu x86_64 | Account records only; Windscribe control unavailable |
| macOS Apple Silicon | Account records only; Windscribe control unavailable |

Linux and macOS packages are portable builds, not installers. ARM does not install Windscribe. The Windows installer checks for an official signed Windscribe installation before installing ARM. A portable Windows executable is also built; it checks at startup and before every Windscribe operation.

## Windows prerequisites

Install the official Windscribe desktop app first. ARM searches Windows machine installation records and standard Program Files locations. For a custom location, select exactly `windscribe-cli.exe` using the file picker. Both that CLI and the neighboring `Windscribe.exe` must have a valid Windows Authenticode signature with an allowed Windscribe publisher. Unsigned, renamed, missing, or invalid files are rejected. Verification failures block execution; ARM never runs a selected file to identify it.

Signature verification establishes the publisher, not the absence of all vulnerabilities. These checks do not defend against an administrator or malware that already controls your user session. Older or newly rebranded publisher certificates may be rejected until reviewed. A custom installation outside the detected locations can use the portable ARM build to select its CLI.

CLI login uses interactive standard input. Versions requiring CAPTCHA or two-factor authentication must be logged in through the official Windscribe app. ARM does not attempt to automate those challenges.

## Data

Only usernames, emails, and the CLI location are saved in the current user's configuration folder:

- Windows: `%LOCALAPPDATA%/ARM/arm_data.json`
- macOS: `~/Library/Application Support/ARM/arm_data.json`
- Linux: `${XDG_CONFIG_HOME:-~/.config}/ARM/arm_data.json`

Passwords are session-only. This version does not automatically import the original app's plaintext credential file beside its executable. Remove old `arm_data.json` files and backups yourself if they contain passwords. Any password fields found in the new configuration location are discarded and the configuration is rewritten without them. Usernames and emails remain local plaintext personal data.

## Run and test

Requires Python 3.12 and Tkinter.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python arm_ctk.py
```

On Linux, install the distribution's Tkinter package if it is missing. To run the GUI smoke test on a headless Linux machine, use `xvfb-run -a python arm_ctk.py --smoke-test`.

## Builds and versions

GitHub Actions runs tests on Windows, Ubuntu, and macOS, audits runtime and build dependencies, and builds only after all checks pass. The packaged application also receives a GUI smoke test. Windows builds include a portable executable and an Inno Setup installer. Build artifacts are available on successful Actions runs.

`VERSION` and `arm_core.VERSION` must match. A release tag must be exactly `v` plus that version. Push a new version tag to build a draft GitHub Release containing all platform packages and SHA-256 checksums. Review the draft before publishing. Release files are not code-signed or notarized by this project.

Third-party Actions are pinned to commit SHAs. Workflow tokens are read-only except in the release job. Dependabot checks dependency and Action updates weekly. The initial release version for these safety changes is `1.1.1`.

See [SECURITY_REVIEW.md](SECURITY_REVIEW.md) for findings and verification limits.
