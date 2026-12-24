"""Compare V1 and V2 on held-out test questions. Output is for human review."""
import argparse
from collections import defaultdict
from datetime import datetime
import gc,json
from pathlib import Path
from common import ROOT,read_rows

def sample(rows,limit):
    if limit==0 or limit>=len(rows):return rows
    # Round-robin by intent to cover more use cases in quick test.
    grouped=defaultdict(list)
    for row in rows:grouped[row["intent"]].append(row)
    out=[]
    while len(out)<limit:
        for key in sorted(grouped):
            if grouped[key]:out.append(grouped[key].pop())
            if len(out)>=limit:break
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--limit",type=int,default=24,help="0 = all held-out rows")
    p.add_argument("--v2",type=Path,default=ROOT/"models"/"fashion-adapter-v2")
    p.add_argument("--include-base",action="store_true")
    args=p.parse_args()
    if args.limit<0:raise SystemExit("--limit must be >= 0")
    from inference import LocalModel
    import torch
    rows=sample(read_rows(ROOT/"datasets/v2/test.jsonl"),args.limit)
    paths=[("v1",ROOT/"models"/"fashion-adapter"),("v2",args.v2)]
    if args.include_base:paths.insert(0,("base",None))
    for label,path in paths:
        if path is not None and not (path/"adapter_config.json").is_file():raise SystemExit(f"Thiếu adapter {label}: {path}")
    for label,path in paths:
        model=LocalModel(adapter=path is not None,adapter_path=path)
        for i,row in enumerate(rows):
            row[label+"_answer"]=model.answer(row["question"],row["catalog"])
            print(f"{label}: {i+1}/{len(rows)}",flush=True)
        del model;gc.collect()
        if torch.cuda.is_available():torch.cuda.empty_cache()
    folder=ROOT/"evaluation_v2";folder.mkdir(exist_ok=True)
    output=folder/("comparison_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".jsonl")
    output.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    # Reviewer fills this manually; no artificial accuracy metric.
    review=output.with_suffix(".csv")
    import csv
    with review.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f);writer.writerow(["intent","question","expected","v1_answer","v2_answer","v1_correct_0_or_1","v2_correct_0_or_1","notes"])
        for row in rows:writer.writerow([row["intent"],row["question"],row["answer"],row["v1_answer"],row["v2_answer"],"","",""])
    print("Review:",output,review)
if __name__=="__main__":main()
