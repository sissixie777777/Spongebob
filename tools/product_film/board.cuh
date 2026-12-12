// Concept assembly seen through the macro lens and in the cutaway.
// All coordinates are local to the green board. +Z faces the viewer.
D float pcbRadius(float x, float y) { return sqrtf(x*x + y*y); }
D float pcbPair(float a, float b) {
    return fminf(fmaxf(a,b),0.f)+pcbRadius(fmaxf(a,0.f),fmaxf(b,0.f));
}
D float pcbRepeat(float x, float pitch, float count) {
    return x-pitch*fminf(count,fmaxf(-count,roundf(x/pitch)));
}
D float pcbBound(V p, float a, float b, float c) {
    return fmaxf(fmaxf(fabsf(p.x)-a,fabsf(p.y)-b),fabsf(p.z)-c);
}

// Staggered perforations in the metal shield. Each hole has a rolled rim
// and a dark filter behind it. Only evaluate this field near the diaphragm.
D float pcbScreen(V q) {
    const float dx=.041f, dy=.07101408f;
    float x=fabsf(q.x-dx*roundf(q.x/dx)), y=fabsf(q.y-dy*roundf(q.y/dy));
    float a=pcbRadius(x,y), b=pcbRadius(.5f*dx-x,.5f*dy-y);
    float r=pcbRadius(q.x,q.y);
    float hole=fminf(a,b)-.0113f;
    // 61 ports in a hexagonal pattern. Clip between the fourth and fifth rings.
    float apothem=fmaxf(fabsf(q.y),.8660254f*fabsf(q.x)+.5f*fabsf(q.y));
    float cut=fmaxf(hole,apothem-.160f);
    return pcbPair(fmaxf(r-.205f,-cut)+.0015f,fabsf(q.z-.345f)-.0035f)-.0015f;
}

