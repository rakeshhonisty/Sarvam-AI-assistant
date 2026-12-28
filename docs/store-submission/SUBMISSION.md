# NVDA Add-on Store submission: version 2.2

The store currently has 1.0.7. Version 2.2 contains everything from 2.0 and 2.1,
which were never submitted, so only 2.2 needs submitting.

Fill in the form yourself, in the browser, while signed in to GitHub. NV Access
asks submitters to use the issue form and not AI tools.

## The form

<https://github.com/nvaccess/addon-datastore/issues/new?template=registerAddon.yml>

| Field | Value |
|---|---|
| Title | `[Submit add-on]: Sarvam AI assistant 2.2` |
| Download URL | `https://github.com/rakeshhonisty/Sarvam-AI-assistant/releases/download/v2.2/sarvamAI-2.2.nvda-addon` |
| Source URL | `https://github.com/rakeshhonisty/Sarvam-AI-assistant` |
| Publisher | `Rakesh Honisty` |
| Channel | `stable` |
| License Name | `GPL v2` |
| License URL | `https://www.gnu.org/licenses/gpl-2.0.html` |

These are the only fields. The name, version, description, "What's new" and NVDA
versions are read from the add-on. Submit it once.

## What the store will read from the add-on

| Item | Value |
|---|---|
| Add-on ID | `sarvamAI` |
| Display name | `Sarvam AI assistant` |
| Version | `2.2` (2.2.0) |
| Minimum NVDA version | `2021.1` |
| Last tested NVDA version | `2026.3.3` |
| SHA256 | `ff2769af62d85fff562de9a583f7ae912d2a32d0b36bea6a96d4b27bce56cbaa` |

The full generated record is in [`sarvamAI-2.2.json`](./sarvamAI-2.2.json), for
reference. It was made with NV Access's own validation code, which reported no
errors.

## Rules that matter for the next version

- The release file must never change after it is submitted. For a fix, make a new
  version number and a new release.
- For the stable channel, `lastTestedNVDAVersion` must be listed without
  `experimental` in
  [`transform/nvdaAPIVersions.json`](https://github.com/nvaccess/addon-datastore/blob/master/transform/nvdaAPIVersions.json).
- Paste the web addresses as plain text, starting with `https://`.
