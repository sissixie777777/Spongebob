"""Generate a single, continuously wired Nano schematic (standard library).

Run: python tools/build_circuit_schematic.py
All routes are explicit. Different nets crossing receive bridge arcs. Embedded
metadata records the routes, pin coordinates, and crossings for inspection.
"""
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/hardware/nano-three-hall-schematic.svg"
W, H = 2000, 1530
INK, MUTED = "#1c2933", "#536371"
COLORS = {"5V":"#d63232","GND":"#26343f","BAT+":"#d63232","BAT-":"#26343f",
          "AIR":"#008965","OPEN":"#0877be","MID":"#9d6b08","CLOSE":"#8652b1",
          "SERVO":"#dc6b11","VIB":"#c63282"}
routes, shapes, labels, terminals = [], [], [], []

def text(x,y,value,size=22,color=INK,anchor="start",bold=False):
    labels.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

def rect(x,y,w,h,fill="#f6f9fb",stroke=INK,sw=2):
    shapes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def stroke(x1,y1,x2,y2,color=INK,width=2):
    shapes.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')

def wire(net,*pts):
    for a,b in zip(pts,pts[1:]):
        if a == b: continue
        assert a[0] == b[0] or a[1] == b[1], (net,a,b)
        routes.append({"net":net,"a":a,"b":b})

def pin(ref,name,xy,net):
    terminals.append({"ref":ref,"pin":name,"at":xy,"net":net})

def capacitor(ref,x,y,horizontal=False,positive=False,label=None):
    if horizontal:
        stroke(x-8,y-13,x-8,y+13,width=2.6)
        stroke(x+8,y-13,x+8,y+13,width=2.6)
    else:
        stroke(x-13,y-8,x+13,y-8,width=2.6)
        stroke(x-13,y+8,x+13,y+8,width=2.6)
    if positive: text(x+20,y-15,"+",24,bold=True)
    if label:
        lx,ly,anchor,value,size=label
        text(lx,ly,ref,size,anchor=anchor,bold=True)
        text(lx,ly+27,value,size,anchor=anchor)

def connector(ref,x,subtitle):
    rect(x,145,54,125,"none")
    text(x+27,124,ref,24,anchor="middle",bold=True)
    text(x+27,301,subtitle,20,MUTED,"middle")
    for number,y,net in [(1,170,"5V"),(2,245,"GND")]:
        wire(net,(x,y),(x+54,y))
        text(x+27,y-9,number,20,anchor="middle")
        pin(ref,str(number),(x+27,y),net)

def cross(s,t):
    (ax,ay),(bx,by)=s["a"],s["b"]
    (cx,cy),(dx,dy)=t["a"],t["b"]
    sh,th=ay==by,cy==dy
    if sh == th:
        if (sh and ay != cy) or (not sh and ax != cx): return None
        a1,a2=sorted((ax,bx) if sh else (ay,by))
        b1,b2=sorted((cx,dx) if sh else (cy,dy))
        lo,hi=max(a1,b1),min(a2,b2)
        if lo > hi: return None
        if lo < hi and s["net"] != t["net"]:
            raise ValueError(f"Overlapping different nets: {s} / {t}")
        return (lo,ay) if sh else (ax,lo)
    h,v=(s,t) if sh else (t,s)
    x,y=v["a"][0],h["a"][1]
    if min(h["a"][0],h["b"][0]) <= x <= max(h["a"][0],h["b"][0]) and min(v["a"][1],v["b"][1]) <= y <= max(v["a"][1],v["b"][1]):
        return (x,y)
    return None

def on(p,s):
    (x,y),(ax,ay),(bx,by)=p,s["a"],s["b"]
    return min(ax,bx) <= x <= max(ax,bx) and min(ay,by) <= y <= max(ay,by) and (bx-ax)*(y-ay)==(by-ay)*(x-ax)

