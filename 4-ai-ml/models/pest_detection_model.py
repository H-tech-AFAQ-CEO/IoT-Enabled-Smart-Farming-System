import tensorflow as tf
import numpy as np
import cv2
import json
import structlog
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import asyncio
from datetime import datetime

logger = structlog.get_logger()


class PestDetectionModel:
    """YOLOv5-based pest detection model for agricultural images"""
    
    def __init__(self, model_path: str = "models/pest_detection.tflite"):
        self.model_path = Path(model_path)
        self.model = None
        self.input_size = (640, 640)
        self.confidence_threshold = 0.5
        self.nms_threshold = 0.4
        self.class_names = [
            "aphid", "caterpillar", "beetle", "mite", "thrips",
            "whitefly", "locust", "grasshopper", "leaf_miner", "scale_insect"
        ]
        self.colors = self._generate_colors()
        
    def load_model(self):
        """Load the TensorFlow Lite model"""
        try:
            if self.model_path.suffix == '.tflite':
                # Load TensorFlow Lite model
                self.interpreter = tf.lite.Interpreter(model_path=str(self.model_path))
                self.interpreter.allocate_tensors()
                
                # Get input and output details
                self.input_details = self.interpreter.get_input_details()
                self.output_details = self.interpreter.get_output_details()
                
                logger.info("TensorFlow Lite model loaded successfully", model_path=str(self.model_path))
            else:
                # Load regular TensorFlow model
                self.model = tf.keras.models.load_model(str(self.model_path))
                logger.info("TensorFlow model loaded successfully", model_path=str(self.model_path))
                
        except Exception as e:
            logger.error("Failed to load pest detection model", error=str(e))
            raise
    
    def _generate_colors(self) -> List[Tuple[int, int, int]]:
        """Generate random colors for each class"""
        np.random.seed(42)
        colors = []
        for _ in range(len(self.class_names)):
            color = (np.random.randint(0, 255), np.random.randint(0, 255), np.random.randint(0, 255))
            colors.append(color)
        return colors
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Preprocess image for model input"""
        try:
            # Resize image
            resized = cv2.resize(image, self.input_size)
            
            # Normalize to [0, 1]
            normalized = resized.astype(np.float32) / 255.0
            
            # Add batch dimension
            batched = np.expand_dims(normalized, axis=0)
            
            return batched
            
        except Exception as e:
            logger.error("Image preprocessing failed", error=str(e))
            raise
    
    def postprocess_output(self, output: np.ndarray, original_shape: Tuple[int, int]) -> List[Dict]:
        """Postprocess model output to get detections"""
        try:
            detections = []
            
            # Get output shape and process based on model type
            if len(output.shape) == 3:
                # YOLOv5 output format: [batch, num_detections, 85]
                output = output[0]  # Remove batch dimension
                
                for detection in output:
                    # Extract detection components
                    x_center, y_center, width, height, confidence = detection[:5]
                    class_scores = detection[5:]
                    
                    # Get class with highest score
                    class_id = np.argmax(class_scores)
                    class_confidence = class_scores[class_id]
                    
                    # Apply confidence threshold
                    if confidence * class_confidence > self.confidence_threshold:
                        # Convert to corner coordinates
                        x1 = int((x_center - width / 2) * original_shape[1])
                        y1 = int((y_center - height / 2) * original_shape[0])
                        x2 = int((x_center + width / 2) * original_shape[1])
                        y2 = int((y_center + height / 2) * original_shape[0])
                        
                        # Clamp coordinates
                        x1 = max(0, min(x1, original_shape[1]))
                        y1 = max(0, min(y1, original_shape[0]))
                        x2 = max(0, min(x2, original_shape[1]))
                        y2 = max(0, min(y2, original_shape[0]))
                        
                        detections.append({
                            "class_id": int(class_id),
                            "class_name": self.class_names[class_id],
                            "confidence": float(confidence * class_confidence),
                            "bbox": [x1, y1, x2, y2],
                            "center": [int((x1 + x2) / 2), int((y1 + y2) / 2)],
                            "area": (x2 - x1) * (y2 - y1)
                        })
            
            # Apply Non-Maximum Suppression
            detections = self._apply_nms(detections)
            
            return detections
            
        except Exception as e:
            logger.error("Output postprocessing failed", error=str(e))
            return []
    
    def _apply_nms(self, detections: List[Dict]) -> List[Dict]:
        """Apply Non-Maximum Suppression to remove overlapping detections"""
        if not detections:
            return []
        
        # Sort by confidence
        detections.sort(key=lambda x: x["confidence"], reverse=True)
        
        # Extract boxes and scores
        boxes = np.array([det["bbox"] for det in detections])
        scores = np.array([det["confidence"] for det in detections])
        
        # Apply NMS
        indices = cv2.dnn.NMSBoxes(
            boxes.tolist(), scores.tolist(), 
            self.confidence_threshold, self.nms_threshold
        )
        
        # Filter detections
        if len(indices) > 0:
            indices = indices.flatten()
            return [detections[i] for i in indices]
        else:
            return []
    
    def detect_pests(self, image: np.ndarray) -> Dict:
        """Detect pests in image"""
        try:
            original_shape = image.shape[:2]
            
            # Preprocess image
            input_tensor = self.preprocess_image(image)
            
            # Run inference
            if self.model is not None:
                # TensorFlow model
                output = self.model.predict(input_tensor, verbose=0)
            else:
                # TensorFlow Lite model
                self.interpreter.set_tensor(self.input_details[0]['index'], input_tensor)
                self.interpreter.invoke()
                output = self.interpreter.get_tensor(self.output_details[0]['index'])
            
            # Postprocess output
            detections = self.postprocess_output(output, original_shape)
            
            # Calculate statistics
            pest_counts = {}
            for detection in detections:
                class_name = detection["class_name"]
                pest_counts[class_name] = pest_counts.get(class_name, 0) + 1
            
            # Determine overall risk level
            total_pests = len(detections)
            risk_level = self._calculate_risk_level(detections, pest_counts)
            
            return {
                "detections": detections,
                "pest_counts": pest_counts,
                "total_pests": total_pests,
                "risk_level": risk_level,
                "timestamp": datetime.utcnow().isoformat(),
                "model_version": "v2.1.0"
            }
            
        except Exception as e:
            logger.error("Pest detection failed", error=str(e))
            return {
                "detections": [],
                "pest_counts": {},
                "total_pests": 0,
                "risk_level": "low",
                "error": str(e)
            }
    
    def _calculate_risk_level(self, detections: List[Dict], pest_counts: Dict) -> str:
        """Calculate overall pest risk level"""
        if not detections:
            return "low"
        
        total_pests = len(detections)
        
        # High-risk pests (multiply by weight)
        high_risk_pests = ["aphid", "caterpillar", "locust", "grasshopper"]
        weighted_count = sum(
            count * 2 if pest in high_risk_pests else count
            for pest, count in pest_counts.items()
        )
        
        # Determine risk level
        if weighted_count >= 20:
            return "critical"
        elif weighted_count >= 10:
            return "high"
        elif weighted_count >= 5:
            return "medium"
        else:
            return "low"
    
    def draw_detections(self, image: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """Draw detection boxes and labels on image"""
        try:
            result_image = image.copy()
            
            for detection in detections:
                bbox = detection["bbox"]
                class_name = detection["class_name"]
                confidence = detection["confidence"]
                class_id = detection["class_id"]
                color = self.colors[class_id]
                
                # Draw bounding box
                x1, y1, x2, y2 = bbox
                cv2.rectangle(result_image, (x1, y1), (x2, y2), color, 2)
                
                # Draw label
                label = f"{class_name}: {confidence:.2f}"
                label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
                
                # Draw label background
                cv2.rectangle(
                    result_image,
                    (x1, y1 - label_size[1] - 10),
                    (x1 + label_size[0], y1),
                    color,
                    -1
                )
                
                # Draw label text
                cv2.putText(
                    result_image,
                    label,
                    (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    2
                )
            
            return result_image
            
        except Exception as e:
            logger.error("Failed to draw detections", error=str(e))
            return image
    
    def get_detection_summary(self, detections: List[Dict]) -> Dict:
        """Get summary of pest detections"""
        if not detections:
            return {
                "total_pests": 0,
                "pest_types": {},
                "risk_level": "low",
                "recommendations": []
            }
        
        pest_counts = {}
        for detection in detections:
            class_name = detection["class_name"]
            pest_counts[class_name] = pest_counts.get(class_name, 0) + 1
        
        # Generate recommendations based on pest types
        recommendations = self._generate_recommendations(pest_counts)
        
        return {
            "total_pests": len(detections),
            "pest_types": pest_counts,
            "risk_level": self._calculate_risk_level(detections, pest_counts),
            "recommendations": recommendations
        }
    
    def _generate_recommendations(self, pest_counts: Dict) -> List[str]:
        """Generate treatment recommendations based on pest types"""
        recommendations = []
        
        for pest_type, count in pest_counts.items():
            if pest_type == "aphid":
                recommendations.extend([
                    "Apply neem oil spray",
                    "Release ladybugs for biological control",
                    "Monitor for honeydew and sooty mold"
                ])
            elif pest_type == "caterpillar":
                recommendations.extend([
                    "Apply Bt (Bacillus thuringiensis) spray",
                    "Hand-pick visible caterpillars",
                    "Install pheromone traps"
                ])
            elif pest_type == "mite":
                recommendations.extend([
                    "Apply miticide spray",
                    "Increase humidity to reduce mite activity",
                    "Remove heavily infested leaves"
                ])
            elif pest_type == "whitefly":
                recommendations.extend([
                    "Use yellow sticky traps",
                    "Apply insecticidal soap",
                    "Introduce natural predators"
                ])
            elif pest_type == "beetle":
                recommendations.extend([
                    "Apply appropriate insecticide",
                    "Remove crop debris where beetles hide",
                    "Use row covers for protection"
                ])
        
        # General recommendations
        if sum(pest_counts.values()) > 10:
            recommendations.append("Consider professional pest control service")
            recommendations.append("Increase monitoring frequency")
        
        return list(set(recommendations))  # Remove duplicates


class PestDetectionTrainer:
    """Trainer class for pest detection model"""
    
    def __init__(self):
        self.model = None
        self.dataset_path = "datasets/pest_detection"
        self.batch_size = 16
        self.epochs = 100
        self.learning_rate = 0.001
        
    def prepare_dataset(self):
        """Prepare dataset for training"""
        # This would include:
        # - Data augmentation
        # - Train/validation split
        # - Label preparation
        pass
    
    def create_model(self):
        """Create YOLOv5 model architecture"""
        # Load pre-trained YOLOv5 model
        self.model = tf.keras.applications.YOLOv5(
            input_shape=(640, 640, 3),
            num_classes=len(self.class_names),
            weights=None
        )
        
        # Compile model
        self.model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=self.learning_rate),
            loss='binary_crossentropy',
            metrics=['accuracy', 'precision', 'recall']
        )
    
    def train(self):
        """Train the pest detection model"""
        # Prepare data generators
        train_generator = self._create_data_generator('train')
        val_generator = self._create_data_generator('val')
        
        # Setup callbacks
        callbacks = [
            tf.keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
            tf.keras.callbacks.ReduceLROnPlateau(factor=0.1, patience=5),
            tf.keras.callbacks.ModelCheckpoint(
                'models/pest_detection_best.h5',
                save_best_only=True,
                monitor='val_accuracy'
            )
        ]
        
        # Train model
        history = self.model.fit(
            train_generator,
            validation_data=val_generator,
            epochs=self.epochs,
            callbacks=callbacks
        )
        
        return history
    
    def convert_to_tflite(self):
        """Convert trained model to TensorFlow Lite"""
        converter = tf.lite.TFLiteConverter.from_keras_model(self.model)
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        
        tflite_model = converter.convert()
        
        with open('models/pest_detection.tflite', 'wb') as f:
            f.write(tflite_model)
        
        logger.info("Model converted to TensorFlow Lite")


# Global model instance
pest_detection_model = PestDetectionModel()
