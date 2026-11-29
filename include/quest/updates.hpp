// Copyright (c) 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <json.hpp>
#include <atomic>
#include <filesystem>
#include <mutex>
#include <thread>
#include <vector>

namespace quest {
inline constexpr const char* InstallerAppId = "mrmybal.cyvr.questdev";
std::filesystem::path executableRoot();
std::filesystem::path configurationRoot(const std::filesystem::path& root = executableRoot());
std::filesystem::path applicationDataRoot(const std::filesystem::path& root = executableRoot());
// A bounded process adapter only. CyInstaller owns releases, signatures and files.
class Updates {
public:
    explicit Updates(std::filesystem::path root = executableRoot(), bool development = false);
    ~Updates();
    nlohmann::json state() const;
    bool request(const std::vector<std::string>& arguments);
    bool openWindow(bool startup = false);
    void confirmHealthy();
private:
    void initialize();
    void execute(std::vector<std::string> arguments);
    void publish(const nlohmann::json& fields);
    std::filesystem::path root_;
    mutable std::mutex mutex_;
    nlohmann::json state_;
    std::thread worker_;
    std::atomic<bool> stop_{false}, busy_{false};
    bool confirmationRequested_{};
    void* windowProcess_{};
    void* windowJob_{};
};
}
