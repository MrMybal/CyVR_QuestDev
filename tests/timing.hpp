// Copyright (c) 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <algorithm>
#include <chrono>
#include <cstdlib>

// Host-load tolerance for process fixtures, never an application setting.
inline int fixtureTimeScale(){
#ifdef _MSC_VER
    char* value=nullptr;
    std::size_t length=0;
    if(_dupenv_s(&value,&length,"QUESTDEV_TEST_TIMEOUT_SCALE")!=0)return 1;
    const int scale=value?std::clamp(std::atoi(value),1,10):1;
    std::free(value);
    return scale;
#else
    const auto* value=std::getenv("QUESTDEV_TEST_TIMEOUT_SCALE");
    return value?std::clamp(std::atoi(value),1,10):1;
#endif
}
template<class T> inline T fixtureTime(T value){return value*fixtureTimeScale();}
