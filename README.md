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

The chart compares Windows indirect display drivers using published packages, source code, and project documentation checked on December 2, 2026. The IddCx column shows the build target. **D3D12** refers to the driver’s swap-chain interface. **Communication** covers the main ways each driver receives settings or commands. **Floating Point Refresh Rates** means you can configure a fractional rate such as 59.94 Hz. **—** means the feature is unavailable through the package’s supported settings. A blank cell means the feature was unconfirmed.

![Comparison of 10 Windows indirect display options by IddCx version, signing, SDR, HDR, D3D12, hardware cursor, configuration, communication, ARM64, EDID, and fractional refresh rates](docs/images/idd-comparison.png)

<details>
<summary>Text version and project links</summary>

| Project | IddCx version | Signed | SDR | HDR | D3D12 | H-Cursor | Tweakable | Communication | ARM64 Support | Custom EDID | Floating Point Refresh Rates |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [Virtual-Display-Driver (HDR)](https://github.com/VirtualDrivers/Virtual-Display-Driver/pull/537) | 1.11⁵ Draft | ✅¹ | ✅ (8/10-bit) | ✅ (10/12-bit) | ✅ | ✅ | ✅ | XML / Pipes | ✅¹ | ✅ | ✅ |
| [Apollo / SudoVDA](https://github.com/ClassicOldSong/Apollo/releases/tag/v0.4.6) | 1.10 | Project cert. | ✅ (8/10-bit) | ✅² (10/12-bit) | — | ✅ | ✅ | IOCTLs / Registry | — | — | ✅² (HDR path) |
| [Foundation Sunshine / ZakoDisplay](https://github.com/AlkaidLab/foundation-sunshine) | 1.10 | Test cert.³ | ✅ (8/10-bit) | ✅ (10/12-bit) | — | ✅ | ✅ | XML / IOCTLs | — | ✅ | ✅ |
| [parsec-vdd⁴](https://github.com/nomi-san/parsec-vdd/releases/tag/v0.45.1) | 1.9 | ✅ | ✅ (8-bit) | — | — | ✅ | ✅ | IOCTLs / Registry | — |  | — |
| [Easy Virtual Display⁴](https://github.com/KtzeAbyss/Easy-Virtual-Display/releases/tag/v0.2.0) | 1.9 | ✅ | ✅ (8-bit) | — | — | ✅ | ✅ | IOCTLs / Registry | — |  | — |
| [Parsec Virtual Displays⁴](https://support.parsec.app/hc/en-us/articles/32381733729044-Multiple-Monitors-and-Virtual-Displays) | 1.9 | ✅ | ✅ (8-bit) | — | — | ✅ | ✅ | IOCTLs / Registry | — |  | — |
| [virtual-display-rs](https://github.com/MolotovCherry/virtual-display-rs/releases/tag/v0.3.1) | 1.4 | Project cert. | ✅ (8-bit) | — | — | — | ✅ | JSON over pipes · Registry | — | — | — |
| [RustDeskIddDriver](https://github.com/rustdesk-org/RustDeskIddDriver/releases/tag/v0.4) | 1.4 | Test cert. | ✅ (8-bit) | — | — | — | Limited | IOCTLs | — | — | — |
| [usbmmidd_v2](https://www.amyuni.com/downloads/usbmmidd_v2.zip) | 1.2 | ✅ | ✅ (8-bit) | — | — |  | ✅ | CLI / Registry | — |  | — |
| [IddSampleDriver](https://github.com/ge9/IddSampleDriver/releases/tag/0.0.1.4) | 1.0 | Test cert. | ✅ (8-bit) | — | — | — | ✅ | option.txt | — | — | — |

</details>

A checkmark under **Signed** indicates release signing. Project and test certificates are labeled separately.

1. Virtual Display Driver 26.12.2 includes signed x64 and ARM64 driver-only packages. VDD HDR is available on Windows 11 23H2 and later. The driver accepts decimal refresh rates in its XML settings. [Release packages](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/tag/26.12.2) · [Refresh rate settings code](https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/26.12.2/Virtual%20Display%20Driver%20%28HDR%29/MttVDD/Driver.cpp#L2619-L2631)
2. Apollo 0.4.6 documents fractional rates such as 59.95 Hz. SudoVDA keeps millihertz precision on its HDR-capable mode path and rounds to whole Hz on the legacy path. SudoVDA documents full HDR support on Windows 11 24H2. [Apollo configuration](https://github.com/ClassicOldSong/Apollo/blob/v0.4.6/docs/configuration.md) · [SudoVDA mode code](https://github.com/SudoMaker/SudoVDA/blob/a4b09fa2aa731a964d0cb5d139cb1e6240e4da12/Virtual%20Display%20Driver%20%28HDR%29/SudoVDA/Driver.cpp#L159-L175) · [SudoVDA documentation](https://github.com/SudoMaker/SudoVDA)
3. The ZakoDisplay 0.18.2 package uses a test certificate and accepts decimal refresh rates in its XML settings. Foundation Sunshine also offers an older Windows 10 driver package. [Foundation package versions](https://github.com/AlkaidLab/foundation-sunshine/blob/master/third_party/licenses/README.md) · [ZakoDisplay refresh settings](https://github.com/qiin2333/zako-vdd/blob/v0.18.2/ZakoVDD/Config/DriverSettings.cpp#L253-L293)
4. All three entries use Parsec VDD 0.45. The driver accepts whole-Hz custom modes through the registry. The checked driver binary targets IddCx 1.9 and its INF declares 1.2. [Parsec driver package](https://builds.parsec.app/vdd/parsec-vdd-0.45.0.0.exe) · [Parsec advanced configuration](https://support.parsec.app/hc/en-us/articles/32361359271444-VDD-Advanced-Configuration) · [Easy Virtual Display driver download](https://github.com/KtzeAbyss/Easy-Virtual-Display/blob/v0.2.0/scripts/fetch-vdd.mjs)
5. The VDD development candidate targets IddCx 1.11 and uses D3D12 automatically on compatible systems. The downloadable 26.12.2 release targets IddCx 1.10. D3D12 needs a compatible Windows runtime and graphics adapter. [IddCx 1.11 candidate](https://github.com/VirtualDrivers/Virtual-Display-Driver/pull/537) · [Microsoft’s IddCx 1.11 documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/display/iddcx1-dot-11-updates)

In VDD, Control sends live commands over a named pipe and saves settings to XML. SudoVDA uses Windows device I/O control calls (IOCTLs) for live commands and the registry for settings. ZakoDisplay 0.18.2 uses XML with registry overrides and an IOCTL control interface. [VDD control transport](https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/26.12.2/Virtual%20Display%20Driver%20%28HDR%29/MttVDD/Driver.cpp) · [SudoVDA commands](https://github.com/SudoMaker/SudoVDA/blob/a4b09fa2aa731a964d0cb5d139cb1e6240e4da12/Common/Include/sudovda-ioctl.h) · [SudoVDA settings](https://github.com/SudoMaker/SudoVDA#config) · [ZakoDisplay control transport](https://github.com/qiin2333/zako-vdd/blob/v0.18.2/ZakoVDD/Control/ControlTransport.cpp)

The Parsec driver receives device commands over IOCTLs and reads custom modes from the registry. virtual-display-rs sends JSON over a named pipe and stores its monitor settings in the registry. RustDeskIddDriver uses IOCTLs. Amyuni exposes a `deviceinstaller` command-line tool and registry settings. ge9’s IddSampleDriver reads the monitor count and modes from `option.txt`. [Parsec controller source](https://github.com/nomi-san/parsec-vdd/blob/v0.45.1/app/ParsecVDD.cs) · [virtual-display-rs control transport](https://github.com/MolotovCherry/virtual-display-rs/blob/v0.3.1/virtual-display-driver/src/monitor_listener.rs) · [RustDesk control interface](https://github.com/rustdesk-org/RustDeskIddDriver/blob/v0.4/RustDeskIddDriver/Public.h) · [Amyuni package](https://www.amyuni.com/downloads/usbmmidd_v2.zip) · [ge9 configuration](https://github.com/ge9/IddSampleDriver/tree/0.0.1.4#configuration)

virtual-display-rs, RustDeskIddDriver, and ge9’s IddSampleDriver use integer-Hz mode inputs. Amyuni’s package documents custom width and height through the registry and supplies no refresh-rate setting. [virtual-display-rs mode code](https://github.com/MolotovCherry/virtual-display-rs/blob/v0.3.1/virtual-display-driver/src/callbacks.rs#L169-L187) · [RustDeskIddDriver mode code](https://github.com/rustdesk-org/RustDeskIddDriver/blob/v0.4/RustDeskIddDriver/Driver.cpp#L100-L111) · [IddSampleDriver settings code](https://github.com/ge9/IddSampleDriver/blob/0.0.1.4/IddSampleDriver/Driver.cpp#L115-L122) · [Amyuni package and instructions](https://www.amyuni.com/downloads/usbmmidd_v2.zip)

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
