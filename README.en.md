<p align="center"><img src="watermark_remover/assets/icon.png" width="96" alt="Watermark Remover icon"></p>

<h1 align="center">Watermark Remover</h1>

<p align="center"><a href="README.md">한국어</a> · <b>English</b></p>

<p align="center">
A lightweight Windows app that finds watermarks <b>layered on top of</b> a PDF (e.g. a scanner app's logo) and removes only those objects.<br>
Scanned pages are never re-encoded, so there is <b>no quality loss</b>.
</p>

<p align="center">
<a href="https://github.com/TSK2/WatermarkRemover/releases/latest"><b>⬇ Download the latest version (Windows installer, ~11 MB)</b></a>
</p>

> [!IMPORTANT]
> This tool is meant for watermarks you are allowed to remove — for example, a scanner app's logo on documents you scanned yourself.
> You are responsible for how you use it. Please read the [Disclaimer](#disclaimer) before use.

## Features

- ~11 MB installer, ~28 MB installed · no Python required
- Korean / English installer and in-app language switch
- Light / dark mode (follows Windows by default)
- Never overwrites the original — saves `<name>_no_watermark.pdf`
- Works fully offline; nothing is sent anywhere

## Install

| | |
|---|---|
| OS | Windows 10 / 11 (64-bit) · macOS coming later |
| Admin rights | Not required (per-user install) |
| Uninstall | Settings → Apps → "Watermark Remover" |

1. Download `WatermarkRemover-Setup-<version>.exe` from [Releases](https://github.com/TSK2/WatermarkRemover/releases/latest) and run it.
2. The installer is not code-signed, so Windows may show **"Windows protected your PC"** — click **More info → Run anyway**.
3. Pick a language and follow the wizard. Registering as an "Open with" app for PDFs is optional.

## Usage

- Drag a PDF onto the window (or click the dashed box), or drop a PDF onto the app icon.
- Detected watermarks appear as cards; only checked cards are removed (click a card to toggle).
  - **Detected** — very likely a watermark, checked by default
  - **Review** — repeated but large, so check it yourself
- **Remove and save** → saves `<name>_no_watermark.pdf`; the original is untouched.
- Toggle **Dark mode** at the top right. The choice is remembered.

## What it detects

| Type | Example | How |
|---|---|---|
| Small repeated object | CamScanner logo | The same image/form drawn small (≤ 25% of the page) on ≥ 60% of pages |
| Object over a scan | Logo on a 1-page scan | A small (≤ 10%) object drawn **after** a large scanned image |
| Watermark artifact | Acrobat "Add Watermark" | `/Artifact <</Subtype /Watermark>>` section |
| Watermark layer | Layer named "Watermark" | Optional content group whose name contains "watermark" |
| Watermark annotation | `/Subtype /Watermark` | Annotation type |

Invisible **links** placed over the watermark (e.g. the logo links to an app download page) are removed too.

**Not supported yet:** watermarks baked into the scanned image pixels — the app will find 0 candidates in that case.

## Disclaimer

By downloading or using this software you agree to the following.

1. **Your responsibility** — You are solely responsible for how you use this software and for the files it produces, including complying with the laws of your country and the terms of any service involved.
2. **Permitted use** — Use it only on documents you own the rights to, documents you scanned or created yourself, or documents whose rights holder has given you permission.
3. **Prohibited use** — Do not use it to remove or alter copyright notices, author attribution or other copyright management information in other people's works, or to remove watermarks in order to circumvent the terms of a paid/subscription service. Doing so may violate copyright law (e.g. the Korean Copyright Act's provisions on rights management information, or 17 U.S.C. §1202 of the US DMCA) or the service's terms.
4. **No circumvention** — This software does not remove passwords, DRM or other technical protection measures, and refuses to process protected files.
5. **No warranty** — Provided "AS IS" under the MIT License, without warranty of any kind. Keep your originals (the app never overwrites them).
6. **Limitation of liability** — The author is not liable for any damages or legal disputes arising from the use or misuse of this software.
7. **Privacy** — Everything is processed locally on your computer. No files or usage data are sent anywhere; no internet connection is required.

## License

[MIT](LICENSE). Built with [pypdf](https://github.com/py-pdf/pypdf) (BSD), [sv-ttk](https://github.com/rdbende/Sun-Valley-ttk-theme) (MIT), [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) (MIT), [PyInstaller](https://pyinstaller.org) and [Inno Setup](https://jrsoftware.org/isinfo.php).

---

Building from source (running, packaging the exe and installer, code layout, tests): [docs/BUILD.md](docs/BUILD.md) (Korean).
