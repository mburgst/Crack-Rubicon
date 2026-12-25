"""dis.py ram.bin start end  -- 6510 disassembler incl. illegals"""
import sys
M={}
def s(m,l):
    for op,n in l: M[op]=(n,m)
A="brk ora kil slo nop ora asl slo php ora asl anc nop ora asl slo bpl ora kil slo nop ora asl slo clc ora nop slo nop ora asl slo jsr and kil rla bit and rol rla plp and rol anc bit and rol rla bmi and kil rla nop and rol rla sec and nop rla nop and rol rla rti eor kil sre nop eor lsr sre pha eor lsr alr jmp eor lsr sre bvc eor kil sre nop eor lsr sre cli eor nop sre nop eor lsr sre rts adc kil rra nop adc ror rra pla adc ror arr jmp adc ror rra bvs adc kil rra nop adc ror rra sei adc nop rra nop adc ror rra nop sta nop sax sty sta stx sax dey nop txa xaa sty sta stx sax bcc sta kil ahx sty sta stx sax tya sta txs tas shy sta shx ahx ldy lda ldx lax ldy lda ldx lax tay lda tax lax ldy lda ldx lax bcs lda kil lax ldy lda ldx lax clv lda tsx las ldy lda ldx lax cpy cmp nop dcp cpy cmp dec dcp iny cmp dex axs cpy cmp dec dcp bne cmp kil dcp nop cmp dec dcp cld cmp nop dcp nop cmp dec dcp cpx sbc nop isc cpx sbc inc isc inx sbc nop sbc cpx sbc inc isc beq sbc kil isc nop sbc inc isc sed sbc nop isc nop sbc inc isc".split()
def mode(o):
    lo=o&0x1f
    if o==0x20: return 'a'
    if o==0x6c: return 'ind'
    if o in(0,0x40,0x60): return ''
    if lo in(0,2,9,0xb): 
        if lo==2 and o<0x80: return ''
        return '#'
    if lo in(1,3): return 'ix'
    if lo in(4,5,6,7): return 'z'
    if lo in(8,0xa,0x18,0x1a,0x12): return ''
    if lo in(0xc,0xd,0xe,0xf): return 'a'
    if lo==0x10: return 'r'
    if lo in(0x11,0x13): return 'iy'
    if lo in(0x14,0x15,0x16,0x17): return 'zy' if o in(0x96,0x97,0xb6,0xb7) else 'zx'
    if lo in(0x19,0x1b): return 'ay'
    return 'ay' if o in(0x9e,0x9f,0xbe,0xbf) else 'ax'
F={'':(1,''),'#':(2,'#$%02x'),'z':(2,'$%02x'),'zx':(2,'$%02x,x'),'zy':(2,'$%02x,y'),'ix':(2,'($%02x,x)'),'iy':(2,'($%02x),y'),'a':(3,'$%04x'),'ax':(3,'$%04x,x'),'ay':(3,'$%04x,y'),'ind':(3,'($%04x)'),'r':(2,'$%04x')}
def dis(d,a,e):
    out=[]
    while a<e:
        o=d[a]; m=mode(o); n,f=F[m]
        b=d[a:a+n]
        if n==1: t=''
        elif m=='r': t=f%((a+2+(b[1]-256 if b[1]>127 else b[1]))&0xffff)
        elif n==2: t=f%b[1]
        else: t=f%(b[1]|b[2]<<8)
        out.append('%04x  %-9s %s %s'%(a,b.hex(' '),A[o],t)); a+=n
    return out
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read()
    for r in sys.argv[2:]:
        x,y=[int(v,16) for v in r.split('-')]; print('\n'.join(dis(d,x,y))); print('---')
