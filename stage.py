"""Adapt a pinned Quake-ESP32S3 checkout without editing the original."""
from pathlib import Path
import re
from arcade import write


def stage(src, app, pins):
    here = Path(__file__).resolve().parent
    def put(name, data):
        write(app / name, data)
    def splice(s,a,b,t):
        i=s.index(a)
        return s[:i]+t+s[s.index(b,i+len(a)):]
    put('CMakeLists.txt','''cmake_minimum_required(VERSION 3.16)
set(COMPONENTS main)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(quake)
''')
    header = app / 'main/board_config.h'
    config = header.read_text()
    config, n = re.subn(r'(?m)^#define SD_PAK_PATH[ \t]+.*$', '#define SD_PAK_PATH SD_MOUNT_POINT "/roms/quake/PAK0.PAK"', config)
    assert n == 1
    if not pins["codec"]:
        config = config.replace("#define AUDIO_OUTPUT AUDIO_OUTPUT_ES8311", "#define AUDIO_OUTPUT AUDIO_OUTPUT_I2S")
    write(header, config)

    for folder in ['quake','main']:
        for file in (src/folder).rglob('*'):
            if not file.is_file():continue
            name=file.name
            dest=file.relative_to(src)
            if name in ('esp_display.c', 'board_config.h'):
                continue
            if name not in ['esp_main.c','esp_extmem.c','esp_audio.c','esp_input.c','CMakeLists.txt','cvar.h','host_cmd.c','host.c','model.c']:
                put(dest,file.read_bytes())
                continue
            s=file.read_text(encoding='latin1')
            if name=='CMakeLists.txt':
                s=splice(s,'        esp_touch.c','        esp_parallel.c','        cabinet.c\n')
                s=splice(s,'        nvs_flash','\n)','        app_update')
                s=s.replace('-O2;','-Os;').replace('-fpermissive;','')
                s+='\ntarget_compile_definitions($'+'{COMPONENT_LIB} PRIVATE BOARD=BOARD_GENERIC)\n'
            if name=='esp_main.c':
                s=splice(s,'    displayPrintln(1, "Halted.");','static esp_err_t mountSdCard','''    printf("Quake data error: %s\\n",msg);
    displayPrintln(1,"Restarting...");
    vTaskDelay(pdMS_TO_TICKS(3500));
    esp_restart();
}

''')
                s=s.replace('Copy the converted PAK (MCUPackConverter) as PAK0.PAK','Check converted /roms/quake/PAK0.PAK')
                s='extern void cabinetStart(void);\n'+s
                s=splice(s,'void app_main(void)','    boardInit();','''void app_main(void){
''')
                s=s.replace('    boardInit();','    boardInit();\n    cabinetStart();')
                s=splice(s,'    displayPrintln(0, "Quake','    boardBacklightOn();','''    displayPrintln(0,"        Q U A K E");
    displayPrintln(0," ");
    displayPrintln(0,"A  Jump       B  Fire");
    displayPrintln(0,"L/R  Strafe   Start  Menu");
    displayPrintln(0,"Reset  Weapon   Hold  Restart");
    displayPrintln(1,"Loading from microSD...");
''')
                s=splice(s,'    displayPrintln(1, "PSRAM:', '    esp_err_t ret = mountSdCard();','')
                s=splice(s,'    displayPrintln(1, "PAK size:', '    // The stack should','    initKeyboard();\n    parallelInit();\n')
                s=splice(s,'    float statsTime','        // find time spent','    while (1)\n    {\n')
                s=s.replace('sdmmc_card_print_info(stdout, card);','(void)card;')
            if name=='model.c':
                # Windows compilers may pad each packed node by two bytes. The
                # offsets of its fields and the following 28-byte leaves agree.
                assert s.count('    disk_mnode_t dmnode;')==1
                s=s.replace('    disk_mnode_t dmnode;','''    disk_mnode_t dmnode;
    _Static_assert(sizeof(dmnode)==26 && sizeof(mleaf_t)==28, "Unexpected BSP layout");
    int nodeBytes = l->filelen - 4 - 2 * loadmodel->brushModelData->numsurfaces - 28 * numleafs;
    int nodeStride = nodeBytes == 28 * count ? 28 : 26;
    if (count <= 0 || numleafs <= 0 || nodeBytes != nodeStride * count)
        Sys_Error("Invalid BSP node records");''')
                s=s.replace('sizeof(disk_mnode_t) * i, sizeof(disk_mnode_t)','nodeStride * i, sizeof(disk_mnode_t)')
                s=s.replace('numsurfaces + count * sizeof(disk_mnode_t),','numsurfaces + nodeBytes,')
            if name=='esp_input.c':
                s=splice(s,'static uint32_t getVirtualGamepadButtons','void Sys_SendKeyEvents',(here/'buttons.inc').read_text())
            if name=='esp_audio.c':
                s=splice(s,'            out[2 * i] =','        }\n        playIndex','            out[2*i]=out[2*i+1]=(in[f]+in[f+1]-256)*128;\n')
                assert s.count("i2s_channel_write(txChannel, out,") == 1
                s='#include "arcade_hw.h"\n'+s.replace('i2s_channel_write(txChannel, out,', 'arcadeScale(out, sizeof(out));\n        i2s_channel_write(txChannel, out,')
            if name=='cvar.h':
                s=s.replace('cl_forwardspeed, "200"','cl_forwardspeed, "400"').replace('cl_backspeed, "200"','cl_backspeed, "400"')
            if name=='esp_extmem.c':
                s=splice(s,'static const esp_partition_t *nvmPartition;', 'uint32_t extMemGetCacheMisses',(here/'saves.inc').read_text()+'\n')
                s=splice(s,'    nvmPartition = esp_partition_find_first','static const uint8_t* getBlock','    return 0;\n}\n\n')
                s=s.replace('nvmPartition','nvmMapped').replace('pakSize = st.st_size;','pakSize = st.st_size;\n    if(loadPages())return -1;')
                s=s.replace('*address + size > EXT_FLASH_VIRTUAL_SIZE','size > EXT_FLASH_VIRTUAL_SIZE - *address')
            if name in ['host.c','host_cmd.c']:
                s='extern int cabinetCommit(void);\n'+s
                if name=='host.c':
                    end='sizeof(nvm->settings.s.cookie));'
                    assert end in s
                    s=s.replace(end,end+'\n    if(!cabinetCommit()) Con_Printf("Settings write failed\\n");',1)
                else:
                    end='sizeof(nvm->savegames[savegameNumber].s.version));'
                    assert end in s
                    s=s.replace(end,end+'\n    if(!cabinetCommit()){ Con_Printf("Save write failed\\n"); return; }',1)
            put(dest,s.encode('latin1'))
