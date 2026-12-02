#   ============================================================
#   beeping training enhancer
#   ============================================================
from collections import Counter
from datetime import datetime
from getopt import getopt
from modBeeper import Beeper
from os.path import isfile
from sys import argv
from threading import Event
import random, re, signal
from minlevel import MinLevel

class Step(object):
    def __init__(self, val:int, sec:int):
        self.val = val
        self.sec = sec
        self.next = 0
    def __str__(self):
        return f'({self.val} {self.sec} {self.next})'

class Base(object):
    def __init__(self):
        self.beeper = Beeper()
        self.next = self.now()
        self.exit = Event()
        self.stats = Counter()
        # up shift
        self.up = 0
        # duration factor
        self.fdur = 1.0
        self.mml = MinLevel(0.5)
        for sig in ('TERM', 'INT'):
            signal.signal(getattr(signal, 'SIG' + sig), self.quit)
        random.seed()
    
    def now(self):
        return datetime.timestamp(datetime.now())

    def moveNext(self, sec:int):
        self.next += sec

    def beepUp(self):
        self.beeper.play('DG', 200)
    def beepDown(self):
        self.beeper.play('FD', 200)
    def beepStart(self):
        self.beeper.play('c', 200)

    def sleep(self, sec:float=1):
        for n in range(int(sec * 100)):
            self.exit.wait(0.01)
    
    def count(self, step:Step):
        self.stats[step.val] += step.sec

    def quit (self, *args):
        self.exit.set()
        if self.stats:
            self.dumpStats()
        exit()

    @staticmethod
    def tStr(sec:int)->str:
        min = int(sec / 60)
        hrs = int(min / 60)
        min = min % 60
        sec = int(sec % 60)
        return f'{hrs:d}:{min:02d}:{sec:02d}' if hrs > 0 else f'{min:2d}:{sec:02d}'
    
    @staticmethod
    def ftStr(sec:int)->str:
        return f'{Base.tStr(sec):>8}'

    def dumpStats(self):
        file = __file__ + '.stats'
        hist = Counter()
        if isfile(file):
            with open(file, 'r') as fh:
                a = [int(c) for c in fh.read().split()]
                for v, s in enumerate(a):
                    hist[v] += s
        for v, s in self.stats.items():
            hist[v] += s
        if not hist: return
        a = [hist[v] for v in range(0, max(hist.keys()) + 1)]
        def statStr(sec:int):
            min = int(sec / 60)
            hrs = int(min / 60)
            min = min % 60
            return f'{hrs:4d}:{min:02d}'
        print('statistics:')
        for v, s in enumerate(a):
            print(f'{v:3d}:', statStr(s))
        print('sum:', statStr(sum(a)))
        if self.stats:
            with open(file, 'w') as fh:
                fh.write(' '.join([str(s) for s in a]))
    
class Sequence(object):
    def __init__(self, base:Base):   
        self.steps = []
        self.next = None
        self.base = base
        self.sec = 0

        self.sval = lambda val : max(0, int(val) + base.up)
        self.mml = lambda a : base.mml.fl(a) 

    def setNext(self, next:'Sequence'):
        self.next = next

    def canStart(self) -> tuple:
        return (1, 1)

    def announce(self):
        print(f'> {self.base.ftStr(self.sec)}', *[s.val for s in self.steps]) 
        return self.sec

    def gen(self):
        pass

    def connect(self):
        last = len(self.steps) - 1
        for n, s in enumerate(self.steps):
            if n < last:
                s.next = self.steps[n+1].val
            else:
                s.next = self.next.getFirstVal(s.val) if self.next else 1

    def run(self):
        self.gen()
        self.announce()
        self.connect()
        for s in self.steps:
            self.runStep(s)

    def preview(self):
        self.gen()
        sec = self.announce()
        self.connect()
        for s in self.steps:
            self.stepOut(s, s.sec)
            print()
        return sec

    def runStep(self, step:Step):
        beeped = False
        dt = step.sec
        self.stepOut(step, dt)
        self.base.moveNext(step.sec)
        self.base.beepStart()
        while dt > 0:
            if dt < 16 and not beeped:
                if step.next > step.val:
                    self.base.beepUp()
                elif step.next < step.val:
                    self.base.beepDown()
                beeped = True
            self.stepOut(step, dt, beeped)    
            self.base.sleep(0.2)
            dt = self.base.next - self.base.now()
        self.base.count(step)
        self.stepOut(step, step.sec, False)
        print()
    
    def getFirstVal(self, lastVal:int)-> int:
        return 1
    
    def stepOut(self, step:Step, sec:int, nx:bool=False):
        if sec < 0: return
        nstr = f'-> {step.next:d}' if nx else f'{"":8s}'
        print(f'{step.val:4d} {self.base.tStr(sec)} {nstr}', end = '\r')
        
