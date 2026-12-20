import torch
from PIL import Image
from diffusers import AutoPipelineForInpainting
from transformers import SamModel, SamProcessor

def load_models():
    """
    Loads SAM and Stable Diffusion models into memory.
    Downloads them locally from HuggingFace if not present.
    """
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    torch_dtype = torch.float16 if device != "cpu" else torch.float32
    
    # 1. Load SAM for masking
    print("Loading Segment Anything Model (SAM)...")
    sam_model_id = "facebook/sam-vit-base"
    sam_model = SamModel.from_pretrained(sam_model_id).to(device)
    sam_processor = SamProcessor.from_pretrained(sam_model_id)
    
    # 2. Load Stable Diffusion Inpainting
    print("Loading Stable Diffusion Inpainting Model...")
    sd_model_id = "runwayml/stable-diffusion-inpainting"
    
    pipeline = AutoPipelineForInpainting.from_pretrained(
        sd_model_id,
        torch_dtype=torch_dtype,
        variant="fp16" if device != "cpu" else None,
        use_safetensors=True
    ).to(device)
    
    # Ensure safety checker doesn't randomly block clothes
    if hasattr(pipeline, "safety_checker") and pipeline.safety_checker is not None:
        pipeline.safety_checker = None
    
    # Attempt to reduce memory usage if on CUDA
    if device == "cuda":
        pipeline.enable_model_cpu_offload()
        
    return pipeline, sam_model, sam_processor

def generate_dress(pipeline, image_path, mask_image, prompt):
    """
    Takes the original image, a mask of the clothing area, and a text prompt.
    Returns the newly generated image offline.
    """
    init_image = Image.open(image_path).convert("RGB")
    
    # Prepare prompts to maximize photorealism
    positive_prompt = f"photorealistic, highly detailed, wearing {prompt}, perfectly fitted, cinematic lighting, 8k resolution, professional photography, fashion editorial"
    negative_prompt = "ugly, distorted, poorly drawn, extra limbs, bad proportions, watermark, text, out of frame, artificial, cartoon, illustration, lowres, bad anatomy, bad hands"
    
    # Resize for SD 1.5 (must be multiple of 8, optimally 512x512)
    original_size = init_image.size
    
    # Resize preserving aspect ratio approx around 512 to save memory and match SD training scale
    ratio = min(512/original_size[0], 512/original_size[1])
    new_size = (int(original_size[0] * ratio), int(original_size[1] * ratio))
    # Ensure dimensions are multiples of 8
    new_size = ((new_size[0] // 8) * 8, (new_size[1] // 8) * 8)
    
    init_image_resized = init_image.resize(new_size, Image.Resampling.LANCZOS)
    mask_image_resized = mask_image.resize(new_size, Image.Resampling.NEAREST)
    
    # Generate
    output = pipeline(
        prompt=positive_prompt,
        negative_prompt=negative_prompt,
        image=init_image_resized,
        mask_image=mask_image_resized,
        num_inference_steps=25,
        guidance_scale=8.0,
        strength=0.99 # almost fully replace the masked area while keeping overall composition
    ).images[0]
    
    # Resize back to original
    output = output.resize(original_size, Image.Resampling.LANCZOS)
    return output
