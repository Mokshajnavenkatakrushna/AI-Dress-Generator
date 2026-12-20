import torch
import numpy as np
from PIL import Image

def segment_clothing(image_path, sam_model, sam_processor, face_info):
    """
    Uses the local Segment Anything Model (SAM) from transformers to 
    segment the person's clothing based on spatial guessing.
    """
    raw_image = Image.open(image_path).convert("RGB")
    width, height = raw_image.size
    
    # Guess a point on the clothing: bottom center or middle of the torso
    if face_info and face_info['bbox']:
        x1, y1, x2, y2 = face_info['bbox']
        # Point right below the face, down into the torso
        input_points = [[[int((x1+x2)/2), min(height - 10, y2 + int((height-y2)*0.3))]]]
    else:
        # Default to center-bottom of the image
        input_points = [[[int(width/2), int(height * 0.75)]]]
        
    device = sam_model.device
    
    inputs = sam_processor(raw_image, input_points=input_points, return_tensors="pt").to(device)
    
    with torch.no_grad():
        outputs = sam_model(**inputs)
        
    # The model outputs multiple masks. We take the one with the highest confidence score.
    masks = outputs.pred_masks.squeeze(1) # [batch, num_masks, height, width]
    scores = outputs.iou_scores.squeeze(1)
    
    best_mask_idx = torch.argmax(scores[0])
    mask = masks[0, best_mask_idx].cpu().numpy()
    
    # Convert boolean mask to 0/255 uint8 image
    mask_uint8 = (mask * 255).astype(np.uint8)
    
    # Mask out the face region just to be absolutely sure SAM didn't include it in the replace zone
    if face_info and face_info['bbox']:
        import cv2
        x1, y1, x2, y2 = face_info['bbox']
        # Add padding to the face protection zone
        pad = int((y2-y1)*0.1)
        cv2.rectangle(mask_uint8, (max(0, x1-pad), max(0, y1-pad)), (min(width, x2+pad), min(height, y2+pad)), 0, -1)
        
    return Image.fromarray(mask_uint8)
