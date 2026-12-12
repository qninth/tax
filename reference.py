"""个人所得税参考实现（测试用权威口径），2026年12月版。"""
from dataclasses import dataclass

RATE_ANNUAL = [(36000, 0.03, 0), (144000, 0.10, 2520), (300000, 0.20, 16920),
               (420000, 0.25, 31920), (660000, 0.30, 52920), (960000, 0.35, 85920),
               (float("inf"), 0.45, 181920)]
RATE_MONTHLY = [(3000, 0.03, 0), (12000, 0.10, 210), (25000, 0.20, 1410),
                (35000, 0.25, 2660), (55000, 0.30, 4410), (80000, 0.35, 7160),
                (float("inf"), 0.45, 15160)]

BASIC = 60000.0
CHILD = 2000.0
INFANT = 2000.0
CONT_EDU = 400.0
CERT = 3600.0
MORTGAGE = 1000.0
RENT = (1500.0, 1100.0, 800.0)
ELDER_SINGLE = 3000.0
ELDER_SHARED_MAX = 1500.0
MED_THRESHOLD = 15000.0
MED_CAP = 80000.0
PENSION_CAP = 12000.0
HEALTH_CAP = 2400.0
DEFERRED_RATE = 0.06
DEFERRED_MONTHLY = 1000.0
DONATION_RATE = 0.30
SPECIAL_KEYS = {"child_edu", "infant_care", "continue_edu", "cert", "mortgage", "rent", "elder", "medical"}


def _bracket(v, table):
    if v <= 0:
        return 0.0, 0.0
    for cap, rate, quick in table:
        if v <= cap:
            return rate, quick
    return table[-1][1], table[-1][2]


def tax_from_taxable(t, table=RATE_ANNUAL):
    if t <= 0:
        return 0.0
    rate, quick = _bracket(t, table)
    return round(t * rate - quick, 2)


def income_amounts(wage=0.0, labor=0.0, author=0.0, royalty=0.0):
    la, aa, ra = labor * 0.8, author * 0.8 * 0.7, royalty * 0.8
    return {"wage": float(wage), "labor": round(la, 2), "author": round(aa, 2),
            "royalty": round(ra, 2), "total": round(float(wage) + la + aa + ra, 2)}


@dataclass
class Item:
    key: str
    label: str
    amount: float
    note: str = ""


@dataclass
class Params:
    wage: float = 0.0
    labor: float = 0.0
    author: float = 0.0
    royalty: float = 0.0
    bonus: float = 0.0
    insurance: float = 0.0
    annuity: float = 0.0
    commercial_health: float = 0.0
    deferred_pension: float = 0.0
    personal_pension: float = 0.0
    other_deduction: float = 0.0
    donation: float = 0.0
    donation_full: bool = False
    tax_relief: float = 0.0
    prepaid: float = 0.0
    children: int = 0
    child_share: float = 1.0
    infants: int = 0
    infant_share: float = 1.0
    continue_edu_months: int = 0
    cert: bool = False
    housing: str = "none"
    mortgage_months: int = 0
    rent_tier: int = 0
    rent_months: int = 0
    elder_single: bool = True
    elder_months: int = 0
    elder_share_monthly: float = 1500.0
    medical_self_paid: float = 0.0