D Hit board(V p) {
    float farD=pcbBound(p-v(0.f,0.f,.167f),.81f,.765f,.193f);
    if (farD>.045f) return Hit{farD,40};
    V u=absV(p);
    float corner=pcbRadius(u.x-.676f,u.y-.631f);
    float edge=pcbPair(u.x-.69f,u.y-.645f)-.12f;
    Hit h={pcbPair(fmaxf(edge,.042f-corner)+.003f,u.z-.017f)-.003f,40};
    float eyelet=pcbPair(fabsf(corner-.056f)-.013f,u.z-.023f)-.002f;
    h=nearH(h,Hit{eyelet,41});

    V q=p-v(-.38f,.32f,0.f);
    if (pcbBound(q-v(0.f,0.f,.189f),.247f,.247f,.171f)<h.d) {
        float r=pcbRadius(q.x,q.y);
        float outer=pcbPair(r-.24f,fabsf(q.z-.189f)-.171f);
        if (outer>.035f) {
            h=nearH(h,Hit{outer,42});
        } else {
            // Polymer socket, retaining flange, satin metal barrel and bezel.
            h=nearH(h,Hit{cyl(q-v(0.f,0.f,.056f),.235f,.037f,.010f),46});
            h=nearH(h,Hit{cyl(q-v(0.f,0.f,.093f),.24f,.013f,.005f),43});
            h=nearH(h,Hit{cyl(q-v(0.f,0.f,.222f),.228f,.112f,.008f),42});
            h=nearH(h,Hit{cyl(q-v(0.f,0.f,.108f),.222f,.009f,.003f),46});
            h=nearH(h,Hit{pcbPair(fabsf(r-.2185f)-.0115f,fabsf(q.z-.335f)-.019f)-.006f,43});
            h=nearH(h,Hit{cyl(q-v(0.f,0.f,.334f),.21f,.003f,.001f),45});
            if (fmaxf(r-.205f,fabsf(q.z-.345f)-.005f)<h.d)
                h=nearH(h,Hit{pcbScreen(q),44});
        }
    }

    // Motor casting, protruding gear hub, drive axle and four fasteners.
    q=p-v(.35f,-.31f,0.f);
    if (pcbBound(q-v(0.f,0.f,.18f),.299f,.241f,.162f)<h.d) {
        h=nearH(h,Hit{box(q-v(0.f,0.f,.11f),v(.298f,.24f,.091f),.028f),47});
        h=nearH(h,Hit{box(q-v(0.f,0.f,.211f),v(.295f,.237f,.022f),.014f),48});
        V a=q-v(-.09f,0.f,0.f);
        h=nearH(h,Hit{cyl(a-v(0.f,0.f,.238f),.138f,.025f,.009f),48});
        h=nearH(h,Hit{cyl(a-v(0.f,0.f,.262f),.096f,.013f,.006f),49});
        h=nearH(h,Hit{cyl(a-v(0.f,0.f,.304f),.056f,.038f,.004f),41});
        h=nearH(h,Hit{cyl(v(fabsf(q.x)-.242f,fabsf(q.y)-.183f,q.z-.236f),.031f,.012f,.008f),50});
    }

    // Two packages share a lead-frame model. The rows of gull-wing contacts
    // are finite repetitions, including the bent shoulders of the leads.
    if (p.z-.1f<h.d) {
        #pragma unroll
        for (int i=0;i<2;i++) {
            q=absV(p-(i?v(-.478f,-.237f,0.f):v(.289f,.37f,0.f)));
            q.z=p.z;
            float b=i?.128f:.169f;
            if (pcbBound(q-v(0.f,0.f,.058f),b+.046f,b+.046f,.042f)<h.d) {
                h=nearH(h,Hit{box(q-v(0.f,0.f,.061f),v(b,b,.035f),.012f),51});
                float x=fmaxf(q.x,q.y)-b, y=pcbRepeat(fminf(q.x,q.y),.036f,i?3.f:4.f);
                float d=box(v(x-.017f,y,p.z-.036f),v(.027f,.010f,.017f),.004f);
                h=nearH(h,Hit{d,49});
            }
        }
        // Bypass capacitors and paired passives.
        if (p.x-.002f<h.d) {
            q=v(p.x+.043f,pcbRepeat(p.y-.271f,.101f,2.f),p.z-.049f);
            h=nearH(h,Hit{box(q,v(.045f,.027f,.029f),.005f),52});
            q=v(pcbRepeat(p.x+.162f,.099f,1.f),p.y+.191f,p.z-.047f);
            h=nearH(h,Hit{box(q,v(.032f,.062f,.027f),.005f),53});
            q=v(p.x+.157f,pcbRepeat(p.y+.417f,.083f,1.f),p.z-.044f);
            h=nearH(h,Hit{box(q,v(.066f,.025f,.024f),.004f),54});
        }
        q=v(p.x-.642f,pcbRepeat(p.y-.25f,.096f,2.f),p.z-.047f);
        h=nearH(h,Hit{box(q,v(.047f,.029f,.027f),.006f),52});
        h=nearH(h,Hit{box(p-v(.118f,.047f,.044f),v(.048f,.023f,.024f),.008f),55});
    }
    // Row of recessed gold-plated contact sockets.
    q=p-v(-.39f,-.552f,.071f);
    if (pcbBound(q,.203f,.044f,.057f)<h.d) {
        q.x=pcbRepeat(q.x,.08f,2.f);
        float r=pcbRadius(q.x,q.y);
        h=nearH(h,Hit{fmaxf(box(q,v(.04f,.042f,.051f),.006f),.021f-r),46});
        h=nearH(h,Hit{pcbPair(fabsf(r-.022f)-.005f,fabsf(q.z-.043f)-.011f)-.002f,41});
    }
    return h;
}

