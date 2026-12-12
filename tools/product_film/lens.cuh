struct Sample {V c; float depth;};
FN Sample scene(float u,float y,const Shot &s,int H){
    float t=s.time;
    float scale=s.height/s.radius;
    V rd=norm(s.fw+scale*(s.rt*(u-s.shiftX)+s.up*(y-s.shiftY)));
    float start=fmaxf(.001f,s.radius-(s.mode==1?1.49f:2.2f+3.8f*s.split));
    float end=s.radius+2.9f+3.38f*s.split;
    float floorDist=rd.y<-.0001f?(-1.002f-s.ro.y)/rd.y:100.f;
    if(s.mode==1 || s.split>0)floorDist=100.f;
    float px=s.height/H;
    Hit hit=trace(s.ro,rd,s,start,fminf(floorDist,end),fminf(.00054f,px*.23f));
    V color;
    float depth=hit.d*dot(s.fw,rd);
    if(hit.id>0){
        V p=s.ro+rd*hit.d;
        V n=normal(p,fminf(.001f,.38f*px),s);
        float ao=occlusion(p,n,s);
        V key=norm(v(-.72f+.21f*sinf(t*1.1f),.91f,.856f));
        if(s.mode==1) key=norm(v(-.47f,.66f,1.02f));
        float shadow=visibility(p,n,key,s);
        Mat m=surface(p,n,hit.id,px,s);
        color=illuminate(p,rd,n,m,hit.id,s,ao,shadow,key);
        if(s.split<=0 && s.mode==0)color=color*(.67f+.33f*smooth(-1.f,-.78f,p.y));
    }else{
        V bg=sky(u,y,s);
        if(s.day>0)bg=mix(bg,garden(rd,s),s.day);
        depth=s.radius+6;
        color=bg;
        if(floorDist<100.f){
            V p=s.ro+rd*floorDist;
            color=desk(p,rd,s,bg,u,y);
            depth=fminf(depth,floorDist*dot(s.fw,rd));
        }
        if(t>=32 && t<36)color=workstation(s.ro,rd,depth,color,s);
    }
    return Sample{color,depth};
}
extern "C" __global__ void render(Sample *img,Shot *shots,int W,int H,int spp){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    if(x>=W || y>=H)return;
    V c=v(0);
    float z=0;
    for(int i=0;i<spp;i++){
        float offx=(float(i)+.5f)/spp,offy=fract(offx*(spp==4?3.f:5.f));
        if(spp==4){offy=(i==0?.375f:i==1?.875f:i==2?.125f:.625f);}
        float u=(x+offx-.5f*W)/H,yy=(.5f*H-y-offy)/H;
        Sample sample=scene(u,yy,shots[i],H);
        c=c+sample.c;
        z+=sample.depth;
    }
    img[y*W+x]=Sample{c/float(spp),z/spp};
}
D float circle(float depth,const Shot &s,int H){
    return fminf(H*.027f,s.blur*H*fabsf(1.f-s.focus/depth));
}
D int pix(int x,int y,int W,int H){
    return min(max(x,0),W-1)+min(max(y,0),H-1)*W;
}
// Spiral aperture gather with foreground rejection to keep silhouette edges.
extern "C" __global__ void lens(Sample *img,V *out,Shot *shots,int W,int H,int spp){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    if(x>=W || y>=H)return;
    const Shot &s=shots[spp/2];
    Sample a=img[y*W+x];
    float rad=circle(a.depth,s,H);
    V c=a.c;float k=1;
    if(rad>.42f){
        int taps=rad<3.f?14:46;
        float phase=hash(float((x+y*W)%107123))*6.28f;
        for(int i=0;i<taps;i++){
            float f=rad*sqrtf((i+.5f)/taps),theta=phase+i*2.399963f;
            Sample b=img[pix(x+__float2int_rn(f*cosf(theta)),y+__float2int_rn(f*sinf(theta)),W,H)];
            float w=b.depth>a.depth?1.f:smooth(f-1.66f,f+.91f,circle(b.depth,s,H));
            w*=1.f-smooth(.18f,.92f,a.depth-b.depth);
            c=c+b.c*w;
            k+=w;
        }
    }
    out[y*W+x]=c/k;
}

