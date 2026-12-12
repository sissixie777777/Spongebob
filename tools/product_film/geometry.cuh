// Drowsy Sponge. Camera looks towards -Z; one scene unit is 75 mm.
#define D __device__ __forceinline__
#define FN __device__ __noinline__
#define PI 3.141592654f
struct V { float x,y,z; };
D V v(float x,float y,float z){return V{x,y,z};}
D V v(float a){return V{a,a,a};}
#define BIN(op) D V operator op(V a,V b){return v(a.x op b.x,a.y op b.y,a.z op b.z);} \
 D V operator op(V a,float b){return a op v(b);} D V operator op(float a,V b){return v(a) op b;}
BIN(+)
BIN(-)
BIN(*)
BIN(/)
D V operator -(V a){return v(-a.x,-a.y,-a.z);}
D float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
D V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
D float sq(float a){return a*a;}
D float length(V a){return sqrtf(dot(a,a));}
D float len(float a,float b){return sqrtf(a*a+b*b);}
D V norm(V a){return a*rsqrtf(fmaxf(dot(a,a),1e-18f));}
D V absV(V a){return v(fabsf(a.x),fabsf(a.y),fabsf(a.z));}
D V vmax(V a,float b){return v(fmaxf(a.x,b),fmaxf(a.y,b),fmaxf(a.z,b));}
D float sat(float a){return fminf(1.f,fmaxf(a,0.f));}
D V clampv(V a){return v(sat(a.x),sat(a.y),sat(a.z));}
D V mix(V a,V b,float f){return a+(b-a)*f;}
D float mix(float a,float b,float f){return a+(b-a)*f;}
D float smooth(float a,float b,float x){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
D float fract(float a){return a-floorf(a);}
D float hash(float a){
    unsigned x=__float_as_uint(a+0.1234f);
    x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; x^=x>>16;
    return float(x>>8)*5.960464478e-8f;
}
D float noise(V p){
    float i=floorf(p.x),j=floorf(p.y),k=floorf(p.z);
    V f=p-v(i,j,k); f=f*f*(3-2*f);
    float n=i+j*157+k*427;
    return mix(mix(mix(hash(n),hash(n+1),f.x),mix(hash(n+157),hash(n+158),f.x),f.y),
               mix(mix(hash(n+427),hash(n+428),f.x),mix(hash(n+584),hash(n+585),f.x),f.y),f.z);
}
D float join(float a,float b){return fminf(fmaxf(a,b),0.f)+len(fmaxf(a,0.f),fmaxf(b,0.f));}
D float box(V p,V h,float r){
    V q=absV(p)-h+r;
    return length(vmax(q,0.f))+fminf(0.f,fmaxf(q.x,fmaxf(q.y,q.z)))-r;
}
D float cyl(V p,float r,float h,float b){return join(len(p.x,p.y)-r+b,fabsf(p.z)-h+b)-b;}
D float smin(float a,float b,float k){return fminf(a,b)-sq(fmaxf(k-fabsf(a-b),0.f))*.25f/k;}
D float smax(float a,float b,float k){return -smin(-a,-b,k);}
struct Hit{float d; int id;};
D Hit nearH(Hit a,Hit b){return a.d<b.d?a:b;}
struct Mat{V color;float rough,metal;V emission;};
// Immutable shot attributes, also shared with the finishing pass.
struct Shot{
    V ro,fw,rt,up;
    float height,shiftX,shiftY,focus,blur,time,open,split,day,flash,tilt,shiver,fade,mode,radius;
};
// BOARD_INSERT

// The extruded shell follows the 150 mm eye-fit design. The 20 vent slots
// are open geometry. The smaller pores in the finish are a procedural relief.
D V contour(V p) {
    V q=absV(p);
    q.x+=.036f*sq(sinf(fminf(1.f,q.y/.87f)*PI));
    q.y+=.024f*sq(sinf(fminf(1.f,fabsf(p.x)/.87f)*PI))*smooth(.3f,.9f,p.y);
    return q;
}
D float outline(V q){return join(q.x-.84f,q.y-.84f)-.16f;}
D float dimples(V p){
    V a=p-v(.02f,-.502f,0); a.x=fabsf(a.x)-.573f;
    float dc=len(a.x*.98f,a.y*.69f)-.116f;
    float db=len(p.x*.8f,p.y+.76f)-.104f;
    return fminf(dc,db);
}
D float cheek(V p){
    p.x=fabsf(p.x);
    return fminf(fminf(len(p.x-.59f,p.y+.145f),len(p.x-.665f,p.y+.2f)),len(p.x-.532f,p.y+.238f))-.023f;
}
D float smile(V p){
    // Upper and lower arcs meet at the two raised corners, 60 mm apart.
    float u=sq(p.x/.407f);
    float top=-.34f+.126f*u, lower=-.495f+.145f*u+.136f*u*u;
    return .74f*fmaxf(p.y-top,lower-p.y);
}
FN Hit shell(V p){
    V q=contour(p);
    float edge=outline(q);
    float body=join(edge+.095f,fabsf(p.z-.044f)-.861f)-.095f;
    if(body>1.43f)return Hit{body-.26f,1};
    float inner=join(edge+.109f,fabsf(p.z+.08f)-.96f)-.04f;
    body=fmaxf(body,-inner);
    // Shallow stamped pockets and ventilation slots.
    if(q.x>.81f) {
        float z=p.z-.027f;
        float dy=p.y-.16667f*fminf(2.f,fmaxf(-2.f,roundf(p.y*6)));
        float dz=z-.21333f*fminf(1.5f,fmaxf(-1.5f,roundf(z/.21333f-.5f)+.5f));
        float vent=join(fabsf(dy)-.019f,fabsf(dz)-.045f)-.0205f;
        if(p.x>0)body=smax(body,-vent,.014f);
        float pocket=len((q.y-.644f)*.72f,q.z-.345f)-.122f;
        body+=.026f*smooth(.015f,-.078f,pocket)*smooth(.92f,.974f,q.x);
    }
    if(p.y>.84f){
        float top=fminf(len(p.x+.42f,p.z-.3f),len(.77f*(p.x-.42f),p.z+.21f));
        body+=.024f*smooth(.142f,.018f,top);
    }
    Hit h{body,1};
    if(p.z>.60f){
        float eye=len(fabsf(p.x)-.42667f,p.y-.37333f);
        float inset=dimples(p);
        body+=.029f*smooth(.012f,-.086f,inset)*smooth(.94f,.985f,p.z);
        body=smax(body,.371f-eye,.013f);
        float mouth=smile(p);
        body=smax(body,-fmaxf(mouth,.963f-p.z),.008f);
        h=Hit{body,1};
        h=nearH(h,{join(fabsf(eye-.387f)-.009f,fabsf(p.z-1.001f)-.011f)-.0095f,2});
        h=nearH(h,{join(mouth+.003f,fabsf(p.z-.962f)-.006f)-.003f,3});
        h=nearH(h,{box(v(fabsf(p.x)-.074f,p.y+.372f,p.z-1.003f),v(.062f,.072f,.033f),.019f),4});
        h=nearH(h,{join(cheek(p)+.013f,fabsf(p.z-1.f)-.001f)-.013f,5});
        float nose=length(v(p.x,(p.y-.019f),p.z-fminf(1.138f,fmaxf(.995f,p.z))))-.121f;
        h=nearH(h,{nose,6});
    }
    return h;
}
// A gold return lip surrounds the rotating shutter. At rest the upper edge
// remains in view, even from desk height. At full closure it meets the lip.
D float lidAngle(float opened){return opened>.5f?.923f*(opened-.5f)-.045f:1.045f*opened-.5675f;}
FN Hit eyeSet(V p,float opened,bool exploded){
    V q=v(fabsf(p.x)-.42667f,p.y-.377f,p.z-.874f);
    float r=length(q);
    float a=lidAngle(opened);
    float cut=sinf(a)*q.z-cosf(a)*q.y;
    Hit h{r-.334f,7};
    float casing=fabsf(r-.349f)-.012f;
    float lid=smax(casing,cut,.009f);
    float floorAngle=.568f+.36f*smooth(.0f,.94f,opened);
    float lower=q.y*cosf(floorAngle)+q.z*sinf(floorAngle);
    h=nearH(h,{smax(casing,lower,.008f),8});
    h=nearH(h,{lid,8});
    h=nearH(h,{join(fabsf(cut+.009f)-.005f,fabsf(r-.359f)-.004f)-.007f,9});
    V s=v(q.y,q.z,q.x);
    h=nearH(h,{cyl(s,.027f,.395f,.009f),10});
    h=nearH(h,{cyl(v(q.x,q.y,p.z-.888f),.379f,.06f,.018f),2});
    if(exploded){
        h=nearH(h,{box(v(p.x,q.y,p.z-.545f),v(.90f,.075f,.053f),.023f),11});
        h=nearH(h,{box(v(fabsf(q.x)-.346f,q.y,p.z-.706f),v(.044f,.075f,.175f),.018f),11});
        h=nearH(h,{cyl(v(fabsf(q.x)-.348f,q.y,p.z-.899f),.035f,.026f,.008f),10});
    }
    return h;
}
FN Hit rear(V p,bool split){
    float edge=outline(contour(p));
    float plate=join(edge+.043f,fabsf(p.z+.954f)-.005f)-.043f;
    Hit h{plate,11};
    h=nearH(h,{join(fabsf(edge+.04f)-.012f,fabsf(p.z+.909f)-.003f)-.011f,10});
    if(split){
        h=nearH(h,{join(fabsf(edge+.118f)-.007f,fabsf(p.z+.881f)-.021f)-.012f,11});
        V s=absV(p);
        h=nearH(h,{cyl(v(s.x-.78f,s.y-.78f,p.z+.854f),.062f,.06f,.011f),11});
        h=nearH(h,{cyl(v(s.x-.78f,s.y-.78f,p.z+.796f),.038f,.009f,.004f),10});
        h=nearH(h,{box(p-v(0,-.125f,-.805f),v(.62f,.417f,.124f),.065f),11});
    }
    return h;
}
D V localPoint(V p,const Shot& s){return p-v(s.shiver,s.tilt,0);}
FN Hit model(V point,const Shot &s){
    V p=localPoint(point,s);
    if(s.mode==1)return board(p);
    float e=s.split;
    Hit h=shell(p-v(0,0,3.075f*e));
    h=nearH(h,eyeSet(p+v(0,0,.388f*e),s.open,e>0));
    h=nearH(h,rear(p+v(0,0,2.35f*e),e>0));
    if(e>0){
        V a=p+v(0,0,.384f+1.036f*e);
        float b=box(a-v(0,0,.164f),v(.829f,.786f,.227f),.019f);
        if(b<h.d)h=nearH(h,b>.13f?Hit{b,40}:board(a));
    }
    return h;
}
FN V normal(V p,float eps,const Shot &s){
    V a=v(1,-1,-1),b=v(-1,-1,1),c=v(-1,1,-1),d=v(1);
    return norm(a*model(p+a*eps,s).d+b*model(p+b*eps,s).d+c*model(p+c*eps,s).d+d*model(p+d*eps,s).d);
}
