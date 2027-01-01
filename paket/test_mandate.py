from mandate import Mandate, Tx, check, fact_hash
import time
NOW=int(time.time())
M=Mandate("mus4v3rs3.qchein","bounty-pocket",100_00,1000_00,
  frozenset({"archive.qchein","machine.qchein"}),frozenset({"pay"}),
  frozenset({"ton-testnet"}),NOW+86400)
def tx(**k): return Tx(**{"amount":50_00,"recipient":"archive.qchein","contract":"pay","network":"ton-testnet","nonce":1,**k})
tests=[
 ("inside mandate ok", check(M,tx(),NOW)[0]),
 ("over per-tx denied", not check(M,tx(amount=101_00),NOW)[0]),
 ("stranger recipient denied", not check(M,tx(recipient="evil.qchein"),NOW)[0]),
 ("wrong network denied", not check(M,tx(network="mainnet"),NOW)[0]),
 ("expired denied", not check(M,tx(),NOW+90000)[0]),
 ("total cap denied", not check(Mandate(**{**M.__dict__,"spent":990_00}),tx(),NOW)[0]),
 ("revoked denied", not check(Mandate(**{**M.__dict__,"revoked":True}),tx(),NOW)[0]),
]
try:
    M.child(max_per_tx=200_00); tests.append(("child widening blocked",False))
except AssertionError: tests.append(("child widening blocked",True))
c=M.child(max_per_tx=10_00,recipients=frozenset({"archive.qchein"}))
tests.append(("child narrowing ok", check(c,tx(amount=5_00),NOW)[0] and not check(c,tx(amount=50_00),NOW)[0]))
tests.append(("fact hash stable 64hex", len(fact_hash(M,tx()))==64 and fact_hash(M,tx())==fact_hash(M,tx())))
for n,ok in tests: print(("PASS " if ok else "FAIL ")+n)
print(f"{sum(ok for _,ok in tests)}/{len(tests)}")
