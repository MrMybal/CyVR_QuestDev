// Copyright (c) 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only

#pragma once
#include "quest/backend.hpp"
#include "quest/updates.hpp"
#include <memory>

namespace quest {
struct Options { bool demo{},compare{},mirrorSetup{},updatesSettings{},logSettings{},filesSplit{},filesQueue{},logRaw{},logDescending{},uiFixtures{},compact{}; int page{},pluginTab{},logSort{}; std::wstring adb,metricsCsv,scrcpy; std::string package,plugin,locale,updatedFrom;std::shared_ptr<Updates> updates;void* graphicsDevice{};void* windowHandle{}; };
class App {
public:
    explicit App(Options options);
    ~App();
    void frame();
    std::string diagnostics() const;
    bool readyForUpdate() const;
    bool canClose();
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};
}
