// Optional NanoSVG compatibility probe. Compile with the Rack SDK dep/include.
#include <cstdio>
#include <cmath>
#define NANOSVG_IMPLEMENTATION
#include <nanosvg.h>

int main(int argc,char** argv) {
    if(argc<2) return 2;
    for(int i=1;i<argc;++i) {
        NSVGimage* image=nsvgParseFromFile(argv[i],"px",75.f);
        if(!image) { std::fprintf(stderr,"Cannot parse %s\n",argv[i]); return 1; }
        int count=0;
        for(NSVGshape* s=image->shapes;s;s=s->next) ++count;
        bool ok=std::fabs(image->width-300.f)<.01f &&
                std::fabs(image->height-380.f)<.01f && count>100;
        std::printf("%s: %.3f x %.3f px, %d shapes, %s\n",argv[i],image->width,image->height,count,ok?"PASS":"FAIL");
        nsvgDelete(image);
        if(!ok) return 1;
    }
    return 0;
}
