from fountain import Fountain, Drop

def d(s, m, a, v=True): return Drop(s, m, a, "proof", v)

f = Fountain(cap_per_subject=1000)
assert f.add(d("human1", "physical", 100))          # physical entry
assert f.add(d("agent1", "digital", 100))           # digital entry
assert f.add(d("mind1", "mental", 100))             # mental entry
assert not f.add(d("ghost", "digital", 50, v=False))  # unverified rejected
assert not f.add(d("x", "nowhere", 10))             # unknown medium rejected
assert not f.add(d("human1", "physical", 950))      # cap enforced
# diminishing returns: 4x amount -> 2x weight
g = Fountain(); g.add(d("a", "digital", 100)); g.add(d("b", "digital", 400))
assert abs(g.weight("b") / g.weight("a") - 2.0) < 1e-9
# quadratic matching: two small > one large of same total
h = Fountain()
h.add(d("big", "digital", 100))
h.add(d("s1", "digital", 25)); h.add(d("s1", "mental", 25))
h.add(d("s2", "physical", 25)); h.add(d("s2", "digital", 25))
m = h.matching(300)
assert m["s1"] + m["s2"] > m["big"]
# surplus: reserve withheld, shares sum to distributable
shares = f.surplus_share(1000)
assert abs(sum(shares.values()) - 950) < 1e-9
# fact hash stable, no personal data needed
assert d("a", "digital", 1).fact_hash() == d("a", "digital", 1).fact_hash()
print("8/8")
