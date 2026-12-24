"""Generate side-by-side held-out examples; human review is required."""
import gc,json,torch
from common import ROOT,read_rows
from inference import LocalModel
def main():
    rows=read_rows(ROOT/"datasets/validation.jsonl")
    for mode in ("base","adapter"):
        model=LocalModel(adapter=mode=="adapter")
        for r in rows:r[mode+"_answer"]=model.answer(r["question"],r["catalog"])
        del model;gc.collect()
        if torch.cuda.is_available():torch.cuda.empty_cache()
    path=ROOT/"evaluation.jsonl"
    path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    print("Review",path,"for factual correctness and style; no scores fabricated.")
if __name__=="__main__":main()
