# 2편 트랙 1 한글판 만들기 → build/kr.bin (원본은 읽기만). python tools/build.py [null=무변경 왕복 검사]
import sys,os,re,struct,hashlib,unicodedata,numpy as np;sys.path.insert(0,'tools')
import psx,tim,canvas,draw;from form1 import fix
ORG='4dda89cac1a8e9900e13b58c005a9873';EXE='SLPS_010.72';FONTF='YAMAHA/FONT.BIN'
F=lambda a:a-0x80010000+0x800
G=['HOKKAI','KANTO','TYUBU','KINKI','TYUGOKU'];N=[32,61,34,57,49];CAP={'SHOPLIST':0x2000,**{g:0x5000 for g in G},'MOND':0x7000,'P_DATA':0x7000}
KAN=[]
for r in range(16,48):
    for c in range(94):
        b=bytes((0xA1+r-1,0xA1+c))
        try: KAN.append(b.decode('euc_jp').encode('cp932'))
        except UnicodeDecodeError: pass
KAN=KAN[:2965]
ADV={' ':5,'@':8,'①':8,',':7,'.':7,'!':7,'?':10}
class Font:
    def __init__(s):
        s.path='data/charmap.txt';s.k=[l.rstrip('\n') for l in open(s.path,encoding='utf-8')] if os.path.exists(s.path) else [];s.m={c:i for i,c in enumerate(s.k)}
    def code(s,c):
        if c=='　': return b'\x81\x40'
        if c not in s.m: s.m[c]=len(s.k);s.k.append(c)
        return KAN[s.m[c]]
    def adv(s,c):
        if c=='　': return 12
        a=ADV.get(c) or (4 if c=='．' else 0) or int(draw.font(11).getlength(c));assert 1<=a<=12,(c,a);return a
    dot=staticmethod(lambda t:re.sub(r'(?<=[A-Za-z])\.(?=[A-Za-z])','．',t))   # 영문 사이 점은 좁게
    def width(s,t): return sum(s.adv(c) for c in s.dot(t))-1
    def glyph(s,c):
        a=np.zeros((11,16),bool)
        if c not in ' @':   # @ = 숫자 폭 빈칸, ① = 다른 숫자와 같은 폭의 1 (결과 화면 줄 맞춤)
            g=draw.glyph({'．':'.','①':'1'}.get(c,c),11).copy();g=np.roll(g,1,1) if c=='①' else g;ys,xs=np.nonzero(g)
            while ys.max()-ys.min()>10:   # 똑같은 이웃 줄 하나를 뺌
                k=[q for q in range(ys.min(),ys.max()) if g[q].any() and (g[q]==g[q+1]).all()][-1];g=np.vstack([g[:k],g[k+1:],g[:1]*0]);ys,xs=np.nonzero(g)
            dy=min(-1,10-int(ys.max()));dy=max(dy,-int(ys.min()));assert ys.max()+dy<=10 and xs.max()<12,(c,ys.min(),ys.max(),xs.max())
            for p,q in zip(ys,xs): a[p+dy,q]=1
        b=bytearray(np.packbits(a,axis=1).tobytes());b[1]|=s.adv(c);return bytes(b)
    def enc(s,t): return b''.join(s.code(c) for c in s.dot(t))
FT=Font()
def wrap(t,w):
    # 낱말 단위, 부호 뒤에서도 나눔. 꼬리 낱말 하나만 남으면 앞줄에서 하나 내려 줌
    U=re.findall(r' ?[^ .,!?]*(?:[.,!?]+(?=[^ .,!?\'")\d])|[.,!?][^ .,!?]*)*[^ .,!?]*',t);U=[u for u in U if u];assert ''.join(U)==t,(U,t)
    L=[[]]
    for u in U:
        if L[-1] and FT.width(''.join(L[-1])+u)>w: L.append([])
        L[-1].append(u if L[-1] else u.lstrip(' '))
    if len(L)>1 and len(L[-1])==1 and len(L[-2])>2:   # 끝줄에 낱말 하나만 남기지 않음
        x=L[-2].pop();L[-1]=[x.lstrip(' '),(' ' if not re.search(r'[.,!?]$',x) else '')+L[-1][0]]
    return [''.join(x) for x in L]
