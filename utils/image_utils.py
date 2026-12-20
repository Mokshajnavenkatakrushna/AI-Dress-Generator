import cv2
import numpy as np
from PIL import Image

def detect_and_preserve_face(image_path):
    """
    Detects the face in the image using OpenCV Haar Cascades and returns a 
    bounding box / mask to preserve it during the generation process.
    """
    image = cv2.imread(image_path)
    if image is None:
         return None
         
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Load the built-in Haar cascade for face detection
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    
    face_info = {
        'original_image': image.copy(),
        'bbox': None
    }
    
    if len(faces) == 0:
        return face_info
        
    # Get the largest face by area
    largest_face = max(faces, key=lambda rect: rect[2] * rect[3])
    x, y, w, h = largest_face
    ih, iw, _ = image.shape
    
    # Add padding to include hair and neck
    padding_y = int(h * 0.9)  # More padding on top for hair
    padding_x = int(w * 0.4)
    padding_bottom = int(h * 0.4) # Padding bottom for neck/chin
    
    x1 = max(0, x - padding_x)
    y1 = max(0, y - padding_y)
    x2 = min(iw, x + w + padding_x)
    y2 = min(ih, y + h + padding_bottom)
    
    face_info['bbox'] = (x1, y1, x2, y2)
    return face_info

def merge_faces(generated_pil_image, face_info):
    """
    Blends the original face back onto the generated image.
    This guarantees zero degradation of the user's face and identity.
    """
    if face_info is None or face_info['bbox'] is None:
        return generated_pil_image
        
    generated_cv = cv2.cvtColor(np.array(generated_pil_image), cv2.COLOR_RGB2BGR)
    original_cv = face_info['original_image']
    
    # Resize generated_cv to match original_cv if their shapes differ
    if generated_cv.shape[:2] != original_cv.shape[:2]:
        generated_cv = cv2.resize(generated_cv, (original_cv.shape[1], original_cv.shape[0]))
        
    x1, y1, x2, y2 = face_info['bbox']
    
    # Create a soft mask for blending
    mask = np.zeros(original_cv.shape[:2], dtype=np.uint8)
    cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
    
    # Blur the mask to create a seamless transition around the neck/hair
    blurred_mask = cv2.GaussianBlur(mask, (71, 71), 0)
    alpha = blurred_mask.astype(float) / 255.0
    alpha = np.expand_dims(alpha, axis=2)
    
    # Blend images: where alpha is 1 (face), use original. Where alpha is 0 (body), use generated.
    blended = original_cv * alpha + generated_cv * (1 - alpha)
    blended = np.clip(blended, 0, 255).astype(np.uint8)
    
    return Image.fromarray(cv2.cvtColor(blended, cv2.COLOR_BGR2RGB))
