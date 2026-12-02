#   ============================================================
#   display random sequences
#   ============================================================
from beep2 import SeqRand, Base
from sys import argv

def display(rs:SeqRand):
    dsp = [ [ ' ' for x in range(rs.num) ] for y in range(rs.maxv + 1) ]
    rs.setNext(rs)
    rs.gen()
    for n, s in enumerate(rs.steps):
        for y in range(s.val + 1):
            dsp[y][n] = '#'

    dsp[0] = ['-' for x in range(rs.num) ]        
    dsp.reverse()
    for row in dsp: print(*row)

rs = SeqRand(Base(), *argv[1:])
display(rs)
