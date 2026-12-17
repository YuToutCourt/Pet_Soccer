import subprocess, numpy as np
SR=22050
NAMES='C C# D D# E F F# G G# A A# B'.split()
def load(f, ch=2):
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.float32).reshape(-1,ch).copy()
def save(f, y, extra=()):
    p=subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac',str(y.shape[1]),'-i','-',*extra,f],input=y.astype(np.float32).tobytes())
    assert p.returncode==0
def stft(x,n=1024,h=128):
    fr=np.lib.stride_tricks.sliding_window_view(x,n)[::h]*np.hanning(n)
    return np.abs(np.fft.rfft(fr,axis=1)), np.fft.rfftfreq(n,1/SR), SR/h
def onset(x):
    S,fq,fps=stft(x); L=np.log1p(10*S)
    fl=np.r_[0,np.maximum(np.diff(L,axis=0),0).sum(1)]; return (fl-fl.mean())/fl.std(), fps, S, fq
def fit_grid(fl,fps,bpm0,span=0.15):
    t=len(fl)/fps; best=(-1,0,0)
    for bpm in np.arange(bpm0-span,bpm0+span,0.002):
        p=60/bpm; ph=np.arange(0,p,p/256)
        idx=((ph[:,None]+np.arange(0,t-p,p)[None,:])*fps).astype(int)
        sc=fl[idx].mean(1); k=sc.argmax()
        if sc[k]>best[0]: best=(sc[k],bpm,ph[k])
    return best
def chroma_mat(S,fq):
    C=np.zeros((len(fq),12))
    for i,b in enumerate(fq):
        if 55<b<2000: C[i,int(round(12*np.log2(b/440)+9))%12]=1
    return S@C
KP=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
def key_of(ch):
    v=ch.sum(0); best=max(((np.corrcoef(np.roll(KP,k),v)[0,1],k) for k in range(12)))
    return best[1]
