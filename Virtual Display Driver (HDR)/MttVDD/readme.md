# Get 5 virtual monitors for the price of zero!

# Steps (for experienced pros only!!!)
1. Download the latest release as a zip file.

2. As an administrator, Run the *.bat file to add the driver certificate as a trusted root certificate.

3. Don't install the inf. Open device manager, click on any device, then click on the "Action" menu and click "Add Legacy Hardware"

4. Select "Add hardware from a list (Advanced)" and then select Display adapters

5. Click "Have Disk..." and click the "Browse..." button. Navigate to the extracted files and select the inf file.

6. You are done! Go to display settings to customize the resolution of the additional displays. These displays show up in Oculus and should be able to be streamed from.

## IddCx 1.11 options

Build the x64 or ARM64 driver with the Windows 28000 SDK and WDK. The release build keeps the existing minimum IddCx target. The driver queries Windows for the individual 1.11 capabilities before creating an adapter.

| Setting | Behavior |
| --- | --- |
| `D3D12SwapChain` | Automatically use D3D12 for IddCx buffers on compatible Windows runtimes and GPUs. Defaults to `true`. The driver uses D3D11 when D3D12 is unavailable or this setting is `false`. |
| `CustomDisplayId` | Read `user_displayid.bin` from the configuration folder as a standalone DisplayID descriptor. Windows must support DisplayID-only monitor descriptions. The driver falls back to EDID when the file is unavailable or Windows rejects it. |
| `VirtualI2c` | Enable the atomic I2C callback and the paired legacy callbacks on compatible runtimes. The virtual display serves its EDID and read-only DDC/CI identity queries. |
| `StaticDesktopReencodeFrameCount` | Set the adapter’s initial static desktop reencode count. The default is `0`. |

`CustomDisplayId` and `VirtualI2c` default to `false`. Restart the driver after changing the XML or registry settings.

Virtual Driver Control 2.0.0 can remove these XML fields when it saves. To keep the settings across Control saves, use DWORD values in `HKLM\SOFTWARE\MikeTheTech\VirtualDisplayDriver`. Set `CUSTOMDISPLAYID` or `VIRTUALI2C` to `1` to enable them. To force D3D11, set `<D3D12SwapChain>false</D3D12SwapChain>` in the XML and clear any enabling `D3D12SWAPCHAIN` registry value. To disable an override, remove the DWORD and leave the corresponding XML option disabled. Set `STATICDESKTOPREENCODEFRAMECOUNT` to a value from `0` to `2147483647` for the initial count.

In the Control console, `GETIDDCXFEATURES` returns the OS feature mask. Run Control as an administrator to queue a `SETREENCODECOUNT <unsigned integer>` override for current and subsequent swap chains until the driver restarts. Driver logs report the result of applying the override. [Microsoft’s IddCx 1.11 documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/display/iddcx1-dot-11-updates)
