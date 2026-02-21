"""
SUBSTRATE v2 — Test local
Ruleaza 50 de ticks si afiseaza starea.
Foloseste ca sa verifici ca totul functioneaza inainte de deploy.

Usage: python test_ecosystem.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from substrate import Substrate
from core.physics import PHYSICS
from agents.primordials import Seed


def main():
    print("=" * 60)
    print("  SUBSTRATE v2 — Test Local")
    print("=" * 60)

    # 1. Genesis
    print("\n[1] Genesis — plantam 6 agenti primordiali...")
    eco = Substrate(physics=PHYSICS)
    eco.genesis(mode="all")
    print(f"    Agenti: {[a.name for a in eco.agents]}")

    # 2. Run 50 ticks
    print(f"\n[2] Running 50 ticks...")
    for i in range(50):
        eco.do_tick()
        if (i + 1) % 10 == 0:
            state = eco.get_state()
            e = state["ecosystem"]
            print(f"    Tick {e['tick']:>4}: "
                  f"vitality={e['vitality']:.3f}  "
                  f"coherence={e['coherence']:.4f}  "
                  f"tension={e['tension']:.4f}  "
                  f"health={e['health']}")

    # 3. Final state
    print(f"\n[3] Stare finala la tick {eco.tick}:")
    state = eco.get_state()
    e = state["ecosystem"]
    print(f"    Health:     {e['health']}")
    print(f"    Vitality:   {e['vitality']:.3f}")
    print(f"    Coherence:  {e['coherence']:.4f}")
    print(f"    Tension:    {e['tension']:.4f}")
    print(f"    Flow:       {e['flow']:.4f}")
    print(f"    Diversity:  {e['diversity']:.3f}")
    print(f"    Gini:       {e['gini']:.3f}")
    print(f"    Blooms:     {e['bloom_count']}")

    # 4. Agent status
    print(f"\n[4] Agenti:")
    for a in state["agents"]:
        print(f"    {a['name']:>15}  state={a['state']:<14}  "
              f"recovery={a['dna_recovery']:.0f}%  "
              f"vitality={a['vitality']:.2f}  "
              f"dominant={a['dominant_traits'][:2]}")

    # 5. Relationships
    print(f"\n[5] Relatii ({state['relationships']['total']} total):")
    for r in state["relationships"]["strongest"][:3]:
        t = r["tensor"]
        print(f"    {r['pair']:>35}  "
              f"mag={t['magnitude']:.3f}  "
              f"coh={t['coherence']:.4f}  "
              f"health={t['health']}")

    # 6. Events
    events = state["events"]
    blooms = [e for e in events if e.get("type") == "bloom"]
    transitions = [e for e in events if e.get("type") == "state_transition"]
    print(f"\n[6] Evenimente: {len(events)} total, "
          f"{len(blooms)} blooms, {len(transitions)} tranzitii")

    # 7. Serialization test
    print(f"\n[7] Test serializare...")
    snapshot = eco.serialize()
    eco2 = Substrate.from_snapshot(snapshot, physics=PHYSICS)
    print(f"    Restaurat: tick={eco2.tick}, agenti={len(eco2.agents)}")
    
    # Run 10 more ticks on restored
    for _ in range(10):
        eco2.do_tick()
    state2 = eco2.get_state()
    print(f"    +10 ticks: tick={eco2.tick}, "
          f"coherence={state2['ecosystem']['coherence']:.4f}")

    # 8. Verification
    print(f"\n[8] Verificare:")
    checks = {
        "Agenti activi": len(eco.agents) == 6,
        "Coerenta > 0": e['coherence'] > 0,
        "Tensiune > 0": e['tension'] > 0,
        "Serializare OK": eco2.tick == eco.tick + 10,
        "Relatii create": state['relationships']['total'] > 0,
    }
    
    all_ok = True
    for check, passed in checks.items():
        status = "OK" if passed else "FAIL"
        print(f"    [{status}] {check}")
        if not passed:
            all_ok = False

    if all_ok:
        print(f"\n{'=' * 60}")
        print(f"  TOATE TESTELE OK — Substrate v2 e gata de deploy!")
        print(f"{'=' * 60}")
    else:
        print(f"\n{'=' * 60}")
        print(f"  ATENTIE — Unele teste au esuat!")
        print(f"{'=' * 60}")
        sys.exit(1)


if __name__ == "__main__":
    main()
