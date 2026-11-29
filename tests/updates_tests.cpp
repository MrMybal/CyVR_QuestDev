// Copyright (c) 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include "quest/updates.hpp"
#include "timing.hpp"
#include <windows.h>
#include <chrono>
#include <fstream>
#include <iostream>
#include <stdexcept>
using Json=nlohmann::json;
using namespace std::chrono_literals;
void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}
void write(const std::filesystem::path& file,const Json& value){std::filesystem::create_directories(file.parent_path());std::ofstream out(file);out<<value.dump();}
Json await(quest::Updates& service){auto deadline=std::chrono::steady_clock::now()+60s;while(service.state().value("busy",false)){require(std::chrono::steady_clock::now()<deadline,"adapter blocked");Sleep(5);}return service.state();}
int main(int argc,char** argv){
    try{
        require(argc==2,"fake engine argument missing");
        auto work=std::filesystem::temp_directory_path()/(L"questdev-cyinstaller-"+std::to_wstring(GetCurrentProcessId())+L"-"+std::to_wstring(GetTickCount64()));
        std::filesystem::create_directories(work); // Kept for inspection; never delete an arbitrary temp tree.
        auto local=work/L"profile";SetEnvironmentVariableW(L"LOCALAPPDATA",local.c_str());
        auto fixture=[&](const std::string& name,Json scenario){
            auto root=work/name;auto engine=root/L"_cyinstall";std::filesystem::create_directories(engine);
            std::filesystem::copy_file(argv[1],engine/L"cyinstall.exe");std::filesystem::copy_file(argv[1],engine/L"cyinstall-ui.exe");
            auto profile=local/name;
            std::filesystem::create_directories(profile);
            write(engine/L"app-install.json",{{"schema_version",1},{"app_id",quest::InstallerAppId},{"install_dir",root.u8string()},{"paths",{{"config",(profile/L"config").u8string()},{"data",(profile/L"assistant").u8string()}}}});
            write(engine/L"cyinstaller.json",{{"app",{{"id",quest::InstallerAppId}}}});write(engine/L"scenario.json",scenario);return root;
        };
        {quest::Updates source(work/L"source",true);require(source.state()["phase"]=="development","development must not run an engine");}
        {quest::Updates portable(work/L"portable");require(!portable.state()["managed"].get<bool>(),"portable is not a managed installation");}
        auto portable=fixture("portable-managed",{{"check",100}});
        write(portable/L"_cyinstall/portable.json",{{"portable_format",1},{"app_id",quest::InstallerAppId}});
        write(portable/L"_cyinstall/app-install.json",{{"schema_version",1},{"app_id",quest::InstallerAppId},{"portable",true},{"install_dir","."},{"paths",{{"config","UserData/config"},{"data","UserData/assistant"},{"cache","UserData/cache"},{"logs","UserData/logs"}}}});
        {quest::Updates service(portable);auto state=await(service);require(state.value("managed",false)&&state.value("portable",false),"portable startup must use its local engine");
            require(std::filesystem::equivalent(quest::configurationRoot(portable),portable/L"UserData/config"),"portable config must remain local");
            require(std::filesystem::equivalent(quest::applicationDataRoot(portable),portable/L"UserData"),"portable data must remain local");}
        auto moved=work/L"moved portable";std::filesystem::rename(portable,moved);
        {quest::Updates service(moved);require(await(service).value("managed",false),"moving a portable folder must preserve its identity");}
        auto broken=Json{{"schema_version",1},{"app_id",quest::InstallerAppId},{"portable",true},{"install_dir","."},{"paths",{{"config","../outside"},{"data","UserData/assistant"},{"cache","UserData/cache"},{"logs","UserData/logs"}}}};
        write(moved/L"_cyinstall/app-install.json",broken);
        {quest::Updates service(moved);require(await(service)["phase"]=="error","escaping portable paths must be rejected");bool refused=false;try{quest::configurationRoot(moved);}catch(const std::exception&){refused=true;}require(refused,"invalid portable paths must not fall back to AppData");}
        auto root=fixture("healthy",{{"check",102}});
        {std::ofstream old(local/L"healthy/settings.ini");old<<"theme=amber-night\n";}
        {quest::Updates service(root);auto state=await(service);require(state["managed"].get<bool>(),"registered startup failed");
            require(std::filesystem::exists(local/L"healthy/config/settings.ini"),"existing preferences were not copied");
            require(std::filesystem::exists(local/L"healthy/settings.ini"),"the original preferences were removed");
            require(service.request({"check"}),"manual check refused");require(!service.request({"check"}),"concurrent engine operation accepted");
            state=await(service);require(state["result"]["code"]==102,"downloaded code must be retained");
            service.confirmHealthy();state=await(service);require(state.value("confirmed",false),"health confirmation missing");
            std::ifstream log(root/L"_cyinstall/arguments.log");std::string all((std::istreambuf_iterator<char>(log)),{});
            require(all.find("[\"--json\",\"check\"]")!=std::string::npos,"manual check must omit --auto");
            require(all.find("[\"--json\",\"check\",\"--auto\"]")!=std::string::npos,"automatic check must use --auto");
            require(service.openWindow(),"update window launch failed");
            auto deadline=std::chrono::steady_clock::now()+fixtureTime(5s);
            while(!std::filesystem::exists(root/L"_cyinstall/ui-child.ready")||!std::filesystem::exists(root/L"_cyinstall/ui-launcher.pid")){require(std::chrono::steady_clock::now()<deadline,"relocated UI did not start");Sleep(5);}
            DWORD launcher=0;{std::ifstream input(root/L"_cyinstall/ui-launcher.pid");input>>launcher;}
            if(auto process=OpenProcess(SYNCHRONIZE,FALSE,launcher)){WaitForSingleObject(process,1000);CloseHandle(process);}
            require(service.state().value("windowOpen",false),"relocated UI must remain tracked after its launcher exits");
            require(!service.request({"check"}),"a second check must not run beside the update window");
            require(service.openWindow(),"existing window should be reused");
            {std::ofstream release(root/L"_cyinstall/ui-child.release");release<<"finish";}
            deadline=std::chrono::steady_clock::now()+fixtureTime(5s);
            while(service.state().value("windowOpen",false)){require(std::chrono::steady_clock::now()<deadline,"relocated UI did not finish");Sleep(5);}
        }
        {quest::Updates service(fixture("signature",{{"check",4}}));await(service);service.request({"check"});auto state=await(service);
            require(state["phase"]=="error"&&state["error"].get<std::string>().find("Signature")!=std::string::npos,"engine failures must not mean up to date");}
        {quest::Updates service(fixture("rollback",{{"startup",103}}));auto state=await(service);require(state.value("rollbackSuggested",false),"103 must request recovery");service.confirmHealthy();require(!service.state().value("confirmed",false),"rollback must not be confirmed healthy");}
        {quest::Updates service(fixture("malformed",{{"malformed",true}}));require(await(service)["phase"]=="error","missing result must fail");}
        auto slow=fixture("slow",{{"slow",true}});auto begin=std::chrono::steady_clock::now();{quest::Updates service(slow);Sleep(30);}
        require(std::chrono::steady_clock::now()-begin<5s,"shutdown must cancel the worker promptly");
        std::cout<<"CyInstaller adapter: lifecycle, preferences, manual/auto checks, errors, rollback and cancellation OK\n";
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
