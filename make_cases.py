"""生成交叉校验用例：用 reference.py 算期望值，供 test_core.js 校验 index.html 里的 JS 核心。"""
import json, random
import reference as R

random.seed(20261212)

fixed = [
    dict(wage=120000, insurance=12000, children=1),
    dict(wage=300000, insurance=30000, children=1, bonus=100000),
    dict(wage=200000, bonus=36000),
    dict(wage=200000, bonus=36001),
    dict(wage=60000, bonus=50000),
    dict(labor=100000, author=100000, royalty=50000),
    dict(wage=200000, medical_self_paid=30000),
    dict(wage=200000, medical_self_paid=100000),
    dict(wage=200000, personal_pension=20000),
    dict(wage=0, bonus=0),
    dict(wage=60000),
    dict(wage=960000 + 60000, insurance=0, bonus=0),
    dict(wage=500000, bonus=960000, children=2, infants=1, elder_months=12, housing="mortgage", mortgage_months=240),
    dict(wage=150000, housing="rent", rent_tier=0, rent_months=12, continue_edu_months=48, cert=True),
    dict(wage=150000, housing="rent", rent_tier=2, rent_months=6),
    dict(wage=500000, donation=50000),
    dict(wage=500000, donation=500000, donation_full=True),
    dict(wage=300000, deferred_pension=50000, commercial_health=5000, annuity=10000),
    dict(wage=400000, tax_relief=2000, prepaid=50000, bonus=80000),
    dict(wage=1000000, bonus=500000, elder_single=False, elder_share_monthly=1200, elder_months=12),
]

def rand_case():
    d = dict(
        wage=random.choice([0, 50000, 120000, 300000, 600000, 1200000]) + random.randint(0, 40000),
        bonus=random.choice([0, 0, 36000, 36001, 144000, 300000, 660000, 200000, 50000]),
        labor=random.choice([0, 0, 20000, 80000]),
        author=random.choice([0, 0, 30000, 100000]),
        royalty=random.choice([0, 0, 10000, 50000]),
        insurance=random.randint(0, 80000),
        children=random.randint(0, 3),
        child_share=random.choice([1.0, 0.5]),
        infants=random.randint(0, 2),
        infant_share=random.choice([1.0, 0.5]),
        continue_edu_months=random.choice([0, 12, 48, 60]),
        cert=random.choice([False, True]),
        housing=random.choice(["none", "mortgage", "rent"]),
        mortgage_months=random.choice([0, 12, 240, 300]),
        rent_tier=random.randint(0, 2),
        rent_months=random.randint(0, 12),
        elder_single=random.choice([True, False]),
        elder_months=random.randint(0, 12),
        elder_share_monthly=random.choice([0, 800, 1500, 2000]),
        medical_self_paid=random.choice([0, 10000, 15000, 20000, 120000]),
        annuity=random.randint(0, 20000),
        commercial_health=random.choice([0, 1200, 2400, 4000]),
        deferred_pension=random.choice([0, 6000, 12000, 20000]),
        personal_pension=random.choice([0, 6000, 12000, 20000]),
        other_deduction=random.randint(0, 5000),
        donation=random.choice([0, 0, 1000, 20000, 100000]),
        donation_full=random.choice([False, False, True]),
        tax_relief=random.choice([0, 0, 1200]),
        prepaid=random.choice([0, 0, 10000, 60000]),
    )
    return d

cases = []
for kw in fixed:
    cases.append(kw)
for _ in range(160):
    cases.append(rand_case())

out = []
for kw in cases:
    p = R.Params(**kw)
    res = R.compute(p)
    sav = R.item_savings(p)
    out.append({
        "params": kw,
        "expected": {k: res[k] for k in
                     ["special_sum", "other_sum", "donation_allowed", "taxable", "rate", "quick",
                      "tax_resident", "bonus_separate_tax", "total_separate", "total_merged",
                      "best", "best_total", "diff", "net_income", "settle"]} | {"income_total": res["income"]["total"]},
        "savings": {s["key"]: s["saved"] for s in sav},
    })

json.dump(out, open("cases.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cases:", len(out))
