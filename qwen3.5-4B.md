from transformers import AutoProcessor, AutoModelForImageTextToText
from PIL import Image

processor = AutoProcessor.from_pretrained("Qwen/Qwen3.5-4B")
model = AutoModelForImageTextToText.from_pretrained("Qwen/Qwen3.5-4B").to("cuda")

# Load image from file
image = Image.open("/kaggle/input/datasets/haidij/poster/testposter.jpg")

messages = [
    {
        "role": "user",
        "content": [
            {"type": "image", "image": image},  # Changed: pass PIL Image directly
            {"type": "text", "text": PROMPT}
        ]
    },
]

processor.tokenizer.chat_template = processor.tokenizer.chat_template.replace("enable_thinking = true", "enable_thinking = false")

inputs = processor.apply_chat_template(
	messages,
	add_generation_prompt=True,
	tokenize=True,
	return_dict=True,
	return_tensors="pt"
).to(model.device)

outputs = model.generate(**inputs, max_new_tokens=1000)
print(processor.decode(outputs[0][inputs["input_ids"].shape[-1]:]))

