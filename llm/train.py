import argparse, json
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig, Trainer, TrainingArguments
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from datasets import Dataset
from common import BASE, ADAPTER, ROOT, messages, read_rows
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--epochs",type=int,default=2)
    parser.add_argument("--max-length",type=int,default=384)
    parser.add_argument("--output",default=str(ADAPTER))
    parser.add_argument("--max-steps",type=int,default=-1)
    args=parser.parse_args()
    if not torch.cuda.is_available():raise SystemExit("Không nhận CUDA. Kiểm tra driver, cài đúng PyTorch CUDA và chạy nvidia-smi.")
    print("GPU:",torch.cuda.get_device_name(0),torch.cuda.get_device_properties(0).total_memory/1024**3,"GiB")
    if not BASE.exists():raise SystemExit("Chạy download_model.py trước.")
    tokenizer=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    tokenizer.pad_token=tokenizer.eos_token
    model=AutoModelForCausalLM.from_pretrained(BASE,local_files_only=True,quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16),device_map={"":0},torch_dtype=torch.float16)
    model.config.use_cache=False
    model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=True)
    model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0.05,target_modules=["q_proj","v_proj"],task_type="CAUSAL_LM"))
    model.print_trainable_parameters()
    def encode(row):
        prompt=tokenizer.apply_chat_template(messages(row["question"],row["catalog"]),tokenize=True,add_generation_prompt=True)
        full=tokenizer.apply_chat_template(messages(row["question"],row["catalog"],row["answer"]),tokenize=True,add_generation_prompt=False)
        if full[:len(prompt)]!=prompt: raise ValueError("Chat template prefix mismatch")
        if len(full)>args.max_length: raise ValueError("Row exceeds max length; shorten record or increase --max-length")
        return dict(input_ids=full,attention_mask=[1]*len(full),labels=[-100]*len(prompt)+full[len(prompt):])
    train=Dataset.from_list([encode(r) for r in read_rows(ROOT/"datasets/train.jsonl")])
    valid=Dataset.from_list([encode(r) for r in read_rows(ROOT/"datasets/validation.jsonl")])
    def collate(batch):
        n=max(len(x["input_ids"]) for x in batch)
        return {key:torch.tensor([x[key]+[pad]*(n-len(x[key])) for x in batch]) for key,pad in [("input_ids",tokenizer.pad_token_id),("attention_mask",0),("labels",-100)]}
    config=TrainingArguments(output_dir=args.output,per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=8,gradient_checkpointing=True,num_train_epochs=args.epochs,max_steps=args.max_steps,learning_rate=1e-4,fp16=True,optim="paged_adamw_8bit",logging_steps=2,eval_strategy="epoch",save_strategy="epoch",save_total_limit=1,report_to=[],seed=42)
    trainer=Trainer(model=model,args=config,train_dataset=train,eval_dataset=valid,data_collator=collate)
    trainer.train()
    metrics=trainer.evaluate()
    trainer.save_model(args.output);tokenizer.save_pretrained(args.output)
    from pathlib import Path
    (Path(args.output)/"training_metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print("Adapter saved:",args.output,metrics)
if __name__=="__main__":main()
