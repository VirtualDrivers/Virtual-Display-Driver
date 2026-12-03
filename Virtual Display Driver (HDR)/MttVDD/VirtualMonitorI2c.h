#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <mutex>
#include <utility>
#include <vector>

class VirtualMonitorI2c
{
public:
    explicit VirtualMonitorI2c(const std::vector<uint8_t>& edid) : edid_(edid) {}

    bool Transmit(unsigned int address, const void* data, std::size_t size)
    {
        std::lock_guard<std::mutex> lock(mutex_);
        return TransmitLocked(address, static_cast<const uint8_t*>(data), size);
    }

    bool Receive(unsigned int address, void* data, std::size_t size)
    {
        std::lock_guard<std::mutex> lock(mutex_);
        return ReceiveLocked(address, static_cast<uint8_t*>(data), size);
    }

    bool TransmitAndReceive(unsigned int transmitAddress, const void* transmitData, std::size_t transmitSize,
                            unsigned int receiveAddress, void* receiveData, std::size_t receiveSize)
    {
        std::lock_guard<std::mutex> lock(mutex_);
        return TransmitLocked(transmitAddress, static_cast<const uint8_t*>(transmitData), transmitSize) &&
               ReceiveLocked(receiveAddress, static_cast<uint8_t*>(receiveData), receiveSize);
    }

private:
    static uint8_t Checksum(uint8_t seed, const uint8_t* bytes, std::size_t size)
    {
        for (std::size_t i = 0; i < size; ++i) {
            seed ^= bytes[i];
        }
        return seed;
    }

    bool TransmitLocked(unsigned int address, const uint8_t* data, std::size_t size)
    {
        if (!data || size == 0 || size > 64) {
            return false;
        }
        if (address == 0x30 && size == 1 && !edid_.empty()) {
            segment_ = data[0];
            return true;
        }
        if (address == 0x50 && size == 1 && !edid_.empty()) {
            offset_ = data[0];
            return true;
        }
        if (address != 0x37 && address != 0x6e) {
            return false;
        }

        replySize_ = 0;
        if (size < 3 || data[0] != 0x51 || (data[1] & 0x80) == 0 ||
            static_cast<std::size_t>(data[1] & 0x7f) + 3 != size || Checksum(0x6e, data, size) != 0) {
            return false;
        }

        if (size == 5 && data[2] == 0x01) {
            const uint8_t code = data[3];
            const bool mccsVersion = code == 0xdf;
            reply_ = {0x6e, 0x88, 0x02, static_cast<uint8_t>(mccsVersion ? 0 : 1), code,
                      0, 0, 0, static_cast<uint8_t>(mccsVersion ? 2 : 0), static_cast<uint8_t>(mccsVersion ? 2 : 0)};
            replySize_ = 10;
        }
        else if (size == 6 && data[2] == 0xf3) {
            constexpr char capabilities[] = "(prot(monitor)type(LCD)model(VDD)cmds(01 F3)vcp(DF)mccs_ver(2.2))";
            const std::size_t position = (static_cast<unsigned int>(data[3]) << 8) | data[4];
            const std::size_t available = position < sizeof(capabilities) ? sizeof(capabilities) - position : 0;
            const std::size_t count = std::min<std::size_t>(32, available);
            reply_ = {0x6e, static_cast<uint8_t>(0x80 | (count + 3)), 0xe3, data[3], data[4]};
            if (count) {
                std::memcpy(reply_.data() + 5, capabilities + position, count);
            }
            replySize_ = 5 + count;
        }
        else {
            return false;
        }
        reply_[replySize_] = Checksum(0x50, reply_.data(), replySize_);
        ++replySize_;
        return true;
    }

    bool ReceiveLocked(unsigned int address, uint8_t* data, std::size_t size)
    {
        if (!data || size == 0 || size > 256) {
            return false;
        }
        if (address == 0x50) {
            const std::size_t position = static_cast<std::size_t>(segment_) * 256 + offset_;
            if (position > edid_.size() || size > edid_.size() - position || size > 256u - offset_) {
                return false;
            }
            std::memcpy(data, edid_.data() + position, size);
            offset_ = static_cast<uint8_t>(offset_ + size);
            return true;
        }
        if (address != 0x37 && address != 0x6f) {
            return false;
        }
        if (replySize_ == 0) {
            reply_ = {0x6e, 0x80, 0xbe};
            replySize_ = 3;
        }
        if (size < replySize_) {
            return false;
        }
        std::memcpy(data, reply_.data(), replySize_);
        std::fill(data + replySize_, data + size, uint8_t{0});
        replySize_ = 0;
        return true;
    }

    std::mutex mutex_;
    std::vector<uint8_t> edid_;
    uint8_t segment_ = 0;
    uint8_t offset_ = 0;
    std::array<uint8_t, 38> reply_{};
    std::size_t replySize_ = 0;
};
