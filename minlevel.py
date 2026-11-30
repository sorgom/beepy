#from math import 



class MinLevel():
    def __init__(self, lv:float):
        self.lv = lv

    def fl(self, vals):
        if not vals: return []
        # all values ge level
        if min(vals) >= self.lv: return vals
        # average less than level
        a = sum(vals) / len(vals) 
        if a <= self.lv: return [a for _ in vals]
        # adjust
        udr = [max(0, self.lv - v) for v in vals]
        ovr = [max(0, v - self.lv) for v in vals]
        crd = sum(ovr)
        fkt = (crd - sum(udr)) / crd
        return [self.lv if u else self.lv + fkt * o for o, u in zip(ovr, udr)]

if __name__ == '__main__':

    import random
    from sys import argv
    random.seed()

    def rpr(*vs):
        print(*[f'{v:0.1f}'for v in vs])    

    nv = 10
    minv = 1.0
    maxv = 10.0
    ml = 5.0 if len(argv) < 2 else float(argv[1])

    x = range(nv)
    ts = [random.uniform(minv, maxv) for _ in x]
    rpr(*ts)

    a = sum(ts) / nv
    print('avrg', a)

    res = MinLevel(ml).fl(ts)
    rpr(*res)
    print('diff', sum(res) - sum(ts))

    try:
        import matplotlib.pyplot as plt
        from os import chdir
        from os.path import dirname
        chdir(dirname(__file__))

        pvals = lambda vs, label, color : plt.plot(x, vs, label=label, color=color, marker='o', markersize='3')

        plt.axhline(ml, label='level', color='cyan')
        pvals(ts, 'vals', '#AAA')
        plt.axhline(a, label='avrg', color='#888')
        pvals(res, 'res', 'red' if a < ml else 'green')
        plt.legend()
    #    plt.savefig('tmp.svg')
        plt.savefig('tmp.jpg', dpi=200, bbox_inches='tight')

    except Exception:
        pass