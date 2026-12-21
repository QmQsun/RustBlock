# <img src="Extension/icon48.png" width="36" alt=""> RustBlock

[Download v0.3.2](https://github.com/QmQsun/RustBlock/releases/download/v0.3.2/RustBlock-0.3.2.zip) · [Installation guide](#install) · [Releases](https://github.com/QmQsun/RustBlock/releases)

RustBlock is a local network filter for desktop **Chrome and Microsoft Edge**. Rust compiles filter lists at build time. The browser's Manifest V3 rules engine handles requests. There is no background worker, page injection, telemetry or remote code.

## Install

1. Download [RustBlock-0.3.2.zip](https://github.com/QmQsun/RustBlock/releases/download/v0.3.2/RustBlock-0.3.2.zip) and extract it to a folder you plan to keep. This package is ready to use. You only need Rust if you want to build from source.
2. In Chrome, enter `chrome://extensions/` in the address bar. In Edge, enter `edge://extensions/`. Turn on **Developer mode**.
3. Click **Load unpacked** and select the extracted folder containing `manifest.json`. Pin RustBlock and reload any open pages you want to filter.

## Use RustBlock

Open a website and click the RustBlock icon. **Filtering** means the rules are active. To let a site load without filtering, click **Pause on this site** and refresh the page. Click **Resume filtering** and refresh again to turn filtering back on.

## Support RustBlock

[Support RustBlock via PayPal ↗](https://paypal.me/znsun)

All features are free. If you choose to support development, the popup opens PayPal in a separate tab without sharing the address of the page you were browsing. PayPal handles the payment. RustBlock does not see your payment details.

## Update

RustBlock updates manually. Download the latest extension ZIP from [Releases](https://github.com/QmQsun/RustBlock/releases), replace the contents of the same folder, then click **Reload** on the extensions page.

## If a site breaks

- Switch off **Extra tracker blocking** to disable the supplemental list across all sites. The core lists stay active.
- **Pause on this site** covers the current hostname and its subdomains. Remove exceptions under **Paused sites**. Reload affected tabs after changes.
- The popup follows the browser's language (Chinese or English).

RustBlock blocks network requests. It does not hide empty ad spaces or provide video-specific filtering. It supports a subset of ABP syntax. Unsupported filters and exceptions may be skipped. Some shared CDNs, including BootCDN and Staticfile, can be blocked by the supplemental list.

## Privacy and permissions

`declarativeNetRequest` runs the packaged rules and stores site exceptions in your browser. `activeTab` lets the popup read the active page URL when you click the icon. Only the hostname is used for a saved exception. RustBlock sends no browsing data to a server and does not fetch updates at runtime.

## Build and check

Use Python 3.11+, curl and rustc with Rust 2021 edition support. No third-party Rust crates are needed. Run the following command from the project root.

```sh
python Tools/build.py
```

This downloads current rules, runs the Rust tests and creates `Output/RustBlock/` and `Output/RustBlock.zip`. For the release's exact list snapshots, extract **RustBlock-0.3.2-Source.zip** from Releases and run `python Tools/build.py --offline` there. Source digests are in the extension's `lists.json`.

The optional browser test uses Python Playwright and cryptography, plus installed desktop browsers. Run `python Tests/popup.py chrome msedge` or give just one browser name. It uses temporary profiles and locally served synthetic responses. It checks the unmodified package, then exercises the popup with a test-only worker and tabs permission to simulate toolbar access. Verified on Windows with Chrome 159 and Edge 159. These checks do not measure live-site compatibility.

## Licensing

Original RustBlock code and documentation use [MIT + NO CLAUDE (MITNC-1.0)](LICENSE), a source-available license with an Anthropic exclusion. See the [upstream template](https://github.com/the-shop/mitnc) and the full terms in Section 2.

Third-party data retains its own licenses. EasyList, EasyPrivacy and EasyList China data and the derived core list use CC BY-SA 3.0. HaGeZi Multi LIGHT and its separate derived list use GPLv3. The MITNC exclusion does not apply to those materials. See [notices](Extension/NOTICE.txt) and [GPLv3](Extension/GPL-3.0.txt).
