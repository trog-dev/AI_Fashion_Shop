import torch
from pathlib import Path
from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig
from peft import PeftModel
from common import BASE,ADAPTER,messages
class LocalModel:
    def __init__(self,adapter=True,adapter_path=None):
        adapter_path=Path(adapter_path) if adapter_path is not None else ADAPTER
        if not BASE.exists():raise RuntimeError("Chưa tải model nền.")
        if adapter and not (adapter_path/"adapter_config.json").exists():raise RuntimeError("Chưa huấn luyện adapter.")
        gpu=torch.cuda.is_available()
        kwargs={"local_files_only":True}
        if gpu:kwargs.update(quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_compute_dtype=torch.float16),device_map={"":0},torch_dtype=torch.float16)
        else:kwargs.update(torch_dtype=torch.float32,device_map={"":"cpu"})
        self.tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
        self.model=AutoModelForCausalLM.from_pretrained(BASE,**kwargs)
        if adapter:self.model=PeftModel.from_pretrained(self.model,adapter_path,local_files_only=True)
        self.model.eval()
    def answer(self,question,catalog,max_new_tokens=160):
        prompt=self.tok.apply_chat_template(messages(question,catalog),tokenize=False,add_generation_prompt=True)
        inputs=self.tok(prompt,return_tensors="pt",truncation=False).to(self.model.device)
        if inputs.input_ids.shape[1]>2500:raise ValueError("Ngữ cảnh quá dài")
        with torch.inference_mode():
            output=self.model.generate(**inputs,max_new_tokens=max_new_tokens,do_sample=False,pad_token_id=self.tok.eos_token_id)
        return self.tok.decode(output[0,inputs.input_ids.shape[1]:],skip_special_tokens=True).strip()
