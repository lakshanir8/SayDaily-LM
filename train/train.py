"""Phase 2: LoRA fine-tune of Qwen2.5-1.5B-Instruct on dataset/train.jsonl (+ val.jsonl). Free GPU: Colab/Kaggle T4.
Settings follow phase-2-finetune.md. Run: pip install -U transformers datasets peft trl accelerate ; python train/train.py
Outputs out/final (adapter), merged/ (full model). Then train/convert_gguf.sh. TRL argument names change between versions."""
import torch, json
from datasets import load_dataset
from peft import LoraConfig, AutoPeftModelForCausalLM
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer
BASE = "Qwen/Qwen2.5-1.5B-Instruct"
tok = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.float16, device_map="auto")
data = load_dataset("json", data_files={"train": "dataset/train.jsonl", "validation": "dataset/val.jsonl"})
cfg = SFTConfig(output_dir="out", num_train_epochs=3, per_device_train_batch_size=4, gradient_accumulation_steps=4,
                learning_rate=2e-4, lr_scheduler_type="cosine", warmup_ratio=0.05, logging_steps=5,
                eval_strategy="epoch", save_strategy="epoch", fp16=True, max_length=512, report_to="none")
lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
tr = SFTTrainer(model=model, args=cfg, train_dataset=data["train"], eval_dataset=data["validation"], peft_config=lora, processing_class=tok)
tr.train(); tr.save_model("out/final")
json.dump({"base": BASE, "epochs": 3, "lr": 2e-4, "rank": 16, "log": tr.state.log_history}, open("out/run.json", "w"), indent=1)
m = AutoPeftModelForCausalLM.from_pretrained("out/final", torch_dtype=torch.float16).merge_and_unload()
m.save_pretrained("merged"); tok.save_pretrained("merged")
print("done: out/final, merged/, out/run.json")