def special_items(p):
    items = []
    if p.children > 0:
        amt = p.children * CHILD * 12 * p.child_share
        items.append(Item("child_edu", "子女教育（%d人·本人%.0f%%）" % (p.children, p.child_share * 100), round(amt, 2), "每个子女每月2000元"))
    if p.infants > 0:
        amt = p.infants * INFANT * 12 * p.infant_share
        items.append(Item("infant_care", "3岁以下婴幼儿照护（%d人·本人%.0f%%）" % (p.infants, p.infant_share * 100), round(amt, 2), "每个婴幼儿每月2000元"))
    months = max(0, min(int(p.continue_edu_months), 48))
    if months > 0:
        items.append(Item("continue_edu", "学历（学位）继续教育（%d个月）" % months, round(months * CONT_EDU, 2), "每月400元，最长48个月"))
    if p.cert:
        items.append(Item("cert", "职业资格继续教育（取得证书当年）", CERT, "定额3600元"))
    if p.housing == "mortgage":
        m = max(0, min(int(p.mortgage_months), 240))
        if m > 0:
            items.append(Item("mortgage", "住房贷款利息（%d个月）" % m, round(m * MORTGAGE, 2), "每月1000元，最长240个月"))
    elif p.housing == "rent":
        m = max(0, min(int(p.rent_months), 12))
        tier = RENT[max(0, min(int(p.rent_tier), 2))]
        if m > 0:
            items.append(Item("rent", "住房租金（%d个月·%d元/月档）" % (m, int(tier)), round(m * tier, 2), "省会/计划单列市1500，人口>100万1100，其余800"))
    if p.elder_months > 0:
        m = max(0, min(int(p.elder_months), 12))
        if p.elder_single:
            amt = m * ELDER_SINGLE
            label = "赡养老人（独生子女·%d个月）" % m
        else:
            per = max(0.0, min(float(p.elder_share_monthly), ELDER_SHARED_MAX))
            amt = m * per
            label = "赡养老人（非独生·分摊%d元/月·%d个月）" % (int(per), m)
        items.append(Item("elder", label, round(amt, 2), "独生3000元/月；非独生分摊每人<=1500元/月"))
    if p.medical_self_paid > 0:
        amt = max(0.0, min(p.medical_self_paid - MED_THRESHOLD, MED_CAP))
        items.append(Item("medical", "大病医疗（汇算时据实扣除）", round(amt, 2), "医保目录内自付超15000元的部分，限额80000元"))
    return items


def other_items(p):
    items = []
    if p.insurance > 0:
        items.append(Item("insurance", "三险一金（个人缴纳）", round(p.insurance, 2), "基本养老+基本医疗+失业+住房公积金"))
    if p.annuity > 0:
        items.append(Item("annuity", "企业年金/职业年金（个人缴费）", round(p.annuity, 2), "不超过本人缴费工资计税基数4%的部分可扣"))
    if p.commercial_health > 0:
        items.append(Item("commercial_health", "商业健康保险", round(min(p.commercial_health, HEALTH_CAP), 2), "限额2400元/年"))
    if p.deferred_pension > 0:
        cap = min(DEFERRED_RATE * max(p.wage, 0.0), DEFERRED_MONTHLY * 12)
        items.append(Item("deferred_pension", "税延养老保险", round(min(p.deferred_pension, cap), 2), "工资6%与1000元/月孰低"))
    if p.personal_pension > 0:
        items.append(Item("personal_pension", "个人养老金", round(min(p.personal_pension, PENSION_CAP), 2), "限额12000元/年"))
    if p.other_deduction > 0:
        items.append(Item("other", "其他依法确定的扣除", round(p.other_deduction, 2), ""))
    return items


