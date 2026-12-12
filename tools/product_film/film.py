"""Offline CUDA product film renderer. No changes to firmware or CAD inputs."""
import argparse
import ctypes as C
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
from PIL import Image
from camera import shot

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEST=ROOT/"outputs"/"drowsy-sponge-film"
CACHE=ROOT/"build"/"film"
sys.path.insert(0,str(ROOT/"build"/"film-lib"))
import imageio_ffmpeg
P=C.c_void_p
I=C.c_int


def check(value):
    if value:
        raise RuntimeError(f"GPU call returned {value}")


def binary(arch):
    source=(HERE/"geometry.cuh").read_text(encoding="utf8")
    source=source.replace("// BOARD_INSERT",(HERE/"board.cuh").read_text(encoding="utf8"))
    source+="\n"+"\n".join((HERE/f).read_text(encoding="utf8") for f in ("studio.cuh","lens.cuh"))
    data=source.encode()
    name=hashlib.sha256(data+arch.encode()).hexdigest()[:20]
    path=CACHE/(name+".cubin")
    if path.exists():
        return path.read_bytes()
    dirs=[]
    if os.getenv("NVRTC_DIR"):
        dirs.append(Path(os.environ["NVRTC_DIR"]).resolve())
    if os.getenv("CUDA_PATH"):
        dirs.append(Path(os.environ["CUDA_PATH"]).resolve()/"bin")
    dirs.append(Path(sys.prefix)/"Lib"/"site-packages"/"torch"/"lib")
    dll=next((f for d in dirs for f in d.glob("nvrtc64_*.dll") if "alt" not in f.name),None)
    if dll is None:
        raise FileNotFoundError("Set NVRTC_DIR to the CUDA bin/ or torch/lib folder.")
    with os.add_dll_directory(str(dll.parent.resolve())):
        builtin=C.CDLL(str(next(dll.parent.glob("nvrtc-builtins64_*.dll"))))
        nv=C.CDLL(str(dll))
        prog=P()
        check(nv.nvrtcCreateProgram(C.byref(prog),data,b"film.cu",0,None,None))
        opts=(C.c_char_p*3)(b"--std=c++17",b"--use_fast_math",
                             ("--gpu-architecture=sm_"+arch).encode())
        result=nv.nvrtcCompileProgram(prog,len(opts),opts)
        size=C.c_size_t()
        nv.nvrtcGetProgramLogSize(prog,C.byref(size))
        log=C.create_string_buffer(size.value)
        nv.nvrtcGetProgramLog(prog,log)
        if log.value:
            print(log.value.decode())
        check(result)
        check(nv.nvrtcGetCUBINSize(prog,C.byref(size)))
        blob=C.create_string_buffer(size.value)
        check(nv.nvrtcGetCUBIN(prog,blob))
        check(nv.nvrtcDestroyProgram(C.byref(prog)))
        path.write_bytes(blob.raw)
        return blob.raw


