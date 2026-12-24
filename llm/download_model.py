from huggingface_hub import snapshot_download
from common import BASE
if __name__=="__main__":
    snapshot_download(repo_id="Qwen/Qwen2.5-1.5B-Instruct",local_dir=str(BASE),allow_patterns=["*.json","*.safetensors","*.txt","*.md","LICENSE","*.jinja"])
    print("Đã tải trọng số nền; sau bước này có thể train offline.")