class SeqTime(Sequence):
    def __init__(self, base:Base, mins, *args):
        super().__init__(base)
        self.steps.clear()
        # $1 val int
        # $2 min float
        mins = float(mins)
        rx = re.compile(r'^(\d+)(?::(\d*(?:\.\d+)?))?$')
        lastv = None
        ts = []
        vs = []
        for n in args:
            m = rx.match(n)
            if m:
                cval, cmin = m.groups()
                val = self.sval(cval)
                min = (float(cmin) if cmin and cmin != '.' else mins) * self.base.fdur
                sec = int(min * 60)
                if lastv == val:
                    ts[-1] += min
                else:
                    ts.append(min)
                    vs.append(val)
                lastv = val
        ts = self.mml(ts)
        ts = [int(t * 60) for t in ts]
        self.sec = sum(ts)
        self.steps = [Step(v, s) for v, s in zip(vs, ts)]

    def canStart(self) -> tuple:
        if self.steps:
            val = self.steps[0].val
            return (val, val)
        return super().canStart()
    
    def getFirstVal(self, lastVal:int)-> int:
        if self.steps:
            return self.steps[0].val
        return super().getFirstVal(lastVal)

class SeqRand(Sequence):
    def __init__(self, base:Base, maxv, dur, num=0, minv=0, ffak=None, fav=None):
        super().__init__(base)
        minv = self.sval(minv)
        maxv = max(minv + 1, self.sval(maxv))
        fav = maxv if fav is None else self.sval(fav)
        num = max(5, int(num))
        vals = list(range(maxv + 1))
        self.tfaks = [ 1 for _ in vals]
        if ffak:
            ffak = max(0.2, float(ffak))
            mxd = max(maxv - fav, fav - minv)
            if ffak < 1:
                lim = lambda v : min(1, v)
            else:
                lim = lambda v : max(1, v)
            fst = (ffak - 1) / mxd
            self.tfaks = [ lim(ffak - abs(fav - v) * fst) for v in vals]

        self.vals = vals[minv:]
        self.set = set(self.vals)
        self.vol = len(self.vals)
        self.dur = float(dur) * self.base.fdur
        self.sec = int(self.dur * 60)
        self.num = int(num)
        self.maxv = maxv
        self.minv = minv
        self.fav = fav
        self.xav = max(1, num / (maxv + 1 - minv))
        self.iav = int(self.xav)
        self.firstVal = random.randint(1, 2)
        if fav == maxv:
            self.ok = lambda a: fav in a
        else:
            self.ok = lambda a: fav in a and maxv in a

    def follows(self, v1, v2):
        return v1 != v2 and abs(v1 - v2) < 3

    def nval(self, val, minv):
        tmin = max(minv, val - 2)
        tmax = min(self.maxv, val + 2) + 1
        sel = [v for v in range(tmin, tmax) if v != val]
        return random.choice(sel)

    def canStart(self) -> tuple:
        return (self.minv, self.maxv)

    def getFirstVal(self, lastVal:int)-> int:
        self.firstVal = self.nval(lastVal, min(self.minv, max(0, lastVal -1)))
        return self.firstVal

    def rndList(self, val):
        v = val
        l = [v]
        while len(l) < self.num:
            if v < self.minv:
                v += random.choice([1, 2])
            else:
                v = self.nval(v, self.minv)
            l.append(v)
        return l

    def gen(self):
        lastv = 1
        if self.next:
            vmin, vmax = self.next.canStart()
            if vmin != vmax:
                lastv = random.randint(vmin, min(vmax + 2, self.maxv))
            else:
                lastv = self.nval(vmin, self.minv)
  
        res = []
        nfd = 0
        lvol = 0
        while True:
            sw = False
            l1 = self.rndList(self.firstVal)
            l2 = self.rndList(lastv)
            l2.reverse()
            src = l1
            for p in range(1, self.num):
                if (not sw) and self.follows(l1[p - 1], l2[p]):
                    sw = True
                    src = l2
                l1[p] = src[p]

            if sw and self.ok(l1):
                nfd += 1
                vol = len(set(l1).intersection(self.vals))
                if vol > lvol:
                    res = l1.copy()
                    if vol == self.vol or nfd > 2: break
                    lvol = vol
        
        
        ts = [random.uniform(1, 2) for _ in range(self.num)]
        fk =  max(1.0, self.xav / res.count(self.fav))
        for n, v in enumerate(res):
            ts[n] *= self.tfaks[v] * (fk if v == self.fav else 1)

        # normalize minutes
        fk = self.dur / sum(ts)
        ts = self.mml([t * fk for t in ts])
        # seconds
        ts = [int(t * 60) for t in ts]
        ts[ts.index(max(ts))] += self.sec - sum(ts)
        self.steps = [ Step(*v) for v in zip(res, ts)]

    def announce(self):
        print(f'> {self.base.ftStr(self.sec)} rnd {self.minv} .. {self.maxv}')
        return self.sec

