// Copyright (c) 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include <windows.h>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <json.hpp>
#include "timing.hpp"
int main(int count,char** args){
    using Json=nlohmann::json;
    auto folder=std::filesystem::path(args[0]).parent_path();
    Json arguments=Json::array();for(int i=1;i<count;++i)arguments.push_back(args[i]);
    {std::ofstream log(folder/"arguments.log",std::ios::app);log<<arguments.dump()<<'\n';}
    Json scenario;{std::ifstream file(folder/"scenario.json");if(file)file>>scenario;}
    if(count>1 && std::string(args[1])=="--relocated-fixture"){
        {std::ofstream ready(folder/"ui-child.ready");ready<<GetCurrentProcessId();}
        const auto end=GetTickCount64()+fixtureTime(30000);
        while(!std::filesystem::exists(folder/"ui-child.release")&&GetTickCount64()<end)Sleep(10);
        std::ofstream finished(folder/"ui-child.finished");finished<<"survived";return 0;
    }
    if(std::filesystem::path(args[0]).filename()=="cyinstall-ui.exe"){
        wchar_t path[32768]{};GetModuleFileNameW(nullptr,path,32768);
        std::wstring line=L"\""+std::wstring(path)+L"\" --relocated-fixture";
        STARTUPINFOW info{};info.cb=sizeof(info);PROCESS_INFORMATION process{};
        auto flags=CREATE_NO_WINDOW|CREATE_BREAKAWAY_FROM_JOB;
        if(!CreateProcessW(path,line.data(),nullptr,nullptr,FALSE,flags,nullptr,nullptr,&info,&process) &&
           !CreateProcessW(path,line.data(),nullptr,nullptr,FALSE,flags&~CREATE_BREAKAWAY_FROM_JOB,nullptr,nullptr,&info,&process))return 1;
        CloseHandle(process.hThread);CloseHandle(process.hProcess);
        std::ofstream launched(folder/"ui-launcher.pid");launched<<GetCurrentProcessId();return 0;
    }
    if(scenario.value("slow",false))Sleep(10000);
    int code=0;Json result={{"type","result"},{"code",0},{"status","ok"}};
    if(count>2 && std::string(args[2])=="startup")code=scenario.value("startup",0);
    if(count>2 && std::string(args[2])=="check")code=scenario.value("check",100);
    if(count>4 && std::string(args[2])=="config"){
        auto key=std::string(args[4]);result["key"]=key;result["value"]=key=="channel"?Json("beta"):Json(true);
    }
    result["code"]=code;
    if(code==100||code==102){result["latest_version"]="1.1.0";result["status"]="update_available";}
    if(code==4)result["message"]="Signature verification failed";
    std::cout<<"{\"type\":\"log\",\"message\":\"fixture\"}\n";
    if(!scenario.value("malformed",false))std::cout<<"  "<<result.dump()<<'\n';
    return code;
}
