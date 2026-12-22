extern uint16_t cabinetKeys(void);
static uint32_t getVirtualGamepadButtons(bool inMenu)
{
    static bool wasMenu;
    static uint16_t suppress;
    uint16_t k=cabinetKeys();
    if(wasMenu!=inMenu){suppress=k;wasMenu=inMenu;}
    suppress&=k;
    k&=~suppress;
    uint32_t gp=0;
    bool alt=!inMenu && (k&1);
    if(k&8)   gp|=1u<<(alt?GP_L3:GP_UP);
    if(k&2)   gp|=1u<<(alt?GP_R3:GP_DOWN);
    if(k&16)  gp|=1u<<GP_LEFT;
    if(k&32)  gp|=1u<<GP_RIGHT;
    if(k&64)  gp|=1u<<GP_START;
    if(k&128) gp|=1u<<(inMenu?GP_B:GP_RT);
    if(k&256) gp|=1u<<(alt?GP_B:GP_A);
    if(k&512) gp|=1u<<(inMenu?GP_X:GP_LB);
    if(k&1024)gp|=1u<<(inMenu?GP_Y:GP_RB);
    if(!inMenu && (k&2048))gp|=1u<<GP_X;
    return gp;
}