// A family of continuously advected strands. The flow converges on the mesh
// during the sensor shot and passes in front of the lens in the breeze shot.
D float easeFlow(float x){return smooth(0,.49f,x)*smooth(4,3.21f,x);}
FN V current(float x,float y,float depth,const Shot &s){
    float t=s.time;
    bool sensor=s.mode==1,air=t>=28 && t<32;
    float amt=sensor?easeFlow(t-8):air?easeFlow(t-28):0;
    float u=x-s.shiftX;
    float yy=y-s.shiftY;
    float trail=0, mask=1;
    if(sensor){
        mask=smooth(.04f,-.14f,u);
        yy-=.075f+(.179f*u)+.084f*sinf(u*6.f+t*3.f)*fabsf(u);
    }else if(air){
        yy-=.39f-.51f*(t-28.f)+.20f*x+.10f*sinf(x*3.59f-3*t);
    }else{
        yy-=.139f*sinf(3*x+.85f*t)+.146f*x;
        amt=.312f*smooth(s.radius+1.f,s.radius+3.f,depth)*(.31f+.69f*smooth(-.48f,.32f,x));
    }
    float span=sensor?.09f+.43f*sat(-u):.284f;
    for(int i=0;i<16;i++){
        float q=float(i)/16;
        float target=span*((q-.5f)*(.84f+.319f*sinf(x*6.f-t*2.3f+q))+.129f*cosf(x*5.8f+q*3.f-t*1.94f));
        float d=(yy-target)/(span*.27f);
        float profile=expf(-d*d);
        float bead=fract(x*1.12f-.814f*t+q*4.15f+.11f*cosf(q*7+t));
        float w=glow((bead-.50f)*6.8f);
        trail+=profile*.0079f+(.04f+.19f*w)*glow(d*27.f)*(.4f+.6f*sinf(q*PI));
        trail+=1.16f*glow(d*11.f)*glow((bead-.63f)*155.f);
    }
    V aqua=sensor?v(.086f,1.f,.95f):air?v(1.f,1.11f,1.07f):v(.118f,.62f,.79f);
    return aqua*amt*mask*trail;
}
D float map1(float x){
    x=fmaxf(x,0);
    return powf(sat((x*(1.93f*x+.234f))/(x*(1.79f*x+.821f)+.202f)),1.f/2.2f);
}
extern "C" __global__ void highlights(V *out,V *small,int W,int H,int spp){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    int w=(W+7)/8;
    if(x>=w || y>=(H+7)/8)return;
    V c=v(0);
    for(int i=0;i<8;i++)for(int j=0;j<8;j++)
        c=c+vmax(out[pix(x*8+i,y*8+j,W,H)]-.587f,0.f);
    small[x+y*w]=c/64;
}
FN V mist(V *small,int W,int H,int x,int y){
    float sum=0;V glowColor=v(0);
    float fx=(x+.5f)*.125f-.5f,fy=(y+.5f)*.125f-.5f;
    int radius=min(11,int(H*.006f)+2);
    for(int j=-radius;j<=radius;j++){
        for(int i=-radius;i<=radius;i++){
            int u=x/8+i,w=y/8+j;
            float weight=expf(-3.55f*(sq(u-fx)+sq(w-fy))/sq(float(radius)));
            sum+=weight;
            glowColor=glowColor+small[pix(u,w,(W+7)/8,(H+7)/8)]*weight;
        }
    }
    return glowColor/sum;
}
FN V flecks(float x,float y,float depth,const Shot &s){
    float t=s.time;
    float brightness=0;
    for(int l=0;l<3;l++){
        float scale=4.1f+l*2.7f;
        float u=scale*(x-.059f*t-.17f*l-.022f*sinf(t+y*3.4f));
        float w=scale*(y-.032f*t+.021f*sinf(4*x+.75f*t+l));
        float seed=floorf(u)+floorf(w)*123+2346.12f*l;
        float d=len(fract(u)-.2f-.6f*hash(seed),fract(w)-.2f-.6f*hash(seed+12));
        float size=.011f+.017f*hash(seed+14);
        float flicker=.5f+.5f*cosf(2.18f*t+61.f*hash(seed+364));
        brightness+=flicker*(glow(d/size)*.56f+.061f*glow(d/(size*3.41f)))*sq(hash(seed+61));
    }
    float behind=smooth(s.radius-1.f,s.radius+1,depth);
    return mix(v(.311f,.942f,1.f),v(1,.76f,.401f),smooth(15,19,t)*smooth(36,35,t))
                *brightness*(.018f+.35f*behind);
}
extern "C" __global__ void finish(Sample *img,V *out,V *small,Shot *shots,unsigned char *overlay,
                                    unsigned char *dst,int W,int H,int spp){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    if(x>=W || y>=H)return;
    const Shot &s=shots[spp/2];
    int idx=y*W+x;
    float u=(x+.5f-W*.5f)/H,w=(H*.5f-y-.5f)/H;
    float t=s.time;
    V c=out[idx];
    c=c+.137f*mist(small,W,H,x,y);
    c=c+flecks(u,w,img[idx].depth,s);
    if(s.mode==1 || (t>=28 && t<32) || (t>=4 && t<8) || t>=36)
        c=c+current(u,w,img[idx].depth,s);
    // Optical vignette, changing exposure and subtle film grain.
    c=c*(1-.284f*sq(u)-.44f*sq(w));
    if(s.mode==1)c=mix(c,v(.001f,.008f,.016f),.947f*smooth(-.045f,.25f,u));
    if(t>=16 && t<20)c=c*mix(.09f,1.f,smooth(-.51f,-.01f,u));
    if(t>=24 && t<28)c=c*mix(1.f,.27f,smooth(-.31f,-.42f,w));
    c=c*mix(1.f,.88f,s.day);
    V film=v(map1(c.x),map1(c.y),map1(c.z));
    film=mix(film,v(.992f,.99f,.952f),s.flash);
    float grain=(hash(float(idx)+floorf(t*30.f)*30121.f)-.5f)*.012f;
    film=film+grain;
    unsigned char *p=overlay+idx*4;
    film=mix(film,v(p[0],p[1],p[2])/255.f,p[3]/255.f);
    film=clampv(film*s.fade)*255.f;
    dst[3*idx]=film.x+.5f;
    dst[3*idx+1]=film.y+.5f;
    dst[3*idx+2]=film.z+.5f;
}
