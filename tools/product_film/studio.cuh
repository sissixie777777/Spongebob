// Surface response in linear light. Use a small bevel even on the enamel inlays.
D float fall(float a){return 1.f/(1.f+a*a);}
D float glow(float a){return expf(-a*a);}
D V reflection(V i,V n){return i-2.f*dot(n,i)*n;}
FN Mat surface(V point,V &n,int id,float px,const Shot& s){
    V p=localPoint(point,s);
    if(id>=40){
        V a=s.mode==1?p:p+v(0,0,.384f+1.036f*s.split);
        return boardMat(a,n,id,px);
    }
    p.z-=3.075f*s.split;
    if(id==1 || id==6){
        float fine=noise(p*310.f)-.5f;
        float d=dimples(p);
        float side=smooth(.72f,.94f,fmaxf(fabsf(p.x),fabsf(p.y)));
        float relief=.12f+.88f*side;
        V a=p*17.f;
        // Offset lattices let pinholes overlap the round edge without a UV seam.
        float pore=0;
        for(int k=0;k<2;k++){
            V g=a*(k==0?1.f:1.87f)+(.47f*k);
            V b=v(floorf(g.x),floorf(g.y),floorf(g.z));
            float r=b.x+175*b.y+1291*b.z;
            V q=g-b-v(hash(r),hash(r+12),hash(r+78))*.41f-.295f;
            float rr=length(q)/(.095f+.188f*hash(r+67));
            float hole=smooth(1.14f,.52f,rr);
            pore=fmaxf(hole,pore);
            n=norm(n-.99f*relief*glow((rr-.83f)*3.8f)*q*2.4f);
        }
        V dust=v(fine,noise(p*296.f)-.5f,noise(p*304.f)-.5f);
        n=norm(n+dust*mix(.04f,.12f,side));
        float well= id==1?smooth(.016f,-.072f,d)*smooth(.94f,.97f,p.z):0;
        float blush=expf(-38*sq(fabsf(p.x)-.61f)-73*sq(p.y+.19f))*smooth(.94f,.98f,p.z);
        V gold=mix(v(1.f,.384f,.006f),v(.82f,.168f,.002f),.68f*well+.355f*blush+.104f*(id==6));
        float grade=1.f+.12f*fine+.073f*(noise(p*51.f)-.5f);
        return Mat{gold*grade*mix(v(1),v(.54f,.21f,.01f),pore*relief),.48f+.05f*fine,.053f,v(0)};
    }
    if(id==2)return Mat{v(1.f,.765f,.34f),.34f,.31f,v(0)};
    if(id==3){
        float tongue=smooth(.003f,-.003f,len(p.x*.64f,p.y+.546f)-.118f);
        return Mat{mix(v(.172f,.019f,.014f),v(.88f,.126f,.079f),tongue),.57f,0,v(0)};
    }
    if(id==4)return Mat{v(1.f,.94f,.829f),.29f,0,v(0)};
    if(id==5)return Mat{v(.79f,.105f,.006f),.51f,0,v(0)};
    if(id==7){
        V q=v(fabsf(p.x)-.407f,p.y-.339f,p.z+(3.075f+.388f)*s.split-.874f);
        float r=len(q.x,q.y),u=r/.177f;
        float theta=atan2f(q.y,q.x);
        float radial=sin(99.f*theta+sin(35.f*theta)*6+5*u)+cosf(theta*147.f+u*6);
        V iris=mix(v(.003f,.079f,.157f),v(.004f,.65f,.82f),sat(.39f-q.y*4.5f+.098f*radial));
        iris=mix(iris,v(.001f,.022f,.044f),smooth(.846f,.931f,u));
        iris=mix(v(.001f,.006f,.017f),iris,smooth(.667f,.688f,u));
        float shade=.56f+.44f*smooth(.32f,.116f,r);
        V ivory=v(1.f,.944f,.811f)*shade;
        return Mat{mix(iris,ivory,smooth(.983f,1.012f,u)),mix(.14f,.24f,smooth(.95f,1.1f,u)),0,v(0)};
    }
    if(id==8){
        V q=v(fabsf(p.x)-.42667f,p.y-.377f,p.z+(3.075f+.388f)*s.split-.874f);
        float a=lidAngle(s.open);
        float brushed=noise(v((q.y*cosf(a)-q.z*sinf(a))*598.f,q.x*15.f,q.z*13.f))-.5f;
        n=norm(n+v(0,.032f*brushed,0));
        return Mat{v(1.f,.343f,.014f)*(1.f+.158f*brushed),.36f+.046f*brushed,.48f,v(0)};
    }
    if(id==9)return Mat{v(.114f,.026f,.004f),.34f,.31f,v(0)};
    if(id==10)return Mat{v(.953f,.62f,.25f),.225f,.84f,v(0)};
    return Mat{v(.012f,.028f,.082f),.312f,.28f,v(0)};
}