// Five laser-etched glyphs on the side of the shield. Dot pitch is in local
// space so the lettering naturally rolls around the cylinder in the dolly.
D float pcbEtch(float x,float y,float px) {
    const float pitch=.00565f;
    x=x/pitch+14.5f; y=y/pitch+3.5f;
    if(x<0.f || x>=29.f || y<0.f || y>=7.f) return 0.f;
    int k=int(x)/6, col=int(x)-6*k;
    if(col==5) return 0.f;
    unsigned long long bits=
        k==0?0x7f020c027fULL:k==1?0x5e2151413eULL:
        k==2?0x00407f4200ULL:k==3?0x3649494122ULL:0x3945454527ULL;
    float bit=float((bits>>(8*col+int(y)))&1ULL);
    float d=pcbRadius(x-floorf(x)-.5f,y-floorf(y)-.5f);
    return bit*(1.f-smooth(.41f-px/pitch,.45f+px/pitch,d))*(1.f-smooth(.002f,.005f,px));
}

// A fan-out from the package lands, one 45-degree bend, then plated vias.
// x is across a bank of parallel traces, y runs along their common axis.
D void pcbTracks(float x,float y,float extent,float bend,int count,float &track,float &via) {
    float offset=fminf(fabsf(bend),fmaxf(0.f,y-.034f));
    float a=pcbRepeat(x-copysignf(offset,bend),.036f,float(count));
    track=fminf(track,fmaxf(fabsf(a),fmaxf(-y,y-extent)));
    via=fminf(via,pcbRadius(pcbRepeat(x-bend,.036f,float(count)),y-extent));
}