def compute(p, disabled=None):
    disabled = disabled or set()
    inc = income_amounts(p.wage, p.labor, p.author, p.royalty)
    items = [i for i in (special_items(p) + other_items(p)) if i.key not in disabled]
    special_sum = sum(i.amount for i in items if i.key in SPECIAL_KEYS)
    other_sum = sum(i.amount for i in items if i.key not in SPECIAL_KEYS)

    base = inc["total"] - BASIC - special_sum - other_sum
    if base < 0:
        base = 0.0
    donation_allowed = 0.0
    if p.donation > 0:
        donation_allowed = p.donation if p.donation_full else min(p.donation, round(base * DONATION_RATE, 2))
    taxable = max(0.0, round(base - donation_allowed, 2))

    rate, quick = _bracket(taxable, RATE_ANNUAL)
    tax_resident = max(0.0, round(tax_from_taxable(taxable) - max(p.tax_relief, 0.0), 2))

    bonus = max(p.bonus, 0.0)
    bonus_sep_tax = 0.0
    if bonus > 0:
        b_rate, b_quick = _bracket(bonus / 12.0, RATE_MONTHLY)
        bonus_sep_tax = max(0.0, round(bonus * b_rate - b_quick, 2))
        bonus_bracket = {"split": round(bonus / 12.0, 2), "rate": b_rate, "quick": b_quick}
    else:
        bonus_bracket = {"split": 0.0, "rate": 0.0, "quick": 0.0}

    merged_taxable = taxable + bonus
    merged_rate, merged_quick = _bracket(merged_taxable, RATE_ANNUAL)
    merged_tax = max(0.0, round(tax_from_taxable(merged_taxable) - max(p.tax_relief, 0.0), 2))

    total_separate = round(tax_resident + bonus_sep_tax, 2)
    best = "separate" if total_separate <= merged_tax else "merged"
    best_total = min(total_separate, merged_tax)
    diff = round(abs(total_separate - merged_tax), 2)

    settle = round(best_total - max(p.prepaid, 0.0), 2)
    need_settle_check = bool(settle > 400.0 and inc["total"] > 120000.0)
    gross_all = inc["total"] + bonus

    return {
        "income": inc,
        "items": [{"key": i.key, "label": i.label, "amount": i.amount, "note": i.note} for i in items],
        "special_sum": round(special_sum, 2),
        "other_sum": round(other_sum, 2),
        "basic_deduction": BASIC,
        "donation_allowed": round(donation_allowed, 2),
        "taxable": round(taxable, 2),
        "rate": rate,
        "quick": quick,
        "tax_resident": tax_resident,
        "bonus": round(bonus, 2),
        "bonus_bracket": bonus_bracket,
        "bonus_separate_tax": round(bonus_sep_tax, 2),
        "merged_taxable": round(merged_taxable, 2),
        "merged_rate": merged_rate,
        "merged_quick": merged_quick,
        "merged_tax": round(merged_tax, 2),
        "total_separate": total_separate,
        "total_merged": merged_tax,
        "best": best,
        "best_total": round(best_total, 2),
        "diff": diff,
        "net_income": round(gross_all - best_total, 2),
        "effective_rate": round(best_total / gross_all, 6) if gross_all > 0 else 0.0,
        "prepaid": round(max(p.prepaid, 0.0), 2),
        "settle": settle,
        "need_settle_check": need_settle_check,
    }


def item_savings(p):
    base = compute(p)
    out = []
    for it in base["items"]:
        without = compute(p, disabled={it["key"]})
        out.append(dict(it, saved=round(without["best_total"] - base["best_total"], 2),
                        marginal_rate=_bracket(base["taxable"], RATE_ANNUAL)[0]))
    out.sort(key=lambda x: -x["saved"])
    return out


FIXED_CASES = [
    ("A 工资12万+三险一金1.2万+子女教育1人", dict(wage=120000, insurance=12000, children=1),
     {"taxable": 24000.0, "tax_resident": 720.0}),
    ("B 工资30万+三险一金3万+子女教育1人+奖金10万",
     dict(wage=300000, insurance=30000, children=1, bonus=100000),
     {"taxable": 186000.0, "tax_resident": 20280.0, "bonus_separate_tax": 9790.0,
      "total_separate": 30070.0, "total_merged": 40280.0, "diff": 10210.0}),
    ("C 奖金临界点36000", dict(wage=200000, bonus=36000), {"bonus_separate_tax": 1080.0}),
    ("D 奖金临界点36001", dict(wage=200000, bonus=36001), {"bonus_separate_tax": 3390.1}),
    ("E 低收入+奖金并入更省", dict(wage=60000, bonus=50000),
     {"tax_resident": 0.0, "bonus_separate_tax": 4790.0, "total_merged": 2480.0, "best": "merged"}),
    ("F 劳务10万+稿酬10万+特许权5万", dict(labor=100000, author=100000, royalty=50000),
     {"income.total": 176000.0}),
    ("G 大病医疗自付3万", dict(wage=200000, medical_self_paid=30000), {"special_sum": 15000.0}),
    ("H 大病医疗自付10万封顶8万", dict(wage=200000, medical_self_paid=100000), {"special_sum": 80000.0}),
    ("I 个人养老金2万封顶1.2万", dict(wage=200000, personal_pension=20000), {"other_sum": 12000.0}),
]


if __name__ == "__main__":
    ok = True
    for desc, kw, expected in FIXED_CASES:
        res = compute(Params(**kw))
        for key, want in expected.items():
            got = res["income"]["total"] if key == "income.total" else res[key]
            if isinstance(want, str):
                good = got == want
            else:
                good = abs(float(got) - float(want)) <= 0.01
            if not good:
                ok = False
                print("FAIL %s -> %s got=%s want=%s" % (desc, key, got, want))
    print("ALL FIXED CASES PASS" if ok else "FAILURES ABOVE")
