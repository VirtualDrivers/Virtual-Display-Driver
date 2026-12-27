#pragma once

#define NOMINMAX
#include <windows.h>
#include <bugcodes.h>
#include <wudfwdm.h>
#include <wdf.h>
#include <IddCx.h>

#include <dxgi1_5.h>
#include <d3d11_2.h>
#include <avrt.h>
#include <wrl.h>

#include <atomic>
#include <list>
#include <memory>
#include <vector>
#include <map>
#include <mutex>
#include <string>
#include <sstream>

#include "Trace.h"

// Utility function declarations
std::vector<std::string> split(std::string& input, char delimiter);
std::string WStringToString(const std::wstring& wstr);

// Phase 5: Final Integration function declarations
NTSTATUS ValidateEdidIntegration();
NTSTATUS PerformanceMonitor();
NTSTATUS CreateFallbackConfiguration();
NTSTATUS ValidateAndSanitizeConfiguration();
NTSTATUS RunComprehensiveDiagnostics();
NTSTATUS InitializePhase5Integration();

namespace Microsoft
{
    namespace WRL
    {
        namespace Wrappers
        {
            // Adds a wrapper for thread handles to the existing set of WRL handle wrapper classes
            typedef HandleT<HandleTraits::HANDLENullTraits> Thread;
        }
    }
}

namespace Microsoft
{
    namespace IndirectDisp
    {
        /// <summary>
        /// Manages the creation and lifetime of a Direct3D render device.
        /// </summary>
        struct Direct3DDevice
        {
            Direct3DDevice(LUID AdapterLuid);
            Direct3DDevice();
            HRESULT Init();

            LUID AdapterLuid;
            Microsoft::WRL::ComPtr<IDXGIFactory5> DxgiFactory;
            Microsoft::WRL::ComPtr<IDXGIAdapter1> Adapter;
            Microsoft::WRL::ComPtr<ID3D11Device> Device;
            Microsoft::WRL::ComPtr<ID3D11DeviceContext> DeviceContext;
        };

        class IndirectDeviceContext;

        /// <summary>
        /// Manages a thread that consumes buffers from an indirect display swap-chain object.
        /// </summary>
        class SwapChainProcessor
        {
        public:
            SwapChainProcessor(IndirectDeviceContext& adapter, IDDCX_SWAPCHAIN swapChain, LUID renderAdapter);
            ~SwapChainProcessor();
            bool Start(HANDLE newFrameEvent);
            void RequestStop();
            void StopForUnassign();
            bool HasExited() const;

        private:
            static DWORD CALLBACK RunThread(LPVOID Argument);

            void Run();
            void RunCore(const Direct3DDevice& device);
            bool StopRequested() const;

            enum class State { Initializing, Processing, UnassignedBeforeProcessing, Unassigned, Releasing };

            IndirectDeviceContext& m_Adapter;
            IDDCX_SWAPCHAIN m_hSwapChain;
            LUID m_RenderAdapter;
            std::atomic<State> m_State{State::Initializing};
            Microsoft::WRL::Wrappers::Event m_hAvailableBufferEvent;
            Microsoft::WRL::Wrappers::Thread m_hThread;
            Microsoft::WRL::Wrappers::Event m_hTerminateEvent;
            Microsoft::WRL::Wrappers::Event m_hFrameLoopStopped;
            Microsoft::WRL::Wrappers::Event m_hReencodeChangeEvent;
        };

        /// <summary>
        /// Custom comparator for LUID to be used in std::map
        /// </summary>
        struct LuidComparator
        {
            bool operator()(const LUID& a, const LUID& b) const
            {
                if (a.HighPart != b.HighPart)
                    return a.HighPart < b.HighPart;
                return a.LowPart < b.LowPart;
            }
        };

        /// <summary>
        /// Provides a sample implementation of an indirect display driver.
        /// </summary>
        class IndirectDeviceContext
        {
        public:
            IndirectDeviceContext(_In_ WDFDEVICE WdfDevice);
            virtual ~IndirectDeviceContext();

            void InitAdapter();
            void FinishInit();

            // Runtime monitor management (called from the pipe thread). These add or remove
            // monitors on the existing adapter with IddCxMonitorArrival/IddCxMonitorDeparture;
            // they never re-initialise the adapter.
            NTSTATUS SetMonitorCount(unsigned int requestedCount, std::string& result);
            NTSTATUS ReplugMonitors(std::string& result);
            void AdapterGone(); // the device left D0, the adapter and its monitors are gone

            // Upper bound for MaxMonitorsSupported headroom, so the count can grow at runtime.
            static constexpr unsigned int kRuntimeMonitorCapacity = 16;

            NTSTATUS AssignSwapChain(IDDCX_MONITOR Monitor, IDDCX_SWAPCHAIN SwapChain, LUID RenderAdapter, HANDLE NewFrameEvent);
            void UnassignSwapChain(IDDCX_MONITOR Monitor);

        private:
            friend class SwapChainProcessor;

            using ProcessorList = std::list<std::pair<IDDCX_MONITOR, SwapChainProcessor>>;
            void ReapRetiredProcessors();

            // Keep Direct3D releases in WDF device cleanup, after the monitor workers stop.
            std::mutex m_DeviceCacheMutex;
            std::map<LUID, std::shared_ptr<Direct3DDevice>, LuidComparator> m_DeviceCache;
            std::shared_ptr<Direct3DDevice> GetOrCreateDevice(LUID RenderAdapter);
            std::vector<BYTE> m_DisplayId;

            IDDCX_MONITOR CreateMonitor(unsigned int index);
            void RemoveMonitorsFrom(size_t firstIndex); // caller holds m_MonitorsMutex
            void CreateMonitorsUpTo(unsigned int count); // caller holds m_MonitorsMutex

        protected:

            WDFDEVICE m_WdfDevice;
            IDDCX_ADAPTER m_Adapter;

            // m_Monitors[i] is the monitor on connector i. Guarded by m_MonitorsMutex.
            std::mutex m_MonitorsMutex;
            std::vector<IDDCX_MONITOR> m_Monitors;
            bool m_AdapterReady = false;
            unsigned int m_MaxMonitors = 0;

            ProcessorList m_ProcessingThreads;
            ProcessorList m_RetiredProcessors;
            std::mutex m_ProcessingThreadsMutex;

        public:
            static const DISPLAYCONFIG_VIDEO_SIGNAL_INFO s_KnownMonitorModes[];
            static std::vector<BYTE> s_KnownMonitorEdid;
        };
    }
}
