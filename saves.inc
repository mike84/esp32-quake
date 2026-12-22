// Three-dimensional game state uses pointer values. Keep saves local to this
// firmware layout. Use a pair of checked generations for each logical block.
#include "esp_rom_crc.h"
#include <errno.h>
#define Q_PAGE 65536u
#define Q_PAGES 9u
#ifdef FORCE_TIME_DEMO
#if FORCE_TIME_DEMO
#define Q_TEST_STORE
#endif
#endif
static uint8_t *nvmMapped;
static const uint32_t nvmStart=EXT_FLASH_VIRTUAL_SIZE-Q_PAGE*Q_PAGES;
static uint32_t generations[Q_PAGES];
static unsigned dirty;
static void savePath(char *path,unsigned i,unsigned bank){
    snprintf(path,64,SD_MOUNT_POINT "/roms/quake/Q%u%c.SAV",i,'A'+bank);
}
static int readPage(unsigned i,unsigned bank,uint8_t *dst,uint32_t *generation){
    char path[64];
    savePath(path,i,bank);
    FILE *f=fopen(path,"rb");
    if(!f)return errno==ENOENT ? 0:-1;
    uint32_t h[3];
    bool ok=fread(h,sizeof h,1,f)==1 && h[0]==0x314d5651 && h[1] && (h[1]&1)==bank &&
        fread(dst,Q_PAGE,1,f)==1 && h[2]==esp_rom_crc32_le(h[1],dst,Q_PAGE);
    bool err=ferror(f);
    fclose(f);
    if(err)return -1;
    if(ok)*generation=h[1];
    else ESP_LOGW(TAG,"Ignoring incomplete page %s",path);
    return ok;
}
static int loadPages(void){
    if(pakSize>nvmStart-PAK_FILE_OFFSET)return -1;
    nvmMapped=heap_caps_malloc(Q_PAGE*Q_PAGES,MALLOC_CAP_SPIRAM);
    if(!nvmMapped)return -1;
    memset(nvmMapped,0xff,Q_PAGE*Q_PAGES);
#ifndef Q_TEST_STORE
    uint8_t *tmp=heap_caps_malloc(Q_PAGE,MALLOC_CAP_SPIRAM);
    if(!tmp)return -1;
    for(unsigned i=0;i<Q_PAGES;i++)for(unsigned b=0;b<2;b++){
        uint32_t g=0;
        int r=readPage(i,b,tmp,&g);
        if(r<0){free(tmp);return -1;}
        if(r && g>generations[i]){
            memcpy(nvmMapped+i*Q_PAGE,tmp,Q_PAGE);
            generations[i]=g;
        }
    }
    free(tmp);
#endif
    return 0;
}
static void nvmExecute(bool erase,uint32_t off,const void *buf,uint32_t len){
    if(erase)memset(nvmMapped+off,0xff,len);
    else memcpy(nvmMapped+off,buf,len);
    for(unsigned i=off/Q_PAGE;i<(off+len+Q_PAGE-1)/Q_PAGE;i++)dirty|=1u<<i;
}
int cabinetCommit(void){
#ifndef Q_TEST_STORE
    for(unsigned i=0;i<Q_PAGES;i++)if(dirty&(1u<<i)){
        char path[64];
        uint32_t next=generations[i]+1;
        uint8_t *data=nvmMapped+i*Q_PAGE;
        savePath(path,i,next&1);
        uint32_t h[]={0x314d5651,next,esp_rom_crc32_le(next,data,Q_PAGE)};
        FILE *f=fopen(path,"wb");
        if(!f)return 0;
        bool ok=fwrite(h,sizeof h,1,f)==1 && fwrite(data,Q_PAGE,1,f)==1;
        if(fclose(f)!=0 || !ok)return 0;
        generations[i]=next;
        dirty&=~(1u<<i);
    }
#endif
    return 1;
}