FN float occlusion(V p,V n,const Shot &s){
    float r=.011f,o=0;
    for(int i=0;i<5;i++){
        float d=model(p+r*n,s).d;
        o+=sat(1-d/r);
        r*=2.41f;
    }
    return expf(-.437f*o);
}
FN float visibility(V p,V n,V l,const Shot &s){
    if(dot(n,l)<0.f)return 0.f;
    float d=.013f,res=1;
    for(int i=0;i<15 && d<1.43f;i++){
        float h=model(p+n*.003f+l*d,s).d;
        res=fminf(res,3.9f*h/d);
        if(res<.015f)break;
        d+=fmaxf(.008f,h);
    }
    return smooth(.0f,1.f,res);
}
// Finite softboxes in reflection space and a Schlick coating.
D float panel(V r,V l,float radius,float rough){
    float k=2-2*dot(r,l), blur=sq(rough)*1.2f;
    float w=sq(radius)+sq(blur);
    return expf(-k/w)*sq(radius)/w;
}
FN V illuminate(V p,V rd,V n,Mat m,int id,const Shot& s,float ao,float shadow,V key){
    V r=reflection(rd,n);
    float t=s.time;
    V rim=norm(v(.84f,1.04f,-.79f));
    float nv=sat(-dot(n,rd)), grazing=powf(1-nv,4.f);
    V f0=mix(v(.038f),m.color,m.metal);
    V F=f0+(1-f0)*grazing*(id==1?.165f:.76f);
    float k=sat(dot(key,n)), edge=sat(dot(rim,n));
    float sweep=t<4?smooth(-.6f,.55f,2.4f*t-3.75f-p.x+p.y*.16f):1;
    float reveal=t<2.03f?.013f+.42f*sweep:t<4?.14f+.70f*smooth(2.08f,3.57f,t):1;
    float daylight=s.day,soft=m.rough;
    V window=v(1,.962f,.909f);
    V cold=mix(v(.175f,.63f,1.08f),v(.88f,.968f,1.f),daylight);
    V bounce=mix(v(.112f,.093f,.075f),v(.32f,.254f,.162f),daylight);
    V amb=mix(bounce,v(.205f,.225f,.291f),sat(n.y*.5f+.5f))+v(.067f,.049f,.029f)*sat(n.z);
    V diffuse=amb*ao+window*(1.42f*k*(.04f+.96f*shadow));
    diffuse=diffuse+v(1.0f,.665f,.31f)*(.074f*(1-ao)*sat(n.z));
    V back=v(1,.84f,.616f)*edge*(.4f+.57f*sat(n.y))*ao;
    V spec=window*(panel(r,key,.23f,soft)*5.1f*(.24f+.76f*shadow));
    spec=spec+v(.53f,.83f,1.04f)*panel(r,norm(v(1.21f,.1f,.49f)),.178f,soft)*2.13f;
    spec=spec+cold*panel(r,rim,.216f,soft)*6.8f;
    spec=spec+v(.151f,.19f,.248f)*(1+r.y)+v(.085f,.055f,.024f);
    spec=spec+v(1,.903f,.77f)*panel(r,norm(v(-.26f,1.0f,-1.75f)),.272f,soft)*2.8f;
    V beauty=(diffuse*m.color*(1-m.metal)+F*spec*ao)*reveal;
    beauty=beauty+back*(.21f+.79f*reveal)*m.color*(1-.75f*m.metal);
    beauty=beauty+cold*powf(1-nv,12.f)*(.26f+.06f*s.day)*ao*sat(.28f+n.y+n.x*.6f)*smooth(.25f,.92f,n.z+.59f*n.y);
    if(id==7){
        // Convex lacquer catches two off-axis strip lights and a cool kicker.
        V q=norm(v(-.65f,.505f,.85f));
        beauty=beauty+v(1.f,1.f,.95f)*smooth(.986f,.996f,dot(r,q))*ao*1.72f*reveal;
        beauty=beauty+v(.91f,1,1)*smooth(.994f,.999f,dot(r,norm(v(-.21f,.422f,1.36f))))*ao*reveal;
    }
    if(t<4){
        float streak=glow((p.x-.23f*p.y+1.92f-1.36f*t)*5.3f);
        beauty=beauty+v(1.f,.757f,.388f)*streak*ao*(.235f+1.26f*sat(n.y));
    }
    if(s.day>0){
        float beam=.5f+.5f*cosf(3.16f*p.x-3.58f*p.y+2.54f*p.z+.92f*t);
        float shade=smooth(.77f,.94f,beam);
        beauty=beauty*mix(v(1.f),v(1.19f,1.15f,1.07f)-.24f*shade,s.day);
    }
    return beauty+m.emission;
}
FN Hit trace(V ro,V rd,const Shot &s,float start,float end,float eps){
    float t=start;
    for(int i=0;i<624 && t<end;i++){
        Hit h=model(ro+rd*t,s);
        // At grazing incidence a ray can travel along the wave on the top
        // face for several centimetres. Gradually relax the subpixel bound.
        if(i>96)eps=fmaxf(eps,fminf(.0023f,(i-96)*.000013f));
        if(h.d<eps)return Hit{t,h.id};
        t+=.904f*h.d;
    }
    return Hit{end,0};
}
D float pulse(float t){
    float u=t-24.25f;
    return (u>=0 && u<2.82f)?smooth(.82f,0.f,fract(u)):0;
}
D V sky(float u,float w,const Shot &s){
    float t=s.time;
    float x=u+.067f*sinf(.7f*t);
    float warm=smooth(16,21,t)*smooth(28,26,t);
    float aura=glow((x-s.shiftX*.73f)*1.86f)*glow((w+.073f)*2.54f);
    float cone=glow((x+w*.49f+.19f)*3.1f);
    V midnight=v(.00025f,.002f,.006f);
    V haze=mix(v(.001f,.108f,.155f),v(.214f,.035f,.006f),warm);
    V col=midnight+haze*(.022f+.79f*aura+.096f*cone+.191f*glow((w+.46f)*3.3f));
    col=col+v(.227f,.091f,.022f)*aura*pulse(t);
    if(t<4)col=col*(.14f+.38f*smooth(0,3,t));
    return col;
}
// An out-of-focus window, sunlit foliage and warm edges of the studio wall.
FN V garden(V rd,const Shot &s){
    float d=(-6.3f-s.ro.z)/fminf(-.18f,rd.z);
    V p=s.ro+rd*d;
    float x=p.x,y=p.y;
    float tree=noise(p*.76f+v(s.time*.15f,0,0))*.6f+noise(p*2.48f)*.4f;
    float leaf=smooth(.8f,-1.38f,y)*smooth(.247f,.72f,tree);
    V outdoor=mix(v(1.47f,1.98f,2.22f),v(.13f,.445f,.157f),leaf);
    float sash=smooth(28.f,31.62f,s.time)*1.7f;
    float frame=1.f-smooth(.04f,.18f,fabsf(fabsf(x+2.68f+sash)-1.97f));
    float rail=1.f-smooth(.027f,.137f,fabsf(y-.18f));
    V inside=mix(outdoor,v(1.143f,1.014f,.802f),fmaxf(rail,frame));
    float fold= .5f+.5f*cosf(x*6.67f+y*.59f+s.time*2.f+.43f*sinf(y*2.5f+s.time));
    inside=mix(inside,v(.921f,.819f,.687f)*(.76f+.74f*fold),smooth(.41f,1.15f,x));
    inside=mix(inside,v(.64f,.495f,.397f)*(.7f+.23f*fold),smooth(1.8f,2.f,x));
    return inside;
}
FN V desk(V p,V rd,const Shot& s,V background,float u,float w){
    V a=absV(p);
    float t=s.time;
    float lift=s.tilt;
    float dist=join(a.x-.84f,a.z-.825f)-.162f;
    float occ=1.f-(1.f-.71f*lift)*.978f*expf(-fmaxf(0.f,dist)*7.42f);
    float longshadow=glow((p.z+.6f*p.x+.15f)/1.27f)*glow((p.x-.723f)/1.97f);
    float rough=noise(v(p.x*32.f,p.y,p.z*195.f));
    float floorFade=smooth(8.f,1.55f,a.z);
    float b=glow((p.x-.6f)*.92f)*glow((p.z+1.5f)*.48f);
    float reflection=glow((p.x-s.ro.x*.008f)*.95f)*glow((p.z-1)*.62f);
    V col=background*.36f+v(.004f,.039f,.066f)*(.21f+1.18f*b);
    if(s.day<1.f && p.z<5.f && dist>-.05f && a.x<3.f){
        V r=norm(v(rd.x+.015f*(rough-.5f),-rd.y+.024f*(noise(p*86)-.5f),rd.z));
        Hit m=trace(p,r,s,.008f,5.1f,.006f);
        if(m.id!=0){
            float glaze=expf(-.83f*m.d)*(.45f+.32f*rough);
            V amber=m.id==11?v(.031f,.079f,.188f):v(.39f,.125f,.006f);
            col=col+glaze*amber;
        }
    }
    col=col+v(.133f,.042f,.007f)*reflection*(.48f+rough*.44f);
    col=col*(.852f+.298f*rough)*occ*(1-.52f*longshadow);
    if(t>24.25f && t<27.85f){
        for(int i=0;i<3;i++){
            float dt=t-24.25f-i;
            if(dt>0){
                float q=len(p.x,p.z)-(1.08f+dt*2.67f);
                col=col+v(1,.382f,.065f)*(.99f*glow(q*40)+.411f*glow(q*10))*smooth(1.45f,.0f,dt);
            }
        }
    }
    if(s.day>0){
        float grain=noise(v(p.x*.71f,p.z*81+noise(p*2.1f)*4,1));
        float band=powf(.5f+.5f*cosf(p.x*2.12f+p.z*2.61f+.5f*t),2.f);
        V oak=v(.893f,.582f,.303f)*(.757f+.18f*grain+.097f*rough+.08f*noise(p*4));
        V sun=oak*(.72f+.83f*band)*(1-.684f*longshadow)*occ;
        col=mix(col,sun,s.day);
    }
    return mix(background,col,floorFade);
}
// Two linen-bound books and a glazed planter give the daylight setup scale.
D Hit props(V p,float t){
    V b=p-v(-4.24f,-.888f,.58f);
    Hit h{10.f,0};
    if(p.x<-1.5f){
        for(int j=0;j<2;j++){
            float a=j?.196f:-.124f;
            V q=v(cosf(a)*b.x-sinf(a)*b.z,b.y,cosf(a)*b.z+sinf(a)*b.x);
            h=nearH(h,{box(q,v(1.393f,.089f,.94f),.019f),21});
            V cover=v(q.x,fabsf(q.y)-.103f,q.z);
            h=nearH(h,{box(cover,v(1.435f,.016f,.973f),.012f),j?23:22});
            b=b+v(.07f,-.237f,.14f);
        }
    }else{
        V q=p-v(2.53f,-.572f,-2.02f);
        h=nearH(h,{cyl(v(q.x,q.z,q.y),.523f+.07f*q.y,.431f,.08f),24});
        h=nearH(h,{cyl(v(q.x,q.z,q.y-.43f),.473f,.01f,.006f),25});
        if(q.y>.09f){
            for(int j=0;j<11;j++){
                float a=2.4f*j;
                float l=.33f+.36f*hash(float(j+543));
                float lean=.06f*sinf(3.49f*t+j)+.9f*hash(j+345.f)+.16f;
                V e=v(q.x*cosf(a)+q.z*sinf(a),q.y-.39f,q.z*cosf(a)-q.x*sinf(a));
                V r=v(e.x*cosf(lean)-e.y*sinf(lean),e.y*cosf(lean)+e.x*sinf(lean)-l,e.z);
                r.x+=.067f*sq(r.z/.205f)+.19f*sq(r.y/l);
                float f=join(len(r.y*.21f/l,r.z)-.209f,fabsf(r.x)-.024f);
                h=nearH(h,{.52f*f,26+j%2});
            }
        }
    }
    return h;
}
FN V workstation(V ro,V rd,float &depth,V bg,const Shot &s){
    float x=ro.x-rd.x*ro.z/rd.z;
    if(x>-1.67f && x<1.1f)return bg;
    float d=s.radius-3.02f;
    float end=fminf(s.radius+4.3f,depth/dot(rd,s.fw));
    for(int i=0;i<82 && d<end;i++){
        V p=ro+rd*d;
        Hit h=props(p,s.time);
        if(h.d<.002f){
            float e=.001f;
            V n=norm(v(props(p+v(e,0,0),s.time).d-h.d,props(p+v(0,e,0),s.time).d-h.d,
                       props(p+v(0,0,e),s.time).d-h.d));
            float k=sat(dot(n,norm(v(-.66f,.89f,.609f))));
            depth=d*dot(rd,s.fw);
            V color=v(.91f,.792f,.581f)*(.87f+.13f*noise(v(p.y*374.f,p.x*6,p.z)));
            if(h.id==22)color=v(.015f,.082f,.111f);
            if(h.id==23)color=v(.189f,.419f,.407f);
            if(h.id==24)color=v(.921f,.882f,.779f);
            if(h.id==25)color=v(.119f,.058f,.039f);
            if(h.id>=26)color=mix(v(.008f,.14f,.037f),v(.186f,.514f,.09f),h.id-26.f);
            return color*(.296f+1.16f*k)+v(.041f,.032f,.025f);
        }
        d+=fminf(h.d,.459f);
    }
    return bg;
}
