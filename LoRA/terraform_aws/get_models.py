import os
import json
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import hf_hub_download, list_repo_files
from dotenv import load_dotenv


load_dotenv()
my_token = os.getenv("HF_TOKEN")

def get_model(repo_id, local_dir):
    filenames = list_repo_files(repo_id)
    for filename in filenames:
        print(f"Checking filename: {filename}")
        print(hf_hub_download(repo_id = repo_id, \
                            local_dir = local_dir, \
                            token = my_token,
                            filename=f"{filename}"))

if __name__ == '__main__':
    config = {
        "repo_id": "Qwen/Qwen2.5-Coder-0.5B-Instruct",
        "local_dir" : f"models/Qwen2.5-Coder-0.5B-Instruct"
    }
    get_model(repo_id = config['repo_id'], \
              local_dir = config['local_dir'])