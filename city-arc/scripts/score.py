"""Render an original 39-second instrumental cue synchronized to the city arc edit."""
import wave
import numpy as np
from city import CUTS

SR = 44100
def secs(t):
    return np.arange(round(SR*t))/SR

def smooth(x):
    u=np.clip(x,0,1)
    return u*u*(3-2*u)

def hz(p):
    return 440*2**((p-69)/12)

def write(path):
    rng=np.random.default_rng(3928)
    full=secs(CUTS[-1]/30)
    output=np.zeros(len(full))
    def add(t,arr):
        j=round(t*SR)
        end=min(len(output),j+len(arr))
        if j<end:
            output[j:end]+=arr[:end-j]
    def pluck(t,n,level,long=False):
        x=secs(3 if long else 1.9)
        v=np.zeros_like(x)
        phase=2*np.pi*hz(n)*(x-.00052*np.exp(-25*x))+.11*np.sin(x*29)
        partials=(1,2.004,2.42,3.013,4.46,5.4) if long else (1,2.001,3.003,4.005,5.012,6.015)
        weights=(1,.42,.12,.24,.09,.04) if long else (1,.42,.29,.23,.09,.12)
        for r,w in zip(partials,weights):
            v+=w*np.sin(phase*r+.26*r)*np.exp(-x*((.68+.39*r) if long else (1.38+.71*r)))
        add(t,level*v*smooth(x/.003)*smooth((x[-1]-x)/.17))
    def pad(t,d,notes,gain):
        x=secs(d);v=np.zeros_like(x)
        for j,n in enumerate(notes):
            for delta in [-.002,0,.002]:
                p=2*np.pi*hz(n)*x*(1+delta)+rng.uniform(0,6)+.08*np.sin(x*3.5+n)
                v+=(np.sin(p)+.27*np.sin(2*p)+.11*np.sin(3*p))*np.exp(-.2*j)
        add(t,gain*v/v.std()*smooth(x/.49)*smooth((d-x)/.76))
    def drum(t,g):
        x=secs(1.35)
        p=2*np.pi*(55*x-3.5*np.exp(-38*x))
        add(t,g*(np.sin(p)+.28*np.sin(1.95*p)+.135*np.sin(3.01*p))*np.exp(-7*x)*smooth(x/.004))
    def air(t,d,level):
        x=secs(d)
        signal=rng.normal(size=len(x))
        f=np.fft.rfftfreq(len(x),1/SR)
        z=np.fft.irfft(np.fft.rfft(signal)*(1-np.exp(-(f/130)**2))*np.exp(-(f/1560)**2),n=len(x))
        add(t,level*z/z.std()*smooth(x/(d*.67))*smooth((d-x)/(d*.33)))
    def flute(t,d,n):
        x=secs(d)
        p=2*np.pi*hz(n)*(x+.00062*np.exp(-23*x))+.325*np.sin(x*32)*smooth(x/.17)
        v=np.sin(p)+.19*np.sin(p*2)+.10*np.sin(p*3)
        add(t,.071*v*smooth(x/.115)*smooth((d-x)/.24))
    # Opening and the first crest.
    drum(.088,.28)
    pluck(.21,47,.135,True)
    pad(0,4.12,[35,47,54,62,71],.072)
    pad(2.74,3.60,[33,45,52,59,64],.084)
    for when,n,vol in [(.32,59,.16),(.99,66,.094),(1.43,69,.149),(2.40,71,.11),(3.29,74,.203),(3.34,62,.132),(4.37,71,.123),(4.89,69,.10),(5.17,66,.072)]:
        pluck(when,n,vol)
    drum(3.3,.27)
    flute(3.29,1.59,74)
    air(2.39,1.39,.032)
    # Plucked strings, a breath-led melody, and a four-note answer for each cadence.
    beat=98/185
    start=CUTS[2]/30
    sections=[
        (35,[59,66,71,74,78,76,74,71]),(31,[67,71,74,78,81,78,74,71]),
        (38,[62,69,74,76,78,74,71,69]),(33,[64,69,71,76,81,76,74,69]),
        (31,[67,74,78,79,83,81,78,74]),(35,[71,66,62,66,71,69,66,62]),
        (31,[55,59,62,71,74,78]),(33,[57,64,69,71,66,64]),
        (35,[59,66,71,78,74,71]),(33,[57,64,69,76,74,69]),
        (38,[62,66,74,78]),(33,[57,64,69,76,81,78,76,71]),
        (31,[55,62,67,74,78,79,78,74]),(35,[59,62,66,71,78,81,83,78]),
        (31,[55,62,71,74,78,83,81,78]),(33,[57,64,69,71,81,78,74,69])]
    pos=0
    for root,notes in sections:
        length=len(notes)*.5
        t=start+beat*pos
        soft=24<=pos<36
        pad(t-.36,length*beat+1,[root,root+12,root+19,notes[2],notes[3]],.078 if soft else .105)
        drum(t,.167 if soft else .24)
        pluck(t,root+12,.133,True)
        for j,n in enumerate(notes):
            when=t+j*beat*.5
            if j==0 or (j==4 and not soft):
                pluck(when+.064,n+12,.067)
            if not soft or j%2==0 or j==3:
                pluck(when,n,[.18,.093,.143,.087,.149,.097,.114,.09][j])
            if j%4==2 and not soft:
                drum(when,.084)
        flute(t+.12,beat*(length-.18),notes[-2] if soft else notes[2])
        pos+=length
    assert pos==58
    for shot in (3,5,8,13,17,23,26,28):
        t=CUTS[shot-1]/30
        air(t-.85,1.31,.037)
    for shot in (7,15,21,24,27):
        pluck(CUTS[shot-1]/30+.14,83,.051,True)
    last=CUTS[-2]/30
    drum(last,.31)
    pad(last-.31,2.99,[35,47,54,62,71],.073)
    for n,at,vol in [(47,0,.22),(59,.066,.137),(66,.109,.145),(71,.153,.176)]:
        pluck(last+at,n,vol,True)
    # Separate impulse responses for the left and right sides of the hall.
    x=secs(2.3)
    stereo=[]
    for ch in range(2):
        ir=rng.normal(size=len(x))*np.exp(-3.62*x)*smooth((x-.019)/.065)
        ir=np.convolve(ir,np.hanning(9),'same')
        ir/=np.linalg.norm(ir)
        size=1<<(len(output)+len(ir)-1).bit_length()
        wet=np.fft.irfft(np.fft.rfft(output,size)*np.fft.rfft(ir,size),n=size)[:len(output)]
        sig=(output+.114*wet)*(1-smooth((full-38.02)/.95))
        stereo.append(.856*np.tanh(1.15*sig))
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.array(stereo).T*32767).astype('<i2').tobytes())