class Runtime(Base):
    def __init__(self):
        super().__init__()
        self.pLoop = None
        self.back = None
        self.seqs = list()
        self.preview = False
        self.info = False
        self.lo = False
        self.fs = 0
        self.mins = 1.0
        self.pStart = 0

    def addF(self, fp):
        self.fs += 1
        with open(fp, 'r') as fh:
            for line in fh:
                if not (line.startswith('#') or re.match(r'^\s*$', line)): 
                    self.add(line.split())
        self.fs -= 1

    def add(self, args):
        opts, args = getopt(args, 'SPIB:Llrt:s:d:')

        for o, v in opts:
            # shift up values
            if (o == '-s'):
                self.up = int(v)
            # duration factor
            elif (o == '-d'):
                self.fdur = float(v)

        if (args and isfile(args[0])):
            self.addF(args[0])
            args.clear()

        for o, v in opts:
            # stats only
            if (o == '-S'):
                self.dumpStats()
                exit()
            # preview only
            elif (o == '-P'):
                self.preview = True
            # info only
            elif (o == '-I'):
                self.info = True
            # loop only
            elif (o == '-L'):
                self.lo = True
            # backward loop
            elif (o == '-B'):
                self.back = int(v)
            # loop announcement
            elif (o == '-l'):
                if self.pLoop is None and self.fs < 2:
                    self.pLoop = len(self.seqs)
            elif (o == '-r'):
                self.seqs.append(SeqRand(self, *args))
                args.clear()
            elif (o == '-t'):
                self.mins = float(v)

        if args:
            self.seqs.append(SeqTime(self, self.mins, *args))

    def connect(self) -> bool:
        if not self.seqs:
            return False
        last = len(self.seqs) - 1
        if self.back:
            self.pStart = max(0, len(self.seqs) - self.back)
        elif self.pLoop is None:
            self.pLoop = last
        for n, seq in enumerate(self.seqs):
            if n < last:
                seq.setNext(self.seqs[n+1])
            else:
                seq.setNext(self.seqs[self.pLoop])
        return True
    
    def run(self):
        self.add(argv[1:])
        if not self.connect():
            return
        rangePre = [] if self.lo else list(range(self.pStart,self.pLoop))
        if self.pStart > self.pLoop:
            rangePre = list(range(self.pStart, len(self.seqs)))
        if self.preview:
            for p in rangePre:
                self.seqs[p].preview()
            for _ in range(2):
                for seq in self.seqs[self.pLoop:]:
                    seq.preview()
        elif self.info:
            secp = 0
            secl = 0
            if rangePre:
                print('pre:')
                for p in rangePre:
                    secp += self.seqs[p].announce()
                print('=', self.ftStr(secp))
            print('loop:')
            for seq in self.seqs[self.pLoop:]:
                secl += seq.announce()
            print('=', self.ftStr(secl))
            if rangePre:
                print('total:')
                print('=', self.ftStr(secp + secl))
        else:
            for p in rangePre:
                self.seqs[p].run()
            while True:
                for seq in self.seqs[self.pLoop:]:
                    seq.run()

if __name__ == '__main__':
    rt = Runtime()
    rt.run()
