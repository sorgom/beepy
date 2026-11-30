#from math import 


def avrg(vals:list) -> float:
    return sum(vals) / len(vals) if vals else None


class MinLevel():
    def __init__(self, lv:float):
        self.lv = lv

    def fl(self, vals):
        if not vals: return []
        a = sum(vals) / len(vals) 
        if a <= self.lv: return [a for _ in vals]
        udr = [max(0, self.lv - v) for v in vals]
        if udr.count(0) == len(vals): return vals
        ovr = [max(0, v - self.lv) for v in vals]
        crd = sum(ovr)
        rem = crd - sum(udr)
        fkt = rem / crd
        return [self.lv if u else self.lv + fkt * o for o, u in zip(ovr, udr)]

if __name__ == '__main__':

    import random
    random.seed()

    def rpr(*vs):
        print(*[f'{v:0.1f}'for v in vs])    

    ts = [random.uniform(1.0, 10.0) for _ in range(10)]
    rpr(*ts)
    print(avrg(ts))
    pos = ts.index(max(*ts))
    print('pos', pos)

    ml = MinLevel(5.0)
    res = ml.fl(ts)
    rpr(*res)
    print(sum(res) - sum(ts))

    # exit()
    import matplotlib.pyplot as plt
    x = range(len(ts))
    plt.plot(x, ts, label='ts')
    plt.plot(x, res, label='res')
    plt.legend()
    plt.show()