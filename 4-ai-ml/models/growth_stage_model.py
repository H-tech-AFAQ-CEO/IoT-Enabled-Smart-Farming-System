import tensorflow as tf
import numpy as np
import cv2
import json
import structlog
from typing import List, Dict, Tuple, Optional
from pathlib import Path
from datetime import datetime
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

logger = structlog.get_logger()


class CropGrowthStageModel:
    """CNN-based crop growth stage classification model"""
    
    def __init__(self, model_path: str = "models/growth_stage.tflite"):
        self.model_path = Path(model_path)
        self.model = None
        self.input_size = (224, 224)
        self.confidence_threshold = 0.7
        
        # Growth stages for common crops
        self.growth_stages = {
            "general": ["seedling", "vegetative", "flowering", "fruiting", "mature", "harvest"],
            "wheat": ["germination", "tillering", "stem_elongation", "booting", "heading", "flowering", "milk", "dough", "ripening"],
            "corn": ["emergence", "vegetative", "tasseling", "silking", "blister", "milk", "dough", "dent", "physiological_maturity"],
            "tomato": ["seedling", "vegetative", "flowering", "fruit_set", "fruit_development", "mature", "harvest"],
            "potato": ["sprouting", "vegetative", "tuber_initiation", "tuber_bulking", "maturation", "harvest"]
        }
        
        self.current_crop = "general"
        self.class_names = self.growth_stages[self.current_crop]
        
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
                
                logger.info("TensorFlow Lite growth stage model loaded", model_path=str(self.model_path))
            else:
                # Load regular TensorFlow model
                self.model = tf.keras.models.load_model(str(self.model_path))
                logger.info("TensorFlow growth stage model loaded", model_path=str(self.model_path))
                
        except Exception as e:
            logger.error("Failed to load growth stage model", error=str(e))
            raise
    
    def set_crop_type(self, crop_type: str):
        """Set crop type for specific growth stages"""
        if crop_type in self.growth_stages:
            self.current_crop = crop_type
            self.class_names = self.growth_stages[crop_type]
            logger.info("Crop type set", crop_type=crop_type, stages=len(self.class_names))
        else:
            logger.warning("Unknown crop type, using general stages", crop_type=crop_type)
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Preprocess image for model input"""
        try:
            # Resize image
            resized = cv2.resize(image, self.input_size)
            
            # Convert to RGB if needed
            if len(resized.shape) == 3 and resized.shape[2] == 3:
                # Already RGB
                pass
            else:
                resized = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            
            # Normalize to [0, 1]
            normalized = resized.astype(np.float32) / 255.0
            
            # Add batch dimension
            batched = np.expand_dims(normalized, axis=0)
            
            return batched
            
        except Exception as e:
            logger.error("Image preprocessing failed", error=str(e))
            raise
    
    def predict_growth_stage(self, image: np.ndarray, days_since_planting: Optional[int] = None) -> Dict:
        """Predict crop growth stage from image"""
        try:
            # Preprocess image
            input_tensor = self.preprocess_image(image)
            
            # Run inference
            if self.model is not None:
                # TensorFlow model
                predictions = self.model.predict(input_tensor, verbose=0)[0]
            else:
                # TensorFlow Lite model
                self.interpreter.set_tensor(self.input_details[0]['index'], input_tensor)
                self.interpreter.invoke()
                predictions = self.interpreter.get_tensor(self.output_details[0]['index'])[0]
            
            # Get top predictions
            top_indices = np.argsort(predictions)[::-1][:3]
            top_predictions = [
                {
                    "stage": self.class_names[i],
                    "confidence": float(predictions[i]),
                    "stage_index": int(i)
                }
                for i in top_indices
            ]
            
            # Get primary prediction
            primary_stage = top_predictions[0]
            
            # Validate with days since planting if provided
            if days_since_planting is not None:
                validation_result = self._validate_with_timeline(primary_stage, days_since_planting)
                primary_stage["timeline_validation"] = validation_result
            
            # Estimate days to next stage
            days_to_next = self._estimate_days_to_next_stage(primary_stage, days_since_planting)
            
            # Get stage characteristics
            stage_info = self._get_stage_info(primary_stage["stage"])
            
            return {
                "primary_stage": primary_stage,
                "all_predictions": top_predictions,
                "crop_type": self.current_crop,
                "days_since_planting": days_since_planting,
                "days_to_next_stage": days_to_next,
                "stage_info": stage_info,
                "timestamp": datetime.utcnow().isoformat(),
                "model_version": "v2.1.0"
            }
            
        except Exception as e:
            logger.error("Growth stage prediction failed", error=str(e))
            return {
                "error": str(e),
                "primary_stage": {"stage": "unknown", "confidence": 0.0}
            }
    
    def _validate_with_timeline(self, prediction: Dict, days_since_planting: int) -> Dict:
        """Validate prediction against expected timeline"""
        stage = prediction["stage"]
        confidence = prediction["confidence"]
        
        # Expected days for each stage (general crop)
        expected_timeline = {
            "seedling": (0, 14),
            "vegetative": (14, 35),
            "flowering": (35, 56),
            "fruiting": (56, 84),
            "mature": (84, 105),
            "harvest": (105, 140)
        }
        
        # Adjust for specific crops
        if self.current_crop == "wheat":
            expected_timeline = {
                "germination": (0, 10),
                "tillering": (10, 25),
                "stem_elongation": (25, 40),
                "booting": (40, 50),
                "heading": (50, 60),
                "flowering": (60, 70),
                "milk": (70, 85),
                "dough": (85, 100),
                "ripening": (100, 120)
            }
        elif self.current_crop == "corn":
            expected_timeline = {
                "emergence": (0, 10),
                "vegetative": (10, 40),
                "tasseling": (40, 55),
                "silking": (55, 65),
                "blister": (65, 75),
                "milk": (75, 85),
                "dough": (85, 95),
                "dent": (95, 110),
                "physiological_maturity": (110, 130)
            }
        
        # Check if stage is within expected range
        if stage in expected_timeline:
            min_days, max_days = expected_timeline[stage]
            is_valid = min_days <= days_since_planting <= max_days
            
            # Calculate deviation
            if days_since_planting < min_days:
                deviation = min_days - days_since_planting
                deviation_type = "early"
            elif days_since_planting > max_days:
                deviation = days_since_planting - max_days
                deviation_type = "late"
            else:
                deviation = 0
                deviation_type = "on_time"
            
            return {
                "is_valid": is_valid,
                "expected_range": (min_days, max_days),
                "actual_days": days_since_planting,
                "deviation": deviation,
                "deviation_type": deviation_type,
                "confidence_adjustment": -0.1 if not is_valid else 0.0
            }
        else:
            return {
                "is_valid": False,
                "error": "Unknown stage"
            }
    
    def _estimate_days_to_next_stage(self, current_stage: Dict, days_since_planting: Optional[int]) -> Optional[int]:
        """Estimate days until next growth stage"""
        if not current_stage or days_since_planting is None:
            return None
        
        stage_index = current_stage["stage_index"]
        
        # Get next stage
        if stage_index < len(self.class_names) - 1:
            next_stage = self.class_names[stage_index + 1]
            
            # Estimate based on typical duration (simplified)
            stage_durations = {
                "seedling": 14,
                "vegetative": 21,
                "flowering": 21,
                "fruiting": 28,
                "mature": 21,
                "harvest": 0
            }
            
            current_stage_name = current_stage["stage"]
            if current_stage_name in stage_durations:
                return stage_durations[current_stage_name]
        
        return None
    
    def _get_stage_info(self, stage: str) -> Dict:
        """Get information about the growth stage"""
        stage_info = {
            "seedling": {
                "description": "Initial growth after germination",
                "characteristics": ["small leaves", "rapid development", "high vulnerability"],
                "care_requirements": ["adequate water", "protection from pests", "proper temperature"],
                "expected_duration_days": 14
            },
            "vegetative": {
                "description": "Active leaf and stem growth",
                "characteristics": ["leaf expansion", "stem elongation", "root development"],
                "care_requirements": ["balanced nutrients", "sufficient water", "weed control"],
                "expected_duration_days": 21
            },
            "flowering": {
                "description": "Reproductive stage with flower development",
                "characteristics": ["flower buds", "pollination", "fruit set initiation"],
                "care_requirements": ["phosphorus fertilizer", "adequate water", "pollinator support"],
                "expected_duration_days": 21
            },
            "fruiting": {
                "description": "Fruit development and growth",
                "characteristics": ["fruit set", "rapid fruit growth", "seed development"],
                "care_requirements": ["potassium fertilizer", "consistent water", "pest monitoring"],
                "expected_duration_days": 28
            },
            "mature": {
                "description": "Crop reaching full maturity",
                "characteristics": ["slowed growth", "ripening", "harvest preparation"],
                "care_requirements": ["reduced water", "monitor ripeness", "harvest planning"],
                "expected_duration_days": 21
            },
            "harvest": {
                "description": "Ready for harvest",
                "characteristics": ["full maturity", "optimal quality", "harvest window"],
                "care_requirements": ["timely harvest", "proper storage", "field preparation"],
                "expected_duration_days": 0
            }
        }
        
        return stage_info.get(stage, {
            "description": "Unknown growth stage",
            "characteristics": [],
            "care_requirements": [],
            "expected_duration_days": 0
        })
    
    def analyze_growth_progress(self, predictions_history: List[Dict]) -> Dict:
        """Analyze growth progress over time"""
        if not predictions_history:
            return {"error": "No prediction history available"}
        
        # Extract progression data
        stages = [pred["primary_stage"]["stage"] for pred in predictions_history]
        confidences = [pred["primary_stage"]["confidence"] for pred in predictions_history]
        timestamps = [pred["timestamp"] for pred in predictions_history]
        
        # Calculate growth rate
        stage_transitions = []
        for i in range(1, len(stages)):
            if stages[i] != stages[i-1]:
                stage_transitions.append({
                    "from_stage": stages[i-1],
                    "to_stage": stages[i],
                    "timestamp": timestamps[i]
                })
        
        # Determine if growth is on track
        current_stage = stages[-1]
        current_stage_index = self.class_names.index(current_stage) if current_stage in self.class_names else 0
        
        # Calculate average confidence
        avg_confidence = np.mean(confidences)
        
        # Generate recommendations
        recommendations = self._generate_growth_recommendations(current_stage, avg_confidence)
        
        return {
            "current_stage": current_stage,
            "stage_index": current_stage_index,
            "stage_transitions": stage_transitions,
            "average_confidence": avg_confidence,
            "growth_rate": len(stage_transitions) / len(predictions_history) if predictions_history else 0,
            "recommendations": recommendations,
            "analysis_timestamp": datetime.utcnow().isoformat()
        }
    
    def _generate_growth_recommendations(self, stage: str, confidence: float) -> List[str]:
        """Generate recommendations based on growth stage"""
        recommendations = []
        
        if confidence < 0.7:
            recommendations.append("Low confidence prediction - verify growth stage visually")
        
        stage_recommendations = {
            "seedling": [
                "Ensure consistent moisture for root development",
                "Monitor for damping off disease",
                "Protect from extreme temperatures"
            ],
            "vegetative": [
                "Apply nitrogen fertilizer for leaf growth",
                "Control weeds to reduce competition",
                "Monitor for nutrient deficiencies"
            ],
            "flowering": [
                "Ensure adequate phosphorus availability",
                "Support pollinator presence",
                "Avoid water stress during pollination"
            ],
            "fruiting": [
                "Apply potassium for fruit development",
                "Maintain consistent soil moisture",
                "Monitor for fruit pests and diseases"
            ],
            "mature": [
                "Reduce irrigation as harvest approaches",
                "Monitor fruit ripeness indicators",
                "Prepare harvest equipment and storage"
            ],
            "harvest": [
                "Harvest at optimal maturity",
                "Handle produce carefully to prevent damage",
                "Store at appropriate temperature and humidity"
            ]
        }
        
        recommendations.extend(stage_recommendations.get(stage, []))
        return recommendations


class GrowthStageTrainer:
    """Trainer class for growth stage classification model"""
    
    def __init__(self):
        self.model = None
        self.dataset_path = "datasets/growth_stages"
        self.batch_size = 32
        self.epochs = 50
        self.learning_rate = 0.001
        self.image_size = (224, 224)
        
    def create_model(self, num_classes: int):
        """Create CNN model for growth stage classification"""
        # Use EfficientNetB0 as base model
        base_model = tf.keras.applications.EfficientNetB0(
            include_top=False,
            weights='imagenet',
            input_shape=(224, 224, 3),
            pooling='avg'
        )
        
        # Add custom layers
        model = tf.keras.Sequential([
            base_model,
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(128, activation='relu'),
            tf.keras.layers.Dropout(0.1),
            tf.keras.layers.Dense(num_classes, activation='softmax')
        ])
        
        # Compile model
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=self.learning_rate),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy', 'top_k_categorical_accuracy']
        )
        
        self.model = model
        return model
    
    def prepare_dataset(self):
        """Prepare dataset with data augmentation"""
        train_datagen = tf.keras.preprocessing.image.ImageDataGenerator(
            rotation_range=20,
            width_shift_range=0.2,
            height_shift_range=0.2,
            horizontal_flip=True,
            vertical_flip=True,
            zoom_range=0.2,
            brightness_range=[0.8, 1.2],
            rescale=1./255
        )
        
        val_datagen = tf.keras.preprocessing.image.ImageDataGenerator(
            rescale=1./255
        )
        
        train_generator = train_datagen.flow_from_directory(
            f"{self.dataset_path}/train",
            target_size=self.image_size,
            batch_size=self.batch_size,
            class_mode='sparse'
        )
        
        val_generator = val_datagen.flow_from_directory(
            f"{self.dataset_path}/val",
            target_size=self.image_size,
            batch_size=self.batch_size,
            class_mode='sparse'
        )
        
        return train_generator, val_generator
    
    def train(self):
        """Train the growth stage model"""
        # Prepare data
        train_generator, val_generator = self.prepare_dataset()
        
        # Create model
        num_classes = len(train_generator.class_indices)
        self.create_model(num_classes)
        
        # Setup callbacks
        callbacks = [
            tf.keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
            tf.keras.callbacks.ReduceLROnPlateau(factor=0.1, patience=5),
            tf.keras.callbacks.ModelCheckpoint(
                'models/growth_stage_best.h5',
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
        
        with open('models/growth_stage.tflite', 'wb') as f:
            f.write(tflite_model)
        
        logger.info("Growth stage model converted to TensorFlow Lite")


# Global model instance
growth_stage_model = CropGrowthStageModel()
