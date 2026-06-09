import requests
import time
import statistics
import json

BASE = "http://localhost:8000"
RUNS = 10

s = requests.Session()
resp = s.post(f"{BASE}/api/auth/register", json={
    "email": f"perf_test_{int(time.time())}@example.com",
    "password": "PerfTest123!"
})
if resp.status_code not in (200, 201):

    resp = s.post(f"{BASE}/api/auth/login", json={
        "email": "perf_test@example.com",
        "password": "PerfTest123!"
    })
print(f"Auth: {resp.status_code}")

def measure_generation(mode: str, model_hint: str, runs: int = RUNS):
    times = []
    for i in range(runs):

        sess = s.post(f"{BASE}/api/sessions", json={
            "topic": "Алгоритми сортування",
            "mode": mode,
            "narrative_theme": "detective",
            "narrator_personality": None,
            "difficulty": "intermediate",
            "exercise_count": 5,
        })
        if sess.status_code != 201:
            print(f"  [!] Сесія не створена: {sess.status_code} {sess.text[:100]}")
            continue
        session_id = sess.json()["session_id"]

        t0 = time.perf_counter()
        gen = s.post(f"{BASE}/api/exercises/generate", json={
            "session_id": session_id,
            "topic": "Алгоритми сортування",
            "mode": mode,
            "narrative_theme": "detective",
            "narrator_personality": None,
            "difficulty": "intermediate",
            "exercise_count": 5,
        })
        elapsed = time.perf_counter() - t0

        if gen.status_code == 200:
            times.append(elapsed)
            print(f"  [{mode}] run {i+1}/{runs}: {elapsed:.2f}s")
        else:
            print(f"  [!] Генерація не вдалась: {gen.status_code} {gen.text[:100]}")

        time.sleep(1)

    if not times:
        return None
    return {
        "p50": round(statistics.median(times), 2),
        "p75": round(sorted(times)[int(len(times) * 0.75)], 2),
        "p95": round(sorted(times)[int(len(times) * 0.95)], 2),
        "min": round(min(times), 2),
        "max": round(max(times), 2),
        "n": len(times),
    }

def measure_boss_battle(runs: int = RUNS):
    times = []
    for i in range(runs):

        sess = s.post(f"{BASE}/api/sessions", json={
            "topic": "Алгоритми сортування",
            "mode": "classic",
            "narrative_theme": "detective",
            "narrator_personality": None,
            "difficulty": "intermediate",
            "exercise_count": 5,
        })
        if sess.status_code != 201:
            continue
        session_id = sess.json()["session_id"]

        gen = s.post(f"{BASE}/api/exercises/generate", json={
            "session_id": session_id,
            "topic": "Алгоритми сортування",
            "mode": "classic",
            "narrative_theme": "detective",
            "narrator_personality": None,
            "difficulty": "intermediate",
            "exercise_count": 5,
        })
        if gen.status_code != 200:
            continue

        t0 = time.perf_counter()
        boss = s.post(f"{BASE}/api/exercises/boss-battle", params={"session_id": session_id})
        elapsed = time.perf_counter() - t0

        if boss.status_code == 200:
            times.append(elapsed)
            print(f"  [boss] run {i+1}/{runs}: {elapsed:.2f}s")
        else:
            print(f"  [!] Boss Battle: {boss.status_code} {boss.text[:100]}")

        time.sleep(1)

    if not times:
        return None
    return {
        "p50": round(statistics.median(times), 2),
        "p75": round(sorted(times)[int(len(times) * 0.75)], 2),
        "p95": round(sorted(times)[int(len(times) * 0.95)], 2),
        "min": round(min(times), 2),
        "max": round(max(times), 2),
        "n": len(times),
    }

print("\n=== Story (llama-3.3-70b-versatile) ===")
story = measure_generation("story", "llama-3.3-70b-versatile")

print("\n=== Classic (llama-3.1-8b-instant) ===")
classic = measure_generation("classic", "llama-3.1-8b-instant")

print("\n=== Flash (llama-3.1-8b-instant) ===")
flash = measure_generation("flash", "llama-3.1-8b-instant")

print("\n=== Boss Battle (llama-3.3-70b-versatile) ===")
boss = measure_boss_battle()

print("\n" + "="*60)
print(f"{'Режим':<35} {'P50':>6} {'P75':>6} {'P95':>6}")
print("-"*60)
for label, data in [
    ("Story (llama-3.3-70b-versatile)", story),
    ("Classic (llama-3.1-8b-instant)", classic),
    ("Flash (llama-3.1-8b-instant)", flash),
    ("Boss Battle (llama-3.3-70b-versatile)", boss),
]:
    if data:
        print(f"{label:<35} {data['p50']:>6.2f} {data['p75']:>6.2f} {data['p95']:>6.2f}  (n={data['n']})")
    else:
        print(f"{label:<35} {'—':>6} {'—':>6} {'—':>6}")
print("="*60)
print("(час у секундах)")