class Renderer:
    def __init__(self, width, samples, fps, titles=True):
        self.w=width
        self.h=width*9//16
        self.fps=fps
        self.spp=samples
        self.titles=titles
        self.driver=d=C.WinDLL("nvcuda.dll")
        check(d.cuInit(0))
        ctx=P()
        check(d.cuDevicePrimaryCtxRetain(C.byref(ctx),0))
        check(d.cuCtxSetCurrent(ctx))
        major,minor=I(),I()
        check(d.cuDeviceComputeCapability(C.byref(major),C.byref(minor),0))
        blob=binary(f"{major.value}{minor.value}")
        mod=P()
        check(d.cuModuleLoadData(C.byref(mod),blob))
        self.funcs={}
        for name in ("render","lens","highlights","finish"):
            fn=P()
            check(d.cuModuleGetFunction(C.byref(fn),mod,name.encode()))
            self.funcs[name]=fn
        n=self.w*self.h
        def alloc(size):
            ptr=P()
            check(d.cuMemAlloc_v2(C.byref(ptr),C.c_size_t(size)))
            return ptr
        self.img,self.out,self.shots,self.overlay,self.dst=map(alloc,(16*n,12*n,27*4*samples,4*n,3*n))
        self.small=alloc(((self.w+7)//8)*((self.h+7)//8)*12)
        self.rgb=np.empty((self.h,self.w,3),np.uint8)
        check(d.cuMemsetD8_v2(self.overlay,0,4*n))

    def launch(self,name,*args):
        d=self.driver
        values=[*args,I(self.w),I(self.h),I(self.spp)]
        ptrs=(P*len(values))(*(C.addressof(a) for a in values))
        scale=8 if name=="highlights" else 1
        check(d.cuLaunchKernel(self.funcs[name],(self.w-1)//(16*scale)+1,(self.h-1)//(8*scale)+1,1,
                               16,8,1,0,None,ptrs,None))

    def frame(self,t):
        d=self.driver
        dt=.42/self.fps
        settings=np.stack([shot(t+dt*i/self.spp) for i in range(self.spp)])
        check(d.cuMemcpyHtoD_v2(self.shots,P(settings.ctypes.data),settings.nbytes))
        self.launch("render",self.img,self.shots)
        self.launch("lens",self.img,self.out,self.shots)
        self.launch("highlights",self.out,self.small)
        if self.titles:
            from titles import overlay
            rgba=overlay(t,self.w,self.h)
            check(d.cuMemcpyHtoD_v2(self.overlay,rgba,len(rgba)))
        self.launch("finish",self.img,self.out,self.small,self.shots,self.overlay,self.dst)
        check(d.cuMemcpyDtoH_v2(P(self.rgb.ctypes.data),self.dst,self.rgb.nbytes))
        return self.rgb


def render(args):
    DEST.mkdir(exist_ok=True,parents=True)
    CACHE.mkdir(exist_ok=True,parents=True)
    renderer=Renderer(args.width,args.samples,args.fps,not args.clean)
    start=time.perf_counter()
    if args.stills:
        for t in args.stills:
            frame=renderer.frame(t)
            print(f"{t:.2f} s, {time.perf_counter()-start:.2f} elapsed",flush=True)
            if args.poster:
                path=DEST/"Drowsy-Sponge.jpg"
                Image.fromarray(frame).save(path,quality=97,subsampling=0)
            else:
                Image.fromarray(frame).save(CACHE/f"f{t:05.2f}.png",compress_level=2)
        return
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    movie=DEST/"Drowsy-Sponge.mp4" if args.final else CACHE/"draft.mp4"
    cmd=[ffmpeg,"-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
         "-video_size",f"{renderer.w}x{renderer.h}","-framerate",str(args.fps),"-i","-",
         "-i",str(DEST/"score.wav"),"-c:v","libx264","-crf","15" if args.final else "19",
         "-preset","fast","-pix_fmt","yuv420p","-vf","scale=out_color_matrix=bt709",
         "-x264-params","colorprim=bt709:transfer=bt709:colormatrix=bt709",
         "-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",
         "-c:a","aac","-b:a","256k","-movflags","+faststart",
         "-metadata","title=Drowsy Sponge | 会犯困的空气提醒器",str(movie)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i in range(40*args.fps):
            frame=renderer.frame(i/args.fps)
            encoder.stdin.write(frame)
            if (i+1)%args.fps==0:
                print(f"{(i+1)/args.fps:.0f} / 40   {time.perf_counter()-start:.1f}s elapsed",flush=True)
        encoder.stdin.close()
        if encoder.wait()!=0:
            raise RuntimeError("FFmpeg encode failed")
    print(movie)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--width",type=int,default=1920)
    parser.add_argument("--samples",type=int,default=4)
    parser.add_argument("--fps",type=int,default=60)
    parser.add_argument("--stills",type=float,nargs="+")
    parser.add_argument("--clean",action="store_true")
    parser.add_argument("--poster",action="store_true")
    parser.add_argument("--final",action="store_true")
    render(parser.parse_args())
