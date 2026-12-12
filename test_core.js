// 交叉校验：从 index.html 抽出 CORE 区块，逐用例与 reference.py 的期望值比对
const fs = require('fs');
const html = fs.readFileSync('index.html', 'utf8');
const start = html.indexOf('// ==CORE_START==');
const end = html.indexOf('// ==CORE_END==');
if (start < 0 || end < 0) { console.error('CORE markers not found'); process.exit(2); }
const coreSrc = html.slice(start, end);
const api = new Function(coreSrc + '\nreturn {compute, itemSavings, incomeAmounts, bracket, taxFromTaxable, RATE_ANNUAL, RATE_MONTHLY};')();

const cases = JSON.parse(fs.readFileSync('cases.json', 'utf8'));
const PMAP = { child_share: 'childShare', infant_share: 'infantShare', continue_edu_months: 'continueEduMonths',
  mortgage_months: 'mortgageMonths', rent_tier: 'rentTier', rent_months: 'rentMonths',
  elder_single: 'elderSingle', elder_months: 'elderMonths', elder_share_monthly: 'elderShare',
  medical_self_paid: 'medicalSelfPaid', commercial_health: 'commercialHealth',
  deferred_pension: 'deferredPension', personal_pension: 'personalPension',
  other_deduction: 'otherDeduction', donation_full: 'donationFull', tax_relief: 'taxRelief' };
function toJs(kw) {
  const o = { elderSingle: true, childShare: 1, infantShare: 1, housing: 'none', cert: false, donationFull: false, elderShare: 1500 };
  for (const k in kw) o[PMAP[k] || k] = kw[k];
  return o;
}
const TOL = 0.05;
let fails = 0, checked = 0;

function close(a, b) { return Math.abs(a - b) <= TOL; }

cases.forEach((c, i) => {
  const params = toJs(c.params);
  const res = api.compute(params, []);
  const KEYMAP = { special_sum: 'specialSum', other_sum: 'otherSum', donation_allowed: 'donationAllowed',
    taxable: 'taxable', rate: 'rate', quick: 'quick', tax_resident: 'taxResident',
    bonus_separate_tax: 'bonusSepTax', total_separate: 'totalSeparate', total_merged: 'totalMerged',
    best: 'best', best_total: 'bestTotal', diff: 'diff', net_income: 'netIncome', settle: 'settle' };
  for (const [k, want] of Object.entries(c.expected)) {
    let got = k === 'income_total' ? res.income.total : res[KEYMAP[k] || k];
    checked++;
    if (typeof want === 'string') {
      if (got !== want) { fails++; console.log(`#${i} ${k}: got ${got} want ${want}`); }
    } else if (!close(got, want)) {
      fails++; console.log(`#${i} ${k}: got ${got} want ${want} params=${JSON.stringify(c.params)}`);
    }
  }
  // 逐项节税额
  const sav = api.itemSavings(params, []);
  const map = {}; sav.forEach(s => { map[s.key] = s.saved; });
  for (const [k, want] of Object.entries(c.savings)) {
    checked++;
    if (!close(map[k] || 0, want)) { fails++; console.log(`#${i} savings ${k}: got ${map[k]} want ${want}`); }
  }
});

// 单调性/边界自检
const t1 = api.taxFromTaxable(36000), t2 = api.taxFromTaxable(36100);
if (!(t2 > t1)) { fails++; console.log('annual bracket continuity broken'); }
const b1 = api.compute({ wage: 0, bonus: 36000 }, []).bonusSepTax;
const b2 = api.compute({ wage: 0, bonus: 36001 }, []).bonusSepTax;
if (!(Math.abs(b1 - 1080) < 0.01 && Math.abs(b2 - 3390.1) < 0.01)) {
  fails++; console.log('bonus bracket jump wrong', b1, b2);
}

console.log(`checked ${checked} assertions across ${cases.length} cases — ${fails === 0 ? 'ALL PASS' : fails + ' FAILURES'}`);
process.exit(fails === 0 ? 0 : 1);
