# Prompt Based AI Dress Generator (Fully Local)

This is a completely local, offline, prompt-based AI Dress Generator. It uses Stable Diffusion Inpainting to replace clothing based on a text prompt while keeping your original face intact using SAM (Segment Anything Model).

## Requirements
- Python 3.10+
- 8GB+ RAM (16GB+ recommended)
- GPU with 8GB+ VRAM highly recommended (NVIDIA or Mac Apple Silicon)

## Installation
1. Install dependencies:
```bash
pip install -r requirements.txt
```
2. Run the application:
```bash
python app.py
```
3. Open `http://127.0.0.1:5000` in your web browser.

**Note:** The first time you run this project, it may download multi-gigabyte models for Stable Diffusion and SAM directly from HuggingFace to your cache directory.

## Features
- Upload a photo
- Enter a clothing prompt like "add suit" or "add doctor coat"
- Fully local execution, zero online APIs used
