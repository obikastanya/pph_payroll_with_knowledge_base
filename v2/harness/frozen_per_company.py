import json, multiprocessing as mp
from v2.harness import chain, rescore
def _init():
    rescore._use_old_view()
if __name__ == "__main__":
    rescore._use_old_view()
    src = rescore.MEASURED / "chains"
    items = [(cid, cond, src, 0, chain.HR_DAYS) for cid in ["SANSAN","CENTEX","TAEKWANG","AVCO","WIKA"] for cond in ("base", "code")]
    out = {}
    with mp.Pool(10, initializer=_init) as p:
        for r in p.imap_unordered(rescore._cond_task, items):
            s = rescore._summ(r["rows"])
            out[f'{r["chain"]}|{r["condition"]}'] = [s["payslips"], round(s["at_payroll"], 4), s["at_payroll_wrong"], round(s["at_end"], 4)]
            print(r["chain"], r["condition"], out[f'{r["chain"]}|{r["condition"]}'], flush=True)
    (rescore.OUT / "frozen_per_company.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