nk=lambda s:unicodedata.normalize('NFKC',s).replace('　','')
def shops():
    CL={}
    for l in open('data/closed_kr.txt',encoding='utf-8'): a,b=l.rstrip('\n').split('|');CL[a]=b
    T=[l.rstrip('\n').split('|')[1:] for l in open('data/shop_kr.txt',encoding='utf-8')];assert len(T)==233;D=psx.Disc();out={};i=0
    for g,n in zip(G,N):
        S=D.get(f'YAMAHA/{g}.TXT').decode('cp932').split('\r\n');o=[]
        for k in range(n):
            r=S[k*11:k*11+11];t=T[i];ad=t[1:];assert 2<=len(ad)<=4,t
            if len(ad)==4: ad=[ad[0],ad[1],ad[2]+' '+ad[3]]
            if max(FT.width(x) for x in ad)>214:   # 넘치면 넘치는 줄부터 낱말을 다음 줄로
                z=[];q=''
                for wd in ' '.join(ad).split(' '):
                    if q and (FT.width(q+' '+wd)>214 or q==ad[0]): z.append(q);q=wd
                    else: q=(q+' '+wd).strip()
                ad=z+[q];assert len(ad)<=3,(i,ad);print('주소 줄 나눔',i,ad)
            tm=nk(r[8]).replace(' ','');assert tm.startswith('営業');tm=tm[2:].replace('S有','　S있음').replace('-----','-----')
            q=re.sub(r'[ノの]','の',re.sub(r'レ[-－ー]ス','レース',nk(r[9]).replace(' ','')));assert q.startswith('定休日');q=CL[q[3:]]
            z=[t[0],'주소　'+nk(r[1]).replace(' ','').replace('住所','')]+['　　　'+a for a in ad]+['']*(3-len(ad))+['']
            z+=['전화　'+nk(r[6])[3:].strip(),'팩스　'+nk(r[7])[3:].strip(),'영업　'+tm.replace('~','~'),'휴무　'+q,'']
            assert len(z)==11 and nk(r[6]).startswith('TEL') and nk(r[7]).startswith('FAX')
            for x in z: assert FT.width(x)<=252 if x else 1,(i,x,FT.width(x))
            o+=z;i+=1
        out[g]=o
    out['SHOPLIST']=[t[0] for t in T];assert all(FT.width(t[0])<=228 for t in T);return out
W=262
def quiz():
    Q={l.split('|')[0]:l.rstrip('\n').split('|')[1:] for l in open('data/quiz_kr.txt',encoding='utf-8')};o=[]
    for s in 'AB':
        o+=[f'모의시험 문제({s})',('시험 문제' if s=='A' else '시험 시간')+' 10분','1문제 5점×20문제=100점','','A.B.C 중에서 하나를 선택해 주세요.','','','','','']
        for n in range(1,21):
            q,a,b,c=Q[f'{s}{n}'];L=wrap(q,W);assert len(L)<=(2 if 1 else 3),(s,n,L);u=[f'(문제{n})']+L+['']*(3-len(L))
            for ch,x in zip('AB',(a,b)): assert FT.width(f'{ch}.{x}')<=W,(s,n,ch,FT.width(f'{ch}.{x}'));u+=[f'{ch}.{x}','']
            v=wrap('C.'+c,W-12);assert len(v)<=2,(s,n,v);u+=[v[0],'　'+v[1] if len(v)>1 else ''];assert len(u)==10;o+=u
    J=psx.Disc().get('YAMAHA/MOND.TXT').decode('cp932').split('\r\n')[420:]
    for l in J:
        l=nk(l) if '問' not in l else unicodedata.normalize('NFKC',l).replace('模擬試験問題解答','모의시험 문제 해답').replace('模擬試験問題','모의시험 문제').replace('〔','(').replace('〕',')').replace('問題A解答','문제A 해답').replace('問題B解答','문제B 해답').replace('問','문').replace('　',' ');o.append(re.sub('  +','　',l))
    return o
def parts():
    o=[]
    for l in open('data/parts_kr.txt',encoding='utf-8'):
        t,b=l.rstrip('\n').split('|');L=wrap(b,W);assert len(L)<=6,(t,len(L));o+=[t]+L+['']*(7-len(L))
        if 0: print(L)
    return o
