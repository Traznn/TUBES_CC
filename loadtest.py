"""10 user bersamaan. Pakai: python loadtest.py http://localhost:8080 admin PASSWORD"""
import sys, json, time, collections, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
base, user, pw = sys.argv[1:4]
body = json.dumps({"username": user, "password": pw}).encode()
token = json.load(u.urlopen(u.Request(base + "/api/auth/login", body, {"Content-Type": "application/json"})))["token"]

def hit(_):
    t = time.time()
    try:
        r = u.urlopen(u.Request(base + "/api/books", headers={"Authorization": "Bearer " + token}), timeout=10)
        r.read()
        return time.time() - t, True, r.headers.get("X-Upstream")
    except Exception:
        return time.time() - t, False, None

start = time.time()
with ThreadPoolExecutor(10) as p:
    res = list(p.map(hit, range(1000)))
dur = time.time() - start
print(f"request: {len(res)}  gagal: {sum(not r[1] for r in res)}")
print(f"rata-rata: {sum(r[0] for r in res)/len(res)*1000:.1f} ms  throughput: {len(res)/dur:.1f} req/s")
print("distribusi:", dict(collections.Counter(r[2] for r in res)))
