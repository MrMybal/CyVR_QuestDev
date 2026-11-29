// Copyright (c) 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include "quest/updates.hpp"
#include "quest/backend.hpp"
#include "cyinstaller/cyinstall_client.hpp"
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace quest {
namespace {
using Json = nlohmann::json;
bool activeWindow(void* job){
    JOBOBJECT_BASIC_ACCOUNTING_INFORMATION information{};
    return job&&QueryInformationJobObject(job,JobObjectBasicAccountingInformation,&information,sizeof(information),nullptr)&&information.ActiveProcesses>0;
}
Json read(const std::filesystem::path& path) {
    if (!std::filesystem::is_regular_file(path) || std::filesystem::file_size(path) > 1024*1024)
        throw std::runtime_error("Invalid CyInstaller installation record");
    std::ifstream stream(path); Json value; stream >> value; return value;
}
bool portableHint(const std::filesystem::path& root){
    if(std::filesystem::exists(root/L"_cyinstall/portable.json"))return true;
    try{return read(root/L"_cyinstall/app-install.json").value("portable",false);}catch(const std::exception&){return false;}
}
Json record(const std::filesystem::path& root) {
    auto value = read(root/L"_cyinstall/app-install.json");
    if (value.value("schema_version",0)!=1 || value.value("app_id",std::string())!=InstallerAppId)
        throw std::runtime_error("This CyInstaller record does not belong to QuestDev");
    if(value.value("portable",false)){
        const auto marker=read(root/L"_cyinstall/portable.json");
        if(marker.value("portable_format",0)!=1||marker.value("app_id",std::string())!=InstallerAppId||value.at("install_dir")!=".")
            throw std::runtime_error("Invalid QuestDev portable identity");
        const auto base=std::filesystem::weakly_canonical(root);
        const auto engine=std::filesystem::weakly_canonical(root/L"_cyinstall").lexically_relative(base);
        if(engine.empty()||engine==L"."||*engine.begin()==L"..")
            throw std::runtime_error("Portable engine escapes its folder");
        for(const auto* key:{"config","data","cache","logs"}){
            auto path=std::filesystem::u8path(value.at("paths").at(key).get<std::string>());
            if(path.empty()||path.is_absolute())throw std::runtime_error("Portable paths must be relative");
            for(const auto& part:path)if(part==L"..")throw std::runtime_error("Portable path escapes its folder");
            auto resolved=std::filesystem::weakly_canonical(base/path),relative=resolved.lexically_relative(base);
            if(relative.empty()||relative==L"."||*relative.begin()==L"..")throw std::runtime_error("Portable path escapes its folder");
            value["paths"][key]=resolved.u8string();
        }
    }else if(std::filesystem::exists(root/L"_cyinstall/portable.json")||
             !std::filesystem::equivalent(std::filesystem::u8path(value.at("install_dir").get<std::string>()),root))
        throw std::runtime_error("This CyInstaller record does not belong to this installation");
    return value;
}
Json run(const std::filesystem::path& exe, std::vector<std::string> args, const std::atomic<bool>& stop) {
    args.insert(args.begin(), "--json");
    auto output=runProcess(exe.wstring(),args,45000,&stop);
    Json result; std::istringstream lines(output.output); std::string line;
    while(std::getline(lines,line)) {
        auto item=Json::parse(line,nullptr,false);
        if(item.is_object() && item.value("type",std::string())=="result") result=std::move(item);
    }
    if(!result.is_object() || result.value("code",-1)!=output.code || output.timedOut)
        throw std::runtime_error(output.timedOut?"CyInstaller timed out; retry the operation.":"CyInstaller returned no valid final result: "+output.output.substr(0,2000));
    if(output.code!=0 && output.code!=100 && output.code!=102 && output.code!=103)
        throw std::runtime_error(result.value("message",result.value("status",std::string("CyInstaller failed")))+" ("+std::to_string(output.code)+")");
    return result;
}
}
std::filesystem::path executableRoot(){return cyinstall::module_dir();}
std::filesystem::path applicationDataRoot(const std::filesystem::path& root){
    try{auto data=std::filesystem::u8path(record(root).at("paths").at("data").get<std::string>());
        if(data.is_absolute()&&data.filename()==L"assistant")return data.parent_path();
    }catch(const std::exception&){if(portableHint(root))throw;}
    wchar_t local[32768]{};GetEnvironmentVariableW(L"LOCALAPPDATA",local,32768);
    return std::filesystem::path(local)/L"CyVR/QuestDev";
}
std::filesystem::path configurationRoot(const std::filesystem::path& root) {
    try {
        auto config=std::filesystem::u8path(record(root).at("paths").at("config").get<std::string>());
        auto relative=config.lexically_normal().lexically_relative(root.lexically_normal());
        if(config.is_absolute() && (record(root).value("portable",false)||relative.empty() || *relative.begin()==L"..")){
            static std::mutex migration;std::lock_guard<std::mutex> guard(migration);
            std::filesystem::create_directories(config);
            auto legacy=applicationDataRoot(root);
            // Copy only known preferences; retain originals and let existing targets win.
            auto marker=legacy/L"cyinstaller-config-migrated.json";
            if(config!=legacy&&!std::filesystem::exists(marker)){
                for(const auto* name:{L"settings.ini",L"layout.ini",L"ai-profile.json"}){
                    auto old=legacy/name,target=config/name;
                    if(std::filesystem::is_regular_file(old)&&!std::filesystem::exists(target))
                        std::filesystem::copy_file(old,target,std::filesystem::copy_options::skip_existing);
                }
                std::ofstream saved(marker);saved<<"{\"schema_version\":1}";
                if(!saved)throw std::runtime_error("Cannot save configuration migration");
            }
            return config;
        }
    }catch(const std::exception&){if(portableHint(root))throw;}
    wchar_t local[32768]{};GetEnvironmentVariableW(L"LOCALAPPDATA",local,32768);
    return std::filesystem::path(local)/L"CyVR/QuestDev";
}
Updates::Updates(std::filesystem::path root,bool development):root_(std::move(root)) {
    state_={{"managed",false},{"busy",false},{"phase",development?"development":"bootstrap"},{"channel","beta"},{"auto_check",false},{"startupChecked",false}};
    if(development)return;
    if(!std::filesystem::exists(root_/L"_cyinstall"))return;
    busy_=true;worker_=std::thread([this]{initialize();});
}
Updates::~Updates(){stop_=true;if(worker_.joinable())worker_.join();if(windowProcess_)CloseHandle(windowProcess_);if(windowJob_){
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits{};limits.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_BREAKAWAY_OK;
    SetInformationJobObject(windowJob_,JobObjectExtendedLimitInformation,&limits,sizeof(limits));CloseHandle(windowJob_);
}}
Json Updates::state()const{std::lock_guard<std::mutex> guard(mutex_);auto value=state_;value["busy"]=busy_.load();value["windowOpen"]=activeWindow(windowJob_);return value;}
void Updates::publish(const Json& fields){std::lock_guard<std::mutex> guard(mutex_);state_.update(fields);}
void Updates::initialize(){
    try {
        auto installed=record(root_);
        auto manifest=read(root_/L"_cyinstall/cyinstaller.json");
        if(manifest.at("app").at("id")!=InstallerAppId || !std::filesystem::is_regular_file(root_/L"_cyinstall/cyinstall.exe") || !std::filesystem::is_regular_file(root_/L"_cyinstall/cyinstall-ui.exe"))
            throw std::runtime_error("CyInstaller needs repair; use the official setup.");
        auto cli=root_/L"_cyinstall/cyinstall.exe";
        run(cli,{"info"},stop_); // The engine verifies that a real receipt exists.
        auto started=run(cli,{"startup"},stop_);
        publish({{"managed",true},{"portable",installed.value("portable",false)},{"startupChecked",true},{"rollbackSuggested",started.value("code",0)==103},{"phase","ready"},{"error",""}});
        if(started.value("code",0)==103){busy_=false;return;}
        // Import only equivalent old preferences, once, through the engine.
        auto marker=configurationRoot(root_)/L"cyinstaller-preferences-migrated.json";
        if(!std::filesystem::exists(marker)){
            auto legacy=applicationDataRoot(root_)/L"updates/preferences.json";
            if(std::filesystem::is_regular_file(legacy)) {
                auto old=read(legacy);
                if(old.contains("channel") && old["channel"].is_string()){
                    auto channel=old["channel"].get<std::string>();
                    if(channel=="alpha" || channel=="stable")run(cli,{"config","set","channel",channel=="alpha"?"beta":"stable"},stop_);
                }
                if(old.contains("autoCheck") && old["autoCheck"].is_boolean())run(cli,{"config","set","auto_check",old["autoCheck"].get<bool>()?"true":"false"},stop_);
            }
            std::filesystem::create_directories(marker.parent_path());std::ofstream saved(marker);saved<<"{\"schema_version\":1}";if(!saved)throw std::runtime_error("Cannot save update preference migration");
        }
        for(const auto* key:{"channel","auto_check"}){auto preference=run(cli,{"config","get",key},stop_);if(preference.contains("value"))publish({{key,preference["value"]}});}
        publish({{"phase","ready"}});
    }catch(const std::exception& e){publish({{"phase","error"},{"error",e.what()}});}
    busy_=false;
}
bool Updates::request(const std::vector<std::string>& arguments){
    if(activeWindow(windowJob_))return false;
    if(!state().value("managed",false) || busy_.exchange(true))return false;
    if(worker_.joinable())worker_.join();
    worker_=std::thread([this,arguments]{execute(arguments);});return true;
}
void Updates::execute(std::vector<std::string> args){
    try{publish({{"phase","checking"},{"error",""},{"result",Json::object()}});auto result=run(root_/L"_cyinstall/cyinstall.exe",args,stop_);
        publish({{"phase","ready"},{"result",result}});
        if(args==std::vector<std::string>{"confirm"}) {
            // Confirm health before a potentially slow automatic network check.
            publish({{"confirmed",true},{"phase","checking"}});
            auto checked=run(root_/L"_cyinstall/cyinstall.exe",{"check","--auto"},stop_);
            publish({{"phase","ready"},{"result",checked}});
        }
        if(args.size()>2 && args[0]=="config"){
            auto preference=run(root_/L"_cyinstall/cyinstall.exe",{"config","get",args[2]},stop_);
            if(preference.contains("value"))publish({{args[2],preference["value"]}});
        }
    }catch(const std::exception& e){publish({{"phase","error"},{"error",e.what()}});}busy_=false;
}
void Updates::confirmHealthy(){
    auto current=state();
    if(!confirmationRequested_ && current.value("startupChecked",false) && !current.value("rollbackSuggested",false) && request({"confirm"}))confirmationRequested_=true;
}
bool Updates::openWindow(bool startup){
    if(!state().value("managed",false) || busy_)return false;
    if(activeWindow(windowJob_))return true;
    if(windowProcess_){CloseHandle(windowProcess_);windowProcess_=nullptr;}
    if(windowJob_){CloseHandle(windowJob_);windowJob_=nullptr;}
    auto exe=root_/L"_cyinstall/cyinstall-ui.exe";
    std::vector<std::wstring> args=startup?std::vector<std::wstring>{L"startup"}:std::vector<std::wstring>{L"update",L"ui"};
    args.insert(args.end(),{L"--wait-pid",std::to_wstring(GetCurrentProcessId()),L"--relaunch"});
    auto command=cyinstall::detail::command_line(exe,args);STARTUPINFOW info{};info.cb=sizeof(info);PROCESS_INFORMATION process{};
    auto flags=CREATE_NO_WINDOW|CREATE_NEW_PROCESS_GROUP|CREATE_BREAKAWAY_FROM_JOB|CREATE_SUSPENDED;
    if(!CreateProcessW(exe.c_str(),command.data(),nullptr,nullptr,FALSE,flags,nullptr,exe.parent_path().c_str(),&info,&process) &&
       !CreateProcessW(exe.c_str(),command.data(),nullptr,nullptr,FALSE,flags&~CREATE_BREAKAWAY_FROM_JOB,nullptr,exe.parent_path().c_str(),&info,&process)){
        publish({{"error","Could not open CyInstaller. Retry or repair the installation."}});return false;
    }
    // The installed UI relocates into a child process. Track the whole tree,
    // without KILL_ON_JOB_CLOSE: accepted updates must survive the app's exit.
    auto job=CreateJobObjectW(nullptr,nullptr);
    if(!job||!AssignProcessToJobObject(job,process.hProcess)){
        TerminateProcess(process.hProcess,1);CloseHandle(process.hThread);CloseHandle(process.hProcess);if(job)CloseHandle(job);
        publish({{"error","Could not track the CyInstaller window. Retry or repair the installation."}});return false;
    }
    windowJob_=job;windowProcess_=process.hProcess;ResumeThread(process.hThread);CloseHandle(process.hThread);return true;
}
}
