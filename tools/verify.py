# 만든 이미지 되읽기: 고친 글자 찍기 함수를 unicorn 으로 실제 실행(글자 모양·위치·레지스터 보존) + 화면 그려 보기 + 남은 일문·넘침 검사
import sys,struct,numpy as np;sys.path.insert(0,'tools');import psx
from PIL import Image,ImageDraw
from unicorn import *;from unicorn.mips_const import *
import capstone
F=lambda a:a-0x80010000+0x800;ORGV='org' in sys.argv
d=psx.Disc() if ORGV else psx.Disc('build/kr.bin');E=d.get('SLPS_010.72');FB=d.get('YAMAHA/FONT.BIN');BUF=0x80100000;rd=lambda n:d.get(f'YAMAHA/{n}.TXT')
u=Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_LITTLE_ENDIAN);u.mem_map(0,0x200000);wr=lambda a,b:u.mem_write(a&0x1fffff,bytes(b));wr(0x80010000,E[0x800:]);wr(0x80083478,struct.pack('<I',BUF));wr(BUF+0x7000,FB)
if 'asm' in sys.argv:
    for i in capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32).disasm(E[F(0x8002ae20):F(0x8002b010)],0x8002ae20): print(hex(i.address),i.mnemonic,i.op_str)
g=lambda r:u.reg_read(r);cell={};out=[]
def hook(uc,a,s,x):
    a=a&0x1fffff|0x80000000
    if a==0x80031CBC:   # LoadImage(칸, 그림)
        r=struct.unpack('<4h',uc.mem_read(g(UC_MIPS_REG_A0)&0x1fffff,8));h=np.frombuffer(uc.mem_read(g(UC_MIPS_REG_A1)&0x1fffff,72),'u1').reshape(12,6);cell['b']=np.stack([h&15,h>>4],2).reshape(12,12)>0;cell['r']=r
    elif a==0x8002B0C4: s16=lambda v:struct.unpack('<h',struct.pack('<H',v&0xffff))[0];out.append((s16(g(UC_MIPS_REG_A0)),s16(g(UC_MIPS_REG_A1)),cell['b'],g(UC_MIPS_REG_A3)!=0,cell['r']))
    elif a not in (0x800319F8,): return
    uc.reg_write(UC_MIPS_REG_PC,g(UC_MIPS_REG_RA))
for a in (0x80031CBC,0x8002B0C4,0x800319F8):
    for q in (a,a&0x1fffff): u.hook_add(UC_HOOK_CODE,hook,begin=q,end=q)
for a in (0x8001331C,0x80013BFC,0x80028EE0):
    for q in (a,a&0x1fffff): u.hook_add(UC_HOOK_CODE,lambda uc,a,s,x:uc.reg_write(UC_MIPS_REG_PC,g(UC_MIPS_REG_RA)),begin=q,end=q)
SV=[UC_MIPS_REG_S0,UC_MIPS_REG_S1,UC_MIPS_REG_S2,UC_MIPS_REG_S3,UC_MIPS_REG_S4,UC_MIPS_REG_S5,UC_MIPS_REG_S6,UC_MIPS_REG_S7]
def call(a,*q,st=0):
    sp=0x1FF000;u.reg_write(UC_MIPS_REG_SP,sp);wr(sp+0x10,struct.pack('<I',st))
    for r,v in zip((UC_MIPS_REG_A0,UC_MIPS_REG_A1,UC_MIPS_REG_A2,UC_MIPS_REG_A3),q): u.reg_write(r,v)
    for i,r in enumerate(SV): u.reg_write(r,0x1111*(i+1))
    u.reg_write(UC_MIPS_REG_RA,0x1F0000);u.emu_start(a&0x1fffff,0x1F0000,count=30000000);assert g(UC_MIPS_REG_SP)==sp and all(g(r)==0x1111*(i+1) for i,r in enumerate(SV)),'레지스터 깨짐';o=out[:];out.clear();return o,g(UC_MIPS_REG_V0)
MX=dict(칸=0);OV=[]
def scr(o,box=None,nm=''):
    I=np.full((240,320,3),(40,60,40),'u1')
    if box: x,y,w,h=box;I[y:y+h,x:x+w]=(10,10,30)
    for x,y,b,gray,_ in o:
        for p,q in zip(*np.nonzero(b)):
            if 0<=y+p<240 and 0<=x+q<320: I[y+p,x+q]=(150,150,150) if gray else (255,255,255)
            if box and not(box[0]<=x+q<box[0]+box[2]-2 and box[1]<=y+p<box[1]+box[3]): OV.append((nm,x+q,y+p))
    MX['칸']=max(MX['칸'],len(o));return Image.fromarray(I)
G=['HOKKAI','KANTO','TYUBU','KINKI','TYUGOKU'];N=[32,61,34,57,49];P={}
def put(n,off): b=rd(n);wr(BUF+off,b)
S=0x1E0000
import time
t0=time.time()
put('MOND',0)
for s in range(42):
    wr(S,struct.pack('<4h',0,0,0,s%3));o,_=call(0x8002A2D4,s,S);P['Q',s]=scr(o,(0x18,0x58,0x110,0x80),f'문제{s}')