# --- 글자 찍기 함수 안쪽을 짧게 다시 써서 비례폭을 넣음
R=dict(zero=0,at=1,v0=2,v1=3,a0=4,a1=5,a2=6,a3=7,t0=8,t1=9,t2=10,t3=11,t4=12,t5=13,t6=14,t7=15,s0=16,s1=17,s2=18,t8=24,t9=25,sp=29,ra=31)
I_=lambda op,rs,rt,im:struct.pack('<I',op<<26|R[rs]<<21|R[rt]<<16|im&0xffff)
RT=lambda rs,rt,rd,sh,fn:struct.pack('<I',R[rs]<<21|R[rt]<<16|R[rd]<<11|sh<<6|fn)
NOP=bytes(4);C0,C1=0x8002AE28,0x8002B00C;ST=C1-12
def code():
    o=[];lab={};fx=[]
    e=lambda *w:o.extend(w);L=lambda n:lab.__setitem__(n,len(o))
    def br(op,rs,rt,n): fx.append((len(o),op,rs,rt,n));o.append(None)
    hi=(ST+0x8000)>>16;lw=lambda r,k:I_(35,'t9',r,ST+k);sw=lambda r,k:I_(43,'t9',r,ST+k)
    e(I_(36,'v0','t0',1),I_(15,'zero','t9',hi),lw('t1',0),lw('t2',4),I_(12,'t0','t0',15));br(5,'t0','zero','w');e(lw('t3',8),I_(9,'zero','t0',12));L('w')
    e(I_(9,'t1','t1',12));br(5,'t1','s1','new');e(NOP);br(4,'t2','s2','go');e(NOP);L('new');e(RT('zero','zero','t3',0,0x21));L('go')
    e(sw('s1',0),sw('s2',4),RT('s1','t3','s1',0,0x23),I_(9,'t3','t3',12),RT('t3','t0','t3',0,0x23),sw('t3',8))
    e(I_(9,'sp','v1',0x20),I_(9,'zero','a1',11),I_(15,'zero','t8',1));L('row')
    e(I_(36,'v0','t1',0),I_(36,'v0','t2',1),I_(9,'v0','v0',2),RT('zero','t1','t1',24,0),RT('zero','t2','t2',16,0),RT('t1','t2','t1',0,0x25),I_(9,'zero','t4',3));L('hw')
    e(RT('zero','zero','t5',0,0x21),I_(9,'zero','t6',1));L('px');br(1,'t1','a0','sk');e(NOP,RT('t5','t6','t5',0,0x25));L('sk')   # bgez = op1 rt1
    e(RT('zero','t6','t6',4,0));br(5,'t6','t8','px');e(RT('zero','t1','t1',1,0));e(I_(41,'v1','t5',0),I_(9,'t4','t4',-1));br(5,'t4','zero','hw');e(I_(9,'v1','v1',2))
    e(I_(9,'a1','a1',-1));br(5,'a1','zero','row');e(NOP,I_(41,'v1','zero',0),I_(41,'v1','zero',2),I_(41,'v1','zero',4));lab['end']=(C1-C0)//4;br(4,'zero','zero','end');e(NOP)
    for i,op,rs,rt,n in fx:
        d=lab[n]-i-1;o[i]=struct.pack('<I',(1<<26|R[rs]<<21|1<<16|d&0xffff)) if op==1 else I_(op,rs,rt,d)
    b=b''.join(o);assert len(b)<=ST-C0,(len(b),ST-C0);return b.ljust(ST-C0,b'\0')+struct.pack('<3i',-999,-999,0)
class Patch:
    def __init__(s,d): s.d=d;s.b={};s.done={};s.grow={}
    def put(s,f,o,n):
        if f not in s.b: s.b[f]=bytearray(s.d.get(f));s.done[f]=[]
        assert o+len(n)<=max(len(s.b[f]),s.grow.get(f,0)),(f,o,len(n),len(s.b[f]));assert all(o+len(n)<=a or o>=b for a,b in s.done[f]),(f,hex(o));s.done[f].append((o,o+len(n)));s.b[f][o:o+len(n)]=n
def msgs():
    M=[]
    for l in open('data/msg_kr.txt',encoding='utf-8'): a,t=l.rstrip('\n').split('|');M.append((0x80060000+int(a,16),t))
    return M+[(0x80067D24+n*4,(f'@{n}' if n<10 else str(n)).replace('1','①')+'개') for n in range(20)]+[(0x80067D74,'전 문제 정답!!')]