def draw_routes():
    jumps={i:set() for i in range(len(routes))}
    contacts=set()
    for i,s in enumerate(routes):
        for j,t in enumerate(routes[:i]):
            p=cross(s,t)
            if p is None: continue
            if s["net"] == t["net"]:
                contacts.add((s["net"],p))
            else:
                assert p not in (s["a"],s["b"],t["a"],t["b"]), (s,t,p)
                idx=i if s["a"][1]==s["b"][1] else j
                jumps[idx].add(p)
    for net in COLORS:
        members=[s for s in routes if s["net"]==net]
        parent=list(range(len(members)))
        def find(i):
            while parent[i] != i:
                parent[i]=parent[parent[i]]
                i=parent[i]
            return i
        for i,s in enumerate(members):
            for j,t in enumerate(members[:i]):
                if cross(s,t) is not None: parent[find(i)]=find(j)
        assert len({find(i) for i in range(len(members))})==1, f"Disconnected wire net: {net}"
    for p in terminals:
        assert any(s["net"]==p["net"] and on(p["at"],s) for s in routes),p
    result,bridges=[],[]
    for i,s in enumerate(routes):
        color=COLORS[s["net"]]
        width=4.5 if s["net"] in ("5V","GND") else 3.6
        (ax,ay),(bx,by)=s["a"],s["b"]
        if jumps[i]:
            lo,hi=sorted((ax,bx))
            d=f"M {lo},{ay}"
            last=lo
            for x,y in sorted(jumps[i]):
                r=9
                assert x-r-last >= 5 and hi-x-r >= 5, (s,x)
                arc=f"M {x-r},{y} C {x-r},{y-15} {x+r},{y-15} {x+r},{y}"
                d+=f" L {x-r},{y} C {x-r},{y-15} {x+r},{y-15} {x+r},{y}"
                bridges.append((arc,color,width))
                last=x+r
            d+=f" L {hi},{ay}"
        else: d=f"M {ax},{ay} L {bx},{by}"
        result.append(f'<path d="{d}" data-net="{s["net"]}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    for d,color,width in bridges:
        result.append(f'<path d="{d}" fill="none" stroke="white" stroke-width="{width+7}"/>')
        result.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    for net,p in sorted(contacts):
        x,y=p
        dirs=set()
        for s in routes:
            if s["net"] != net or not on(p,s): continue
            for px,py in (s["a"],s["b"]):
                if px < x: dirs.add("L")
                if px > x: dirs.add("R")
                if py < y: dirs.add("U")
                if py > y: dirs.add("D")
        if len(dirs)>=3:
            result.append(f'<circle cx="{x}" cy="{y}" r="5.2" fill="{COLORS[net]}"/>')
    return result,sum(map(len,jumps.values()))

def sensor_cap(ref,y):
    wire("5V",(550,y),(577,y))
    wire("GND",(593,y),(620,y))
    capacitor(ref,585,y,horizontal=True)
    text(655,y+7,f"{ref}  100nF",20)
    pin(ref,"1",(577,y),"5V")
    pin(ref,"2",(593,y),"GND")

def layout():
    text(40,57,"三霍尔接线总图",36,bold=True)
    text(1960,55,"Nano · MQ135 · A1104 × 3 · SG90 · DFR0440",24,MUTED,"end")
    stroke(25,82,1975,82,"#9aa9b4",1.3)
    text(100,149,"B1",25,anchor="middle",bold=True)
    stroke(77,202,123,202,width=3.5)
    stroke(87,218,113,218,width=3.5)
    text(138,200,"+",25,bold=True)
    wire("BAT+",(100,202),(100,170),(280,170))
    wire("BAT-",(100,218),(100,245),(280,245))
    text(100,291,"18650 / 1S",23,anchor="middle")
    text(100,320,"3.7V 标称",21,MUTED,"middle")
    rect(280,125,400,170)
    text(480,209,"U2  充电 / 保护 / 升压",25,anchor="middle",bold=True)
    text(480,269,"1S · 自带 USB-C 充电口",22,anchor="middle")
    text(300,162,"B+",22)
    text(300,237,"B−",22)
    text(660,162,"5V OUT",22,anchor="end")
    text(660,237,"GND OUT",22,anchor="end")
    text(480,324,"型号及持续 / 峰值输出待确认",20,"#9b4228","middle")
    for name,xy,net in [("B+",(280,170),"BAT+"),("B-",(280,245),"BAT-"),("5V OUT",(680,170),"5V"),("GND OUT",(680,245),"GND")]:
        pin("U2",name,xy,net)
    wire("5V",(680,170),(900,170))
    wire("GND",(680,245),(900,245))
    stroke(750,170,802,170,INK,3.5)
    for x in (750,802):
        shapes.append(f'<circle cx="{x}" cy="170" r="5" fill="white" stroke="{INK}" stroke-width="2"/>')
    text(776,128,"SW1",24,anchor="middle",bold=True)
    text(776,207,"开关 · ON 示意",18,MUTED,"middle")
    connector("J1",900,"背包端")
    connector("J2",1040,"主体端")
    wire("5V",(954,170),(1040,170))
    wire("GND",(954,245),(1040,245))
    text(997,218,"2芯线缆",17,MUTED,"middle")
    wire("5V",(1094,170),(1870,170),(1870,350),(550,350),(550,1350))
    wire("GND",(1094,245),(1930,245),(1930,1390),(620,1390),(620,405))
    text(715,336,"5V 电源母线",24,COLORS["5V"],bold=True)
    text(643,393,"GND",21,COLORS["GND"],bold=True)
    text(1910,1375,"GND 公共回线",22,COLORS["GND"],"end",True)

    rect(1010,480,340,850)
    text(1180,791,"U1",28,anchor="middle",bold=True)
    text(1180,837,"Arduino",31,anchor="middle",bold=True)
    text(1180,879,"Nano V3",31,anchor="middle",bold=True)
    text(1180,922,"ATmega328P",25,anchor="middle")
    text(1180,958,"5V 逻辑",24,anchor="middle")
    text(1180,1118,"未用引脚留空",23,MUTED,"middle")
    text(1180,1150,"AREF / VIN / RESET",21,MUTED,"middle")
    text(1180,1182,"外部不连接",21,MUTED,"middle")
    text(1180,1242,"符号位置不代表",20,MUTED,"middle")
    text(1180,1271,"实物引脚排列",20,MUTED,"middle")
    wire("5V",(1175,350),(1175,480))
    wire("GND",(1175,1330),(1175,1390))
    text(1192,469,"5V",23,COLORS["5V"])
    text(1192,1360,"GND",23)
    pin("U1","5V",(1175,480),"5V")
    pin("U1","GND",(1175,1330),"GND")
    for name,y,net in [("A0",610,"AIR"),("D2",855,"OPEN"),("D3",1065,"MID"),("D4",1275,"CLOSE")]:
        text(1030,y+8,name,25)
        pin("U1",name,(1010,y),net)
    for name,y,net in [("D9",650,"SERVO"),("D6",1065,"VIB")]:
        text(1330,y+8,name,25,anchor="end")
        pin("U1",name,(1350,y),net)
    sensor_cap("C2",445)
    wire("GND",(620,405),(892,405))
    wire("5V",(908,405),(1175,405))
    capacitor("C6",900,405,horizontal=True)
    pin("C6","1",(892,405),"GND")
    pin("C6","2",(908,405),"5V")
    text(900,435,"C6 100nF · 靠近 Nano",20,anchor="middle")

    rect(110,490,320,180)
    text(240,542,"U6",25,anchor="middle",bold=True)
    text(240,580,"MQ135",29,anchor="middle",bold=True)
    text(240,618,"5V 模块",23,anchor="middle")
    for name,y in [("VCC",520),("GND",565),("AO",610),("DO",650)]:
        text(412,y-9,name,21,anchor="end")
    wire("5V",(430,520),(550,520))
    wire("GND",(430,565),(620,565))
    wire("AIR",(430,610),(1010,610))
    stroke(430,650,470,650,INK,2.5)
    stroke(465,645,475,655,INK,2)
    stroke(465,655,475,645,INK,2)
    text(486,656,"NC",18,MUTED)
    text(830,594,"空气模拟信号",22,COLORS["AIR"],"middle")
    for name,xy,net in [("VCC",(430,520),"5V"),("GND",(430,565),"GND"),("AO",(430,610),"AIR")]:
        pin("U6",name,xy,net)
    sensor_cap("C7",690)
    for i,title,net,top in [(1,"全开","OPEN",735),(2,"半闭","MID",945),(3,"全闭","CLOSE",1155)]:
        vcc,ground,out=top+30,top+75,top+120
        ref=f"U{i+2}"
        rect(110,top,320,145)
        text(235,top+55,f"{ref} · H{i} {title}",25,anchor="middle",bold=True)
        text(235,top+91,"A1104-UA",23,anchor="middle")
        for name,y in [("1 VCC",vcc),("2 GND",ground),("3 OUT",out)]:
            text(412,y-8,name,20,anchor="end")
        wire("5V",(430,vcc),(550,vcc))
        wire("GND",(430,ground),(620,ground))
        wire(net,(430,out),(1010,out))
        text(930,out-17,title+"信号",22,COLORS[net],"middle")
        for name,xy,n in [("1",(430,vcc),"5V"),("2",(430,ground),"GND"),("3",(430,out),net)]:
            pin(ref,name,xy,n)
        rtop,rbottom=top+25,top+80
        wire("5V",(550,top-20),(820,top-20),(820,rtop))
        wire(net,(820,rbottom),(820,out))
        rect(812,rtop,16,rbottom-rtop,"white",INK,2)
        text(846,rtop+18,f"R{i}",22,bold=True)
        text(846,rtop+47,"10kΩ",22)
        pin(f"R{i}","1",(820,rtop),"5V")
        pin(f"R{i}","2",(820,rbottom),net)
        sensor_cap(f"C{i+2}",top+165)

    rect(1640,500,220,260)
    text(1750,568,"U7 · SG90",26,anchor="middle",bold=True)
    text(1750,610,"眼睑舵机",25,anchor="middle")
    text(1750,708,"5V",25,anchor="middle")
    text(1655,642,"SIG",21)
    text(1795,491,"VCC",21)
    text(1795,786,"GND",21)
    wire("5V",(1770,350),(1770,500))
    wire("5V",(1460,542),(1460,430),(1770,430))
    wire("5V",(1540,722),(1540,430))
    wire("GND",(1770,760),(1770,830))
    wire("GND",(1460,558),(1460,830),(1930,830))
    wire("GND",(1540,738),(1540,830))
    wire("SERVO",(1350,650),(1640,650))
    text(1370,633,"控制脉冲",18,COLORS["SERVO"])
    capacitor("C1",1460,550,positive=True,label=(1440,549,"end","1000µF",19))
    pin("C1","+",(1460,542),"5V")
    pin("C1","-",(1460,558),"GND")
    text(1440,603,"≥10V",19,anchor="end")
    capacitor("C8",1540,730,label=(1524,727,"end","100nF",18))
    pin("C8","1",(1540,722),"5V")
    pin("C8","2",(1540,738),"GND")
    for name,xy,net in [("VCC",(1770,500),"5V"),("GND",(1770,760),"GND"),("SIG",(1640,650),"SERVO")]:
        pin("U7",name,xy,net)

    rect(1640,1000,220,190)
    text(1750,1094,"U8",26,anchor="middle",bold=True)
    text(1750,1130,"DFR0440",27,anchor="middle",bold=True)
    text(1750,1166,"带驱动振动模块",21,anchor="middle")
    text(1655,1057,"S",21)
    text(1795,992,"VCC",21)
    text(1795,1215,"GND",21)
    wire("5V",(1600,350),(1600,960),(1770,960),(1770,1000))
    wire("5V",(1600,960),(1540,960),(1540,1092))
    wire("GND",(1540,1108),(1540,1250),(1930,1250))
    wire("GND",(1770,1190),(1770,1250))
    wire("VIB",(1350,1065),(1640,1065))
    text(1368,1047,"高电平启动",20,COLORS["VIB"])
    capacitor("C9",1540,1100,label=(1560,1097,"start","100nF",20))
    pin("C9","1",(1540,1092),"5V")
    pin("C9","2",(1540,1108),"GND")
    for name,xy,net in [("VCC",(1770,1000),"5V"),("GND",(1770,1190),"GND"),("S",(1640,1065),"VIB")]:
        pin("U8",name,xy,net)

    stroke(30,1415,1970,1415,"#9aa9b4",1.2)
    text(40,1448,"读图：红线=5V，黑线=GND，彩色线=信号；实心点表示连接，拱桥跨线不连接。每条线路均可连续追踪。",22)
    text(40,1480,"装配：H1→H2→H3 沿闭眼方向；局部 100nF 为去耦建议。电源选型、USB 并用及实机负载仍待确认。",21,MUTED)
    text(40,1508,"模块级功能接线图；按实物丝印确认端子，B− 与 GND OUT 不另加跨接线。",19,MUTED)
    text(1960,1508,"DS-NANO-3H-001 · REV B · 2026-11-09",18,MUTED,"end")

def build():
    layout()
    drawn,crossings=draw_routes()
    meta={"revision":"B","routes":routes,"terminals":terminals,"bridge_count":crossings}
    content=['<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        '<title id="title">Nano 三霍尔连续接线总图</title>',
        '<desc id="desc">所有电源、地及信号以连续导线连接；三霍尔分别接D2 D3 D4，MQ135接A0，舵机接D9，振动模块接D6。交叉不连接处以拱桥表示。</desc>',
        '<metadata id="electrical-routes">'+escape(json.dumps(meta,ensure_ascii=False))+'</metadata>',
        f'<rect width="{W}" height="{H}" fill="white"/>',
        '<rect x="18" y="18" width="1964" height="1494" fill="none" stroke="#1c2933" stroke-width="1.5"/>',
        '<g font-family="Microsoft YaHei, Noto Sans CJK SC, Segoe UI, Arial, sans-serif" stroke-linecap="round" stroke-linejoin="round">',
        *drawn,*shapes,*labels,'</g></svg>']
    svg="\n".join(content)+"\n"
    ET.fromstring(svg)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(svg,encoding="utf-8")
    print(f"{OUT}\n{len(routes)} routed segments; {len(terminals)} terminals; {crossings} explicit bridges; all nets continuous.")

if __name__ == "__main__":
    build()