D Mat boardMat(V p,V n,int id,float px) {
    const V black=v(.012f,.018f,.025f), gold=v(.95f,.54f,.143f);
    const V nickel=v(.73f,.712f,.678f), white=v(.75f,.80f,.75f);
    V q=p-v(-.38f,.32f,0.f);
    Mat m={nickel,.26f,.85f,v(0.f)};
    if (id==40) {
        // Laminated substrate, signal fan-outs and silk registration marks.
        float r=pcbRadius(q.x,q.y);
        float track=1.f, via=1.f;
        if(p.x>0.f) {
            pcbTracks(p.x-.289f,p.y-.55f,.139f,.046f,4,track,via);
            pcbTracks(p.x-.289f,.19f-p.y,.206f,.077f,4,track,via);
            pcbTracks(p.y-.37f,p.x-.47f,.098f,-.032f,4,track,via);
            pcbTracks(p.y-.37f,.108f-p.x,.078f,-.018f,4,track,via);
            pcbTracks(p.y+.36f,p.x-.62f,.122f,.055f,3,track,via);
        } else {
            pcbTracks(p.x+.478f,p.y+.105f,.23f,.098f,3,track,via);
            pcbTracks(p.x+.478f,-p.y-.37f,.119f,.048f,3,track,via);
            pcbTracks(p.y+.237f,-p.x-.61f,.126f,.057f,3,track,via);
            pcbTracks(p.y+.237f,p.x+.345f,.098f,-.037f,3,track,via);
            pcbTracks(p.y-.32f,-p.x-.566f,.14f,.062f,2,track,via);
            pcbTracks(p.y-.32f,p.x+.187f,.083f,-.017f,2,track,via);
            pcbTracks(p.x+.039f,-p.y+.067f,.162f,.017f,1,track,via);
        }
        float a=1.f-smooth(.0035f,.005f+px,track);
        V c=mix(v(.006f,.093f,.064f),v(.018f,.174f,.11f),a);
        float silk=1.f-smooth(.0015f,.003f+px,fabsf(r-.258f));
        silk=fmaxf(silk,pcbEtch(q.x,.635f-p.y,px));
        V cr=absV(p-(p.x>0.f?v(.289f,.37f,0.f):v(-.478f,-.237f,0.f)));
        float half=p.x>0.f?.185f:.144f;
        float brackets=fabsf(fmaxf(cr.x,cr.y)-half);
        if(fminf(cr.x,cr.y)>half-.028f)
            silk=fmaxf(silk,1.f-smooth(.002f,.0045f+px,brackets));
        float dotR=pcbRadius(p.x-.055f,p.y-.6f);
        if (dotR<.02f) silk=1.f;
        if(fabsf(n.z)<.65f) c=v(.31f,.244f,.117f);
        m=Mat{mix(c,white,silk),.38f-.065f*a,.14f,v(0.f)};
        if(via<.011f+px) {
            float ring=1.f-smooth(.001f,.002f+px,fabsf(via-.007f));
            V pad=mix(black,gold*.74f,ring);
            m.color=mix(m.color,pad,1.f-smooth(.008f,.010f+px,via));
            m.metal+=.56f*ring;
        }
    } else if(id==41) {
        m=Mat{gold,.24f,.90f,v(0.f)};
        if (p.z>.338f && pcbRadius(p.x-.26f,p.y+.31f)<.023f) m.color=black;
    } else if(id==42) {
        float brush=noise(v(q.z*570.f,q.y*4.f,q.x*4.f));
        float mark=pcbEtch(.215f-q.z,.039f-.228f*atan2f(q.y,q.x),px);
        float seam=fabsf(q.z-.135f);
        float line=1.f-smooth(.0011f,.002f+px,seam);
        V c=mix(v(.745f,.687f,.557f)*(.86f+.22f*brush),black,.8f*mark+.38f*line);
        m=Mat{c,.26f+.08f*brush+.12f*mark,.83f,v(0.f)};
    } else if(id==43) {
        m=Mat{v(.91f,.817f,.628f),.19f,.92f,v(0.f)};
    } else if(id==44) {
        float r=pcbRadius(q.x,q.y);
        float a=(1.f-smooth(.0007f,.0025f,px))*sinf(2400.f*r);
        float face=smooth(.1f,.85f,n.z);
        m=Mat{mix(v(.114f,.085f,.054f),v(.798f,.741f,.585f),face),.29f+.038f*a,.82f,v(0.f)};
    } else if(id==45) {
        float weave=sinf(1680.f*q.x)*sinf(1680.f*q.y);
        m=Mat{black*(.83f+.6f*weave*(1.f-smooth(.00065f,.002f,px))),.52f,.42f,v(0.f)};
    } else if(id==46 || id==51) {
        m=Mat{black,.44f,.09f,v(0.f)};
        if(id==51 && n.z>.75f) {
            V a=p-(p.x>0.f?v(.289f,.37f,0.f):v(-.478f,-.237f,0.f));
            float l=p.x>0.f?.13f:.092f;
            if(pcbRadius(a.x+l,a.y-l)<.01f) m.color=v(.36f);
            if(fabsf(a.x)<l*.61f && fabsf(pcbRepeat(a.y,.019f,1.f))<.003f)
                m.color=v(.102f,.111f,.12f);
        }
    } else if(id==47 || id==48) {
        m=Mat{id==47?v(.009f,.041f,.255f):v(.012f,.078f,.46f),.28f,.19f,v(0.f)};
    } else if(id==50) {
        float a=fabsf(fabsf(p.x-.35f)-.242f), b=fabsf(fabsf(p.y+.31f)-.183f);
        if (n.z>.75f && fminf(a,b)<.004f && fmaxf(a,b)<.017f) m.color=black;
    } else if(id==52 || id==53 || id==54) {
        bool cap=id==53;
        float x=p.x>.3f?.642f:(id==54?-.157f:-.043f);
        if ((cap?fabsf(p.y+.191f):fabsf(p.x-x))<(id==52?.029f:.044f))
            m=Mat{cap?v(.96f,.394f,.044f):(id==54?black:v(.38f,.241f,.126f)),.34f,.13f,v(0.f)};
    } else if(id==55) {
        m=Mat{v(.018f,.64f,.39f),.23f,.08f,v(.025f,1.53f,.875f)};
    }
    return m;
}