put('P_DATA',0)
for s in range(15): o,_=call(0x8002AD04,s);P['P',s]=scr(o,(0x18,0x87,0x110,0x60),f'부품{s}')
# 문장(포인터 표) 
tb=lambda a:struct.unpack_from('<I',E,F(a))[0]
def st(L):
    c=0;o=[]
    for a,x,y in L: q,c=call(0x8002A1DC,tb(a),c,x,y);o+=q
    return scr(o,(0,0,320,240),hex(L[0][0]))
P['M',0]=st([(0x80067c60+4*k,0x16,0x98+12*k) for k in range(5)]+[(0x80067c8c,0x24,0x40),(0x80067c90,0x60,0x54),(0x80067c94,0x60,0x60)])
P['M',1]=st([(0x80067cbc+4*k,0x24,0x64+12*k) for k in range(6)]);P['M',2]=st([(0x80067cac,0x78,0x5c),(0x80067cb0,0x54,0x7c),(0x80067cb4,0x54,0x88),(0x80067d48,0xb4,0x88),(0x80067d4c,0xb4,0x98),(0x80067d74,0xb4,0xa8),(0x80067ca0,0x60,0x20),(0x80067cb8,0x60,0x30)])
if not ORGV:
    import build as B
    dec={B.KAN[i]:c for i,c in enumerate(B.FT.k)};bad=[]
    def chk(b,nm,end=None):
        i=0
        while i<len(b) and b[i]:
            c=b[i:i+2]
            if c not in(b'\r\n',b'\x81\x40') and c not in dec: bad.append((nm,i,c))
            i+=2
    for n in G+['SHOPLIST','MOND','P_DATA']: chk(rd(n),n)
    for a in [0x80067c60+4*k for k in range(5)]+[0x80067c8c+4*k for k in range(18)]+[0x80067d24+4*k for k in range(21)]: chk(E[F(tb(a)):][:64].split(b'\0')[0],hex(a))
    print('글꼴 밖 글자',bad[:5],'빈 글자',[c for c,x in zip(B.FT.k,range(9999)) if c not in ' @' and not any(b&0xf0 if k%2 else b for k,b in enumerate(FB[0x2D08+x*22:0x2D08+x*22+22]))])
    # 찍힌 모양 = 글꼴 모양
    wr(S,B.KAN[B.FT.m['한']]+b'\0\0');o,_=call(0x8002A1DC,0x80000000|S,5,50,60);import draw
    gg=draw.glyph('한',11);ok=np.array_equal(o[0][2][:11,:12],gg[1:12,:12]);print('찍힌 모양 같음',ok,'칸 위치',o[0][4],'기대',(0x340,0x100+5*12,3,12))
# 상점: 실제 상세 화면 함수 대신 같은 방식(12점씩)으로 찍기 함수를 호출
def lines(L,x,y,c=0):
    o=[]
    for k,l in enumerate(L):
        for i in range(0,len(l),2): q,_=call(0x8002AE00,l[i]|l[i+1]<<8,x+i*6,y+k*12,c);o+=q;c+=1
    return o
def sp(b):
    o=[b''];i=0
    while i<len(b) and (b[i] or i%2):
        if b[i:i+2]==b'\r\n': o.append(b'')
        else: o[-1]+=b[i:i+2]
        i+=2
    return o
SL=sp(rd('SHOPLIST'));i=0;T0=time.time()
for z,n in zip(G,N):
    L=sp(rd(z))
    for k in range(n):
        assert L[k*11]==SL[i],(i,'이름 다름')
        P['S',i]=scr(lines(L[k*11:k*11+11],0x30,0x36),(0x14,0x30,0x118,0x90),f'상점{i}');i+=1
P['L',0]=scr(lines(SL[:6],0x38,0x74),(0x20,0x60,0xf8,0x70),'목록')
print('최대 칸 수',MX['칸'],'넘침',sorted({v[0] for v in OV}),'걸린 시간 %.0f초'%(time.time()-t0))
def sheet(K,fn,crop=(0,0,320,240),c=4):
    w,h=crop[2]-crop[0],crop[3]-crop[1];I=Image.new('RGB',(c*(w+4),-(-len(K)//c)*(h+4)))
    for j,k in enumerate(K): I.paste(P[k].crop(crop),(j%c*(w+4),j//c*(h+4)))
    I.save(fn)
sheet([('Q',s) for s in range(1,21)]+[('Q',0)],'work/v1.png',(0x14,0x56,0x130,0xd8));sheet([('Q',s) for s in range(22,42)]+[('Q',21)],'work/v2.png',(0x14,0x56,0x130,0xd8))
sheet([('P',s) for s in range(15)],'work/v3.png',(0x14,0x84,0x130,0xea));sheet([('M',0),('M',1),('M',2),('L',0)]+[('S',s) for s in (0,1,18,24,69,106,141,156,193,206,220,232)],'work/v4.png')
