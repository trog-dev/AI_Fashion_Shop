"""QLoRA for dataset v2. Does not overwrite the existing v1 adapter."""
import argparse
import json
from pathlib import Path
from common import BASE, ROOT, messages, read_rows

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--epochs",type=float,default=1.0)
    parser.add_argument("--max-length",type=int,default=512)
    parser.add_argument("--data-dir",type=Path,default=ROOT/"datasets"/"v2")
    parser.add_argument("--output",type=Path,default=ROOT/"models"/"fashion-adapter-v2")
    parser.add_argument("--max-steps",type=int,default=-1)
    parser.add_argument("--check-data",action="store_true",help="Tokenize all splits and report lengths; no GPU/model loading")
    parser.add_argument("--skip-long",action="store_true",help="Explicitly omit oversized rows; report the number omitted")
    args=parser.parse_args()
    if not BASE.exists():raise SystemExit("Chưa có models/qwen-base. Dùng mô hình nền đã tải ở V1.")
    if not args.check_data and args.output.exists():raise SystemExit(f"Không ghi đè {args.output}. Đổi --output sang thư mục mới.")
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    tokenizer.pad_token=tokenizer.eos_token
    def encode(row):
        prompt=tokenizer.apply_chat_template(messages(row["question"],row["catalog"]),tokenize=True,add_generation_prompt=True)
        full=tokenizer.apply_chat_template(messages(row["question"],row["catalog"],row["answer"]),tokenize=True,add_generation_prompt=False)
        if full[:len(prompt)]!=prompt:raise ValueError("Chat template prefix mismatch")
        if len(full)<=len(prompt):raise ValueError("Empty assistant label")
        return dict(input_ids=full,attention_mask=[1]*len(full),labels=[-100]*len(prompt)+full[len(prompt):])
    encoded={};stats={}
    for split in ("train","validation","test"):
        rows=read_rows(args.data_dir/f"{split}.jsonl")
        samples=[encode(r) for r in rows]
        lengths=sorted(len(r["input_ids"]) for r in samples)
        over=sum(n>args.max_length for n in lengths)
        stats[split]={"examples":len(samples),"max_tokens":max(lengths,default=0),"p95_tokens":lengths[min(len(lengths)-1,int(.95*len(lengths)))] if lengths else 0,"over_limit":over}
        encoded[split]=[r for r in samples if len(r["input_ids"])<=args.max_length]
    print(json.dumps(stats,indent=2,ensure_ascii=False))
    if args.check_data:
        if any(x["over_limit"] for x in stats.values()):print("Một số mẫu vượt max-length. Có thể tăng --max-length hoặc dùng --skip-long (chỉ loại mẫu, không cắt câu trả lời).")
        return
    if not args.skip_long and any(stats[s]["over_limit"] for s in ("train","validation")):raise SystemExit("Có mẫu train/validation quá dài. Dùng --check-data để kiểm tra hoặc --skip-long có chủ đích.")
    if not encoded["train"] or not encoded["validation"]:raise SystemExit("Không còn đủ mẫu train/validation.")
    import torch
    if not torch.cuda.is_available():raise SystemExit("Không nhận CUDA; không dùng CPU để train QLoRA trong bản này.")
    from transformers import AutoModelForCausalLM,BitsAndBytesConfig,Trainer,TrainingArguments
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    from datasets import Dataset
    print("GPU:",torch.cuda.get_device_name(0),round(torch.cuda.get_device_properties(0).total_memory/1024**3,2),"GiB")
    model=AutoModelForCausalLM.from_pretrained(BASE,local_files_only=True,quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16),device_map={"":0},torch_dtype=torch.float16)
    model.config.use_cache=False
    model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=True)
    model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0.05,target_modules=["q_proj","v_proj"],task_type="CAUSAL_LM"))
    model.print_trainable_parameters()
    train=Dataset.from_list(encoded["train"])
    valid=Dataset.from_list(encoded["validation"])
    # Test is held out; only checked for lengths, never passed to Trainer.
    def collate(batch):
        n=max(len(x["input_ids"]) for x in batch)
        return {key:torch.tensor([x[key]+[pad]*(n-len(x[key])) for x in batch]) for key,pad in [("input_ids",tokenizer.pad_token_id),("attention_mask",0),("labels",-100)]}
    config=TrainingArguments(output_dir=str(args.output),per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=8,gradient_checkpointing=True,num_train_epochs=args.epochs,max_steps=args.max_steps,learning_rate=1e-4,fp16=True,optim="paged_adamw_8bit",logging_steps=5,eval_strategy="epoch",save_strategy="epoch",save_total_limit=1,report_to=[],seed=42)
    trainer=Trainer(model=model,args=config,train_dataset=train,eval_dataset=valid,data_collator=collate)
    trainer.train()
    metrics=trainer.evaluate()
    trainer.save_model(str(args.output));tokenizer.save_pretrained(args.output)
    (args.output/"training_metrics.json").write_text(json.dumps({"metrics":metrics,"data":stats,"epochs":args.epochs,"max_steps":args.max_steps,"max_length":args.max_length,"used_train":len(train),"used_validation":len(valid)},ensure_ascii=False,indent=2),encoding="utf-8")
    print("Adapter v2 saved:",args.output,metrics)
if __name__=="__main__":main()
