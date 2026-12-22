"""Quake controls and interrupted save regression checks. No game files needed."""
import os, shutil, subprocess, tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
zig=os.environ.get("ZIG") or shutil.which("zig")
if not zig:
    raise SystemExit("Set ZIG to the Zig 0.13.0 executable")
if not (here/'build/app/main/port/esp_input.h').exists() and not (here/'build/app/main/esp_input.h').exists():
    raise SystemExit("Run prepare.py first")
with tempfile.TemporaryDirectory(dir=here/'build') as tmp:
    work=Path(tmp).resolve()
    (work/'roms/quake').mkdir(parents=True)
    (work/'esp_rom_crc.h').write_text('''static uint32_t esp_rom_crc32_le(uint32_t prev,const uint8_t *p,unsigned n){
        uint32_t c=~prev;
        while(n--){c^=*p++; for(int j=0;j<8;j++)c=(c>>1)^((c&1)?0xedb88320:0);}
        return ~c;
    }''')
    src=r'''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#undef assert
#define assert(x) do {if(!(x)){fprintf(stderr,"Failure at %d: %s, errno %d\n",__LINE__,#x,errno);exit(1);}}while(0)
#include "esp_input.h"
#define ESP_LOGW(tag,...) ((void)0)
#define SD_MOUNT_POINT "."
#define EXT_FLASH_VIRTUAL_SIZE 0x10000000u
#define PAK_FILE_OFFSET 4
#define heap_caps_malloc(len,flag) malloc(len)
static unsigned pakSize=123456;
static uint16_t keys;
uint16_t cabinetKeys(void){return keys;}
#include "saves.inc"
#include "buttons.inc"
#define bit(n) (1u<<(n))
static void boot(void){
    free(nvmMapped);
    memset(generations,0,sizeof generations);
    assert(loadPages()==0);
}
int main(void){
    getVirtualGamepadButtons(true);
    keys=256;assert(getVirtualGamepadButtons(true)==bit(GP_A));
    assert(getVirtualGamepadButtons(false)==0);
    keys=0;assert(getVirtualGamepadButtons(false)==0);
    keys=8|128|1024;assert(getVirtualGamepadButtons(false)==(bit(GP_UP)|bit(GP_RT)|bit(GP_RB)));
    keys=512|256;assert(getVirtualGamepadButtons(false)==(bit(GP_A)|bit(GP_LB)));
    keys=1|256|2;assert(getVirtualGamepadButtons(false)==(bit(GP_B)|bit(GP_R3)));
    keys=2048;assert(getVirtualGamepadButtons(false)==bit(GP_X));
    keys=1|8;assert(getVirtualGamepadButtons(false)==bit(GP_L3));
    keys=64;assert(getVirtualGamepadButtons(false)==bit(GP_START));
    keys=0;assert(getVirtualGamepadButtons(true)==0);
    keys=128;assert(getVirtualGamepadButtons(true)==bit(GP_B));
    keys=512;assert(getVirtualGamepadButtons(true)==bit(GP_X));
    keys=1024;assert(getVirtualGamepadButtons(true)==bit(GP_Y));
    boot();
    for(unsigned i=0;i<Q_PAGES;i++){
        uint8_t x=30+i;
        assert(nvmMapped[i*Q_PAGE]==255);
        nvmExecute(true,i*Q_PAGE,NULL,Q_PAGE);
        nvmExecute(false,i*Q_PAGE,&x,1);
    }
    assert(cabinetCommit());boot();
    for(unsigned i=0;i<Q_PAGES;i++)assert(nvmMapped[i*Q_PAGE]==30+i);
    nvmExecute(false,2*Q_PAGE,"Z",1);
    assert(cabinetCommit());boot();assert(nvmMapped[2*Q_PAGE]=='Z');
    FILE *bad=fopen("./roms/quake/Q2A.SAV","wb");assert(bad);fputc(0,bad);fclose(bad);
    boot();assert(nvmMapped[2*Q_PAGE]==32);
    assert(nvmMapped[Q_PAGE]==31);
    free(nvmMapped);
    puts("Quake controls, all 8 Quake saves + settings and interrupted save fallback passed.");
}'''
    (work/'check.c').write_text(src)
    subprocess.run([zig,'cc','-O1','-I.', '-I'+str(here),'-I'+str(here/'build/app/main/port'),
        '-I'+str(here/'build/app/main'),'check.c','-o','test.exe'],cwd=work,check=True)
    subprocess.run([work/'test.exe'],cwd=work,check=True)
