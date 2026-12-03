# <img src="https://github.com/user-attachments/assets/22ff37ba-a8ea-4b65-b7b2-e7fcb09d858b" width="32" height="32" alt=""> Virtual Display Driver

**Add a monitor to Windows without plugging one in.**

Create a virtual display for Sunshine and Moonlight, give OBS or a VR setup an extra screen, or keep a headless PC ready for remote access. Windows sees it as a display you can extend your desktop to, with your choice of resolution and refresh rate.

**[Download the latest release](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/latest)** · [Quick start](#quick-start) · [Watch the setup guide](#watch-the-setup-guide) · [Compare options](#comparison-with-other-idds) · [Get help](#troubleshooting)

![Virtual Driver Control 2.0.0 showing the driver online, a physical monitor, and one virtual display](https://github.com/user-attachments/assets/2ea81660-1e7c-4c50-94d8-6244b6337b8b)

## Quick start

Virtual Display Driver is built for Windows 10 and 11. Installing the driver requires administrator permission. Choose a signed package from the [latest release](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/latest).

| Your setup | Download |
| --- | --- |
| x64 Windows with the Control app | **VirtualDriverControl** portable `.exe` |
| x64 Windows with manual installation | **VirtualDisplayDriver-x64.Driver.Only.zip** |
| ARM64 Windows with manual installation | **VirtualDisplayDriver-ARM64.Driver.Only.zip** |

### Install with Virtual Driver Control

1. Run the portable `.exe` and open **Dashboard**.
2. Under **Display driver lifecycle**, choose **Download & install** and approve the Windows prompt.
3. Once Control shows **Driver online**, set your virtual display count. Open **Windows Settings → System → Display** to arrange the new screen and choose its display mode.
4. Select the virtual display in your streaming, capture, or remote desktop app.

If Windows reports a missing `VCRUNTIME140.dll`, install the Visual C++ Redistributable for your architecture. [Microsoft Visual C++ downloads](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170)

For the driver-only ZIP, extract the archive and follow the manual Device Manager steps. The WinGet package `VirtualDrivers.Virtual-Display-Driver` currently carries the 25.7.23 release. [Manual installation guide](https://github.com/VirtualDrivers/Virtual-Display-Driver/wiki/Installation#manual-installation) · [WinGet manifest](https://github.com/microsoft/winget-pkgs/tree/master/manifests/v/VirtualDrivers/Virtual-Display-Driver)

## Meet Virtual Driver Control 2.0

- **Manage your displays live.** See physical and virtual screens in the same layout, add or remove virtual displays, and configure custom resolutions and fractional refresh rates.
- **Set up HDR, EDID, and GPU selection.** Adjust color settings, inspect an EDID file or export a monitor profile in **EDID Lab**, and choose a render adapter under **GPU**. HDR requires Windows 11 23H2 or later.
- **Manage the driver from one app.** Check the installed version, install updates, restart the device, view logs, and back up or restore driver settings.

### Run from the tray

Right-click **Virtual Driver Control** in the Windows notification area and select **Run in tray only**. Change the display count, toggle common settings, restart the display driver, or open an individual settings panel from the menu. Control remembers tray-only mode when you relaunch. Select **Use full Control window** to bring back the dashboard.

<img src="https://github.com/user-attachments/assets/cee7534b-45a1-458d-a05e-5c69556b4c94" width="320" alt="Virtual Driver Control tray menu with display, color, EDID, GPU, diagnostics, and restart options">

### Fixes in 26.12.2

- Fixed a Direct3D cleanup stall that could make a virtual display driver restart take about a minute.
- Fixed intermittent driver detection in Control that could show **Installed, not responding** while the driver was running.

[Read the 26.12.2 release notes](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/tag/26.12.2)

## Watch the setup guide

MikeTheTech walks through Virtual Display Driver setup in the 25.7.23 release. The [quick start](#quick-start) covers the current Control 2.0 install steps.

<a href="https://youtu.be/jN5YnHlC0fE"><img src="https://github.com/user-attachments/assets/383d840c-8327-439b-a89b-84b271320371" width="640" alt="Watch MikeTheTech’s Virtual Display Driver 25.7.23 Features and Setup Guide on YouTube"></a>

[Watch on YouTube](https://youtu.be/jN5YnHlC0fE)

## Comparison with other IDDs

The chart compares Windows indirect display drivers using project documentation and public packages checked on December 2, 2026. **—** means unavailable in the package shown. A blank cell means the feature was unconfirmed. **INF** marks the IddCx extension declared in the package.

![Comparison of 10 Windows indirect display options by IddCx version, signing, SDR, HDR, hardware cursor, configuration, ARM64, EDID, and fractional refresh rates](docs/images/idd-comparison.png)

<details>
<summary>Text version and project links</summary>

| Project | Iddcx version | Signed | SDR | HDR | H-Cursor | Tweakable | ARM64 Support | Custom EDID | Floating Point Refresh Rates |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [Virtual-Display-Driver (HDR)](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/tag/26.12.2) | 1.10 | ✅ | ✅ (8/10-bit) | ✅ (10/12-bit) | ✅ | ✅ | ✅¹ | ✅ | ✅ |
| [usbmmidd_v2](https://www.amyuni.com/downloads/usbmmidd_v2.zip) | 1.2 INF | ✅ | ✅ (8-bit) | — | — | ✅ | — |  |  |
| [virtual-display-rs](https://github.com/MolotovCherry/virtual-display-rs) | 1.5 | Project cert. | ✅ (8-bit) | — | ✅ | ✅ | — |  |  |
| [parsec-vdd](https://github.com/nomi-san/parsec-vdd) | 1.5 | ✅ | ✅ (8-bit) | — | ✅ | ✅ | — | — |  |
| [IddSampleDriver](https://github.com/ge9/IddSampleDriver) | 1.2 | Test cert. | ✅ (8-bit) | — | — | ✅ | — |  |  |
| [RustDeskIddDriver](https://github.com/rustdesk-org/RustDeskIddDriver) | 1.2 INF | Test cert. | ✅ (8-bit) | — | — |  | — |  |  |
| [Apollo / SudoVDA](https://github.com/ClassicOldSong/Apollo) | 1.10 | Project cert. | ✅ (8/10-bit) | ✅² (10/12-bit) |  | ✅ | — |  |  |
| [Foundation Sunshine / ZakoDisplay](https://github.com/AlkaidLab/foundation-sunshine) | 1.10 | Test cert.³ | ✅ (10-bit) | ✅ (12-bit) | ✅ | ✅ | — | ✅ |  |
| [Easy Virtual Display⁴](https://github.com/KtzeAbyss/Easy-Virtual-Display/releases/tag/v0.2.0) | 1.5 | ✅ | ✅ (8-bit) | — | ✅ | ✅ | — | — |  |
| [Parsec Virtual Displays⁴](https://support.parsec.app/hc/en-us/articles/32381733729044-Multiple-Monitors-and-Virtual-Displays) | 1.5 | ✅ | ✅ (8-bit) | — | ✅ | Limited | — | — |  |

</details>

A checkmark under **Signed** indicates release signing. Project and test certificates are labeled separately.

1. Virtual Display Driver 26.12.2 includes a signed ARM64 driver-only package. VDD HDR is available on Windows 11 23H2 and later. [Release packages](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/tag/26.12.2)
2. SudoVDA documents full HDR support on Windows 11 24H2. Availability on 23H2 varies. [SudoVDA documentation](https://github.com/SudoMaker/SudoVDA)
3. The test certificate is from the standalone ZakoDisplay 0.18.2 package. [ZakoDisplay release](https://github.com/qiin2333/zako-vdd/releases/tag/v0.18.2)
4. Easy Virtual Display and nomi-san/parsec-vdd bundle Parsec VDD 0.45. The Parsec row describes that same driver in Parsec’s own app. [Easy Virtual Display 0.2.0](https://github.com/KtzeAbyss/Easy-Virtual-Display/releases/tag/v0.2.0) · [Parsec setup](https://support.parsec.app/hc/en-us/articles/32381178803604-VDD-Overview-Prerequisites-and-Installation)

## Advanced setup

For manual configuration, the default settings file is `C:\VirtualDisplayDriver\vdd_settings.xml`. It holds the virtual display count, custom resolutions and refresh rates, GPU selection, and driver options. Use Control to preview settings changes and restore backups, or edit the XML directly. [Configuration reference](https://github.com/VirtualDrivers/Virtual-Display-Driver/wiki/How-to-configure-the-driver)

The community PowerShell scripts cover tasks such as changing the resolution, toggling a display, and managing the driver. [Community scripts](https://github.com/VirtualDrivers/Virtual-Display-Driver/tree/master/Community%20Scripts)

## Troubleshooting

- **The virtual monitor is missing.** Check for **Virtual Display Driver** under **Device Manager → Display adapters**, then confirm that the virtual display count in Control is at least one. Use **Identify** in Windows Display settings to locate the screen.
- **You’re planning a major GPU or chipset driver update.** Uninstall Virtual Display Driver, complete the hardware driver update, then reinstall Virtual Display Driver.
- **Your physical monitor stays black after an update.** Start Windows in Safe Mode, remove **Virtual Display Driver** under **Device Manager → Display adapters**, and restart Windows. [Windows Safe Mode](https://support.microsoft.com/en-us/windows/experience/startup-boot/windows-startup-settings) · [VDD uninstall guide](https://github.com/VirtualDrivers/Virtual-Display-Driver/wiki/Uninstalling-Virtual-Display-Driver)

When reporting a bug, include your Windows build, GPU and graphics driver version, VDD build, Control version, and the steps that reproduce it. Attach the relevant Console entries or driver log. [Search or open a GitHub issue](https://github.com/VirtualDrivers/Virtual-Display-Driver/issues)

## Build from source

Clone the repository with its Windows Driver Frameworks headers submodule.

```bash
git clone --recurse-submodules https://github.com/VirtualDrivers/Virtual-Display-Driver.git
```

For an existing checkout, initialize the submodule with `git submodule update --init --recursive`.

On Windows, install Visual Studio with C++ build tools and a matching Windows SDK and Windows Driver Kit. Open `Virtual Display Driver (HDR)/MttVDD.sln` and select the target architecture before building. [Build guide](https://github.com/VirtualDrivers/Virtual-Display-Driver/wiki/Build-your-own-version-of-VDD) · [CI build configuration](https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/.github/workflows/ci-validation.yml)

The companion app has its own source repository. [Virtual Driver Control on GitHub](https://github.com/VirtualDrivers/Virtual-Driver-Control)

## Credits and license

Created and maintained by [MikeTheTech](https://github.com/itsmikethetech). Thanks to [Jocke](https://github.com/zjoasan) for scripts, EDID integration, and installer work, and [Bud](https://github.com/bud3699) for leading earlier driver development.

Thanks to [@ye4241](https://github.com/ye4241) for WinGet packaging, [Roshkins](https://github.com/roshkins/IddSampleDriver) for the original repository, [Baloukj](https://github.com/baloukj/IddSampleDriver) for 8-bit and 10-bit support, [Anakngtokwa](https://github.com/Anakngtokwa) for locating driver sources, [AKATrevorJay](https://github.com/akatrevorjay/edid-generator) for the high-resolution EDID, and [LexTrack](https://github.com/lextrack/) for MiniScreenRecorder. The project builds on the [Microsoft Indirect Display Driver sample](https://github.com/microsoft/Windows-driver-samples/tree/main/video/IndirectDisplay). Thanks to Lune Studios for its 32-bit float audio work.

Free code signing on Windows provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

Released under the [MIT License](https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/LICENSE). Find more projects at [PyroSoft](https://pyrosoft.pro/).