POOL=[(0x8001058C,0x80010660),(0x800106D8,0x800108C0),(0x800108D0,0x800108E0),(0x800831E4,0x8008328C)]
def make(d):
    p=Patch(d);sz={}
    for n,L in {**shops(),'MOND':quiz(),'P_DATA':parts()}.items():
        f=f'YAMAHA/{n}.TXT';z=d.files[f][1];src=d.get(f).decode('cp932').split('\r\n');b=b'\r\n'.join(FT.enc(x) for x in L)
        if n!='MOND': b+=b'\r\n'
        nl=lambda q:sum(q[i:i+2]==b'\r\n' for i in range(0,len(q),2))
        assert nl(b)>=nl(d.get(f))-3 and len(b)<=min(CAP[n],-(-z//2048)*2048),(n,nl(b),nl(d.get(f)),len(b),z)
        print(n,'줄',nl(b),'/',nl(d.get(f)),'크기',len(b),'/',z);sz[f]=len(b)
        if len(b)>z: p.grow[f]=len(b)
        p.put(f,0,b.ljust(z,b'\0'))
    fr=[list(x) for x in POOL];seen={}
    for a,b in POOL: p.put(EXE,F(a),bytes(b-a))
    E=p.b[EXE]
    for a,t in sorted(msgs(),key=lambda x:-len(x[1])):
        o=FT.enc(t)+b'\0'
        if o not in seen:
            for r in fr:
                if r[1]-r[0]>=len(o): seen[o]=r[0];E[F(r[0]):F(r[0])+len(o)]=o;r[0]+=-(-len(o)//4)*4;break
            else: raise SystemExit('문장 자리 부족 '+t)
        p.put(EXE,F(a),struct.pack('<I',seen[o]))
    p.put(EXE,F(C0),code());print('문장 자리 남음',[b-a for a,b in fr])
    assert len(FT.k)<2900;
    for i,c in enumerate(FT.k): p.put(FONTF,0x2D08+i*22,FT.glyph(c))
    import gfx
    for f,i,t,a in gfx.all_(d):
        n=canvas.pack(a,t['bpp']);assert len(n)==t['w16']*2*t['img'].shape[0],(f,i,len(n));p.put(f,t['pos'],n)
    open(FT.path,'w',encoding='utf-8').write(''.join(x+'\n' for x in FT.k));print('글자',len(FT.k));return p
MV={'SENNA1.STR':'SENNA1','SENNA2.STR':'SENNA2'}
if __name__=='__main__':
    raw=bytearray(open(psx.P,'rb').read());assert hashlib.md5(raw).hexdigest()==ORG;d=psx.Disc();ns=0
    def wsec(l,data):
        global ns
        o=l*2352;s=bytearray(raw[o:o+2352]);assert not s[18]&0x20,('form2',l)
        if s[24:2072]!=data: s[24:2072]=data;raw[o:o+2352]=fix(s);ns+=1
    if 'null' in sys.argv:
        for n in (EXE,FONTF,'YAMAHA/KANTO.TXT','YAMAHA/YAMAHA1.BLK','SENNA1.STR','SENNA2.STR'):
            l,z=d.files[n]
            for k in range(0,(z+2047)//2048,max(1,z//2048//200)):
                s=bytearray(raw[(l+k)*2352:(l+k+1)*2352])
                if s[18]&0x20: continue
                assert bytes(fix(bytearray(s)))==bytes(s),(n,k)
        print('무변경 왕복 같음');sys.exit()
    p=make(d)
    for f,b in p.b.items():
        l,z=d.files[f];assert len(b)==max(z,p.grow.get(f,0));b=bytes(b)
        if len(b)!=z:   # 같은 섹터 수 안에서 길이만 늘어남 → 목차 크기 값도 고침
            assert -(-len(b)//2048)==-(-z//2048);key=struct.pack('<I',l)+struct.pack('>I',l)+struct.pack('<I',z)+struct.pack('>I',z);H=[]
            at=raw.find(key)
            while at>=0: q,k=divmod(at,2352);H.append((q,k-24,bytes(raw[q*2352+24:q*2352+2072])));at=raw.find(key,at+1)
            assert len(H)==1,(f,H and [h[:2] for h in H]);q,k,c=H[0];wsec(q,c[:k+8]+struct.pack('<I',len(b))+struct.pack('>I',len(b))+c[k+16:]);z=len(b);print('목차 크기 고침',f,z)
        for k in range((z+2047)//2048):
            c=b[k*2048:k*2048+2048];o=(l+k)*2352+24;wsec(l+k,c+bytes(raw[o+len(c):o+2048]))
    for f,n in MV.items():
        l,z=d.files[f];new=open(f'work/mv/{n}_kr.str','rb').read();old=open(f'work/{n}.str','rb').read();assert raw[l*2352:l*2352+len(old)]==old and len(new)==len(old)
        for k in range(len(new)//2352):
            a=new[k*2352:k*2352+2352]
            if a!=old[k*2352:k*2352+2352]: wsec(l+k,a[24:2072])
    os.makedirs('build',exist_ok=True);open('build/kr.bin','wb').write(raw);print('바뀐 섹터',ns,'md5',hashlib.md5(raw).hexdigest())
