#!/usr/bin/env python3
"""
Training script for all AI/ML models in the Smart Agriculture IoT Platform
"""

import os
import sys
import argparse
import json
import structlog
from pathlib import Path
from datetime import datetime
import tensorflow as tf
import pandas as pd
import numpy as np

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from models.pest_detection_model import PestDetectionTrainer
from models.growth_stage_model import GrowthStageTrainer
from models.soil_health_model import SoilHealthTrainer

logger = structlog.get_logger()


class ModelTrainer:
    """Main trainer class for all models"""
    
    def __init__(self, config_path: str = "config/training_config.json"):
        self.config_path = Path(config_path)
        self.config = self.load_config()
        self.models_dir = Path("models")
        self.datasets_dir = Path("datasets")
        self.logs_dir = Path("logs/training")
        
        # Create directories
        self.models_dir.mkdir(exist_ok=True)
        self.datasets_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        
        # Setup logging
        self.setup_logging()
        
    def load_config(self) -> dict:
        """Load training configuration"""
        default_config = {
            "pest_detection": {
                "enabled": True,
                "epochs": 100,
                "batch_size": 16,
                "learning_rate": 0.001,
                "dataset_path": "datasets/pest_detection",
                "model_save_path": "models/pest_detection.h5",
                "tflite_save_path": "models/pest_detection.tflite"
            },
            "growth_stage": {
                "enabled": True,
                "epochs": 50,
                "batch_size": 32,
                "learning_rate": 0.001,
                "dataset_path": "datasets/growth_stages",
                "model_save_path": "models/growth_stage.h5",
                "tflite_save_path": "models/growth_stage.tflite"
            },
            "soil_health": {
                "enabled": True,
                "epochs": 50,
                "batch_size": 32,
                "learning_rate": 0.001,
                "dataset_path": "datasets/soil_health",
                "model_save_path": "models/soil_health.h5"
            },
            "training": {
                "gpu_memory_growth": True,
                "mixed_precision": False,
                "early_stopping_patience": 10,
                "reduce_lr_patience": 5,
                "save_best_only": True
            }
        }
        
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                user_config = json.load(f)
            # Merge with default config
            for key, value in user_config.items():
                if key in default_config:
                    if isinstance(default_config[key], dict) and isinstance(value, dict):
                        default_config[key].update(value)
                    else:
                        default_config[key] = value
                else:
                    default_config[key] = value
        
        return default_config
    
    def setup_logging(self):
        """Setup logging configuration"""
        log_file = self.logs_dir / f"training_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
        
        logger.info("Training started", timestamp=datetime.now().isoformat())
    
    def setup_tensorflow(self):
        """Setup TensorFlow configuration"""
        # GPU configuration
        gpus = tf.config.list_physical_devices('GPU')
        if gpus:
            try:
                for gpu in gpus:
                    if self.config["training"]["gpu_memory_growth"]:
                        tf.config.experimental.set_memory_growth(gpu, True)
                    else:
                        tf.config.experimental.set_virtual_device_configuration(
                            gpu,
                            [tf.config.experimental.VirtualDeviceConfiguration(memory_limit=4096)]
                        )
                logger.info("GPU configuration completed", gpu_count=len(gpus))
            except RuntimeError as e:
                logger.error("GPU configuration failed", error=str(e))
        else:
            logger.info("No GPU detected, using CPU")
        
        # Mixed precision
        if self.config["training"]["mixed_precision"]:
            tf.keras.mixed_precision.set_global_policy('mixed_float16')
            logger.info("Mixed precision enabled")
    
    def train_pest_detection(self) -> dict:
        """Train pest detection model"""
        logger.info("Starting pest detection model training")
        
        try:
            trainer = PestDetectionTrainer()
            
            # Update trainer config
            trainer.epochs = self.config["pest_detection"]["epochs"]
            trainer.batch_size = self.config["pest_detection"]["batch_size"]
            trainer.learning_rate = self.config["pest_detection"]["learning_rate"]
            
            # Prepare dataset
            logger.info("Preparing pest detection dataset")
            trainer.prepare_dataset()
            
            # Create model
            logger.info("Creating pest detection model")
            trainer.create_model()
            
            # Train model
            logger.info("Training pest detection model")
            history = trainer.train()
            
            # Save model
            model_path = self.config["pest_detection"]["model_save_path"]
            trainer.model.save(model_path)
            logger.info("Pest detection model saved", path=model_path)
            
            # Convert to TensorFlow Lite
            tflite_path = self.config["pest_detection"]["tflite_save_path"]
            trainer.convert_to_tflite()
            logger.info("Pest detection model converted to TFLite", path=tflite_path)
            
            # Save training history
            history_path = self.logs_dir / "pest_detection_history.json"
            with open(history_path, 'w') as f:
                json.dump(history.history, f, indent=2)
            
            return {
                "status": "success",
                "model_path": model_path,
                "tflite_path": tflite_path,
                "history_path": str(history_path),
                "final_accuracy": max(history.history.get('accuracy', [0])),
                "final_loss": min(history.history.get('loss', [1]))
            }
            
        except Exception as e:
            logger.error("Pest detection training failed", error=str(e))
            return {"status": "failed", "error": str(e)}
    
    def train_growth_stage(self) -> dict:
        """Train growth stage classification model"""
        logger.info("Starting growth stage model training")
        
        try:
            trainer = GrowthStageTrainer()
            
            # Update trainer config
            trainer.epochs = self.config["growth_stage"]["epochs"]
            trainer.batch_size = self.config["growth_stage"]["batch_size"]
            trainer.learning_rate = self.config["growth_stage"]["learning_rate"]
            
            # Create model
            logger.info("Creating growth stage model")
            num_classes = len(trainer.growth_stages["general"])
            trainer.create_model(num_classes)
            
            # Train model
            logger.info("Training growth stage model")
            history = trainer.train()
            
            # Save model
            model_path = self.config["growth_stage"]["model_save_path"]
            trainer.model.save(model_path)
            logger.info("Growth stage model saved", path=model_path)
            
            # Convert to TensorFlow Lite
            tflite_path = self.config["growth_stage"]["tflite_save_path"]
            trainer.convert_to_tflite()
            logger.info("Growth stage model converted to TFLite", path=tflite_path)
            
            # Save training history
            history_path = self.logs_dir / "growth_stage_history.json"
            with open(history_path, 'w') as f:
                json.dump(history.history, f, indent=2)
            
            return {
                "status": "success",
                "model_path": model_path,
                "tflite_path": tflite_path,
                "history_path": str(history_path),
                "final_accuracy": max(history.history.get('accuracy', [0])),
                "final_loss": min(history.history.get('loss', [1]))
            }
            
        except Exception as e:
            logger.error("Growth stage training failed", error=str(e))
            return {"status": "failed", "error": str(e)}
    
    def train_soil_health(self) -> dict:
        """Train soil health prediction model"""
        logger.info("Starting soil health model training")
        
        try:
            trainer = SoilHealthTrainer()
            
            # Update trainer config
            trainer.epochs = self.config["soil_health"]["epochs"]
            trainer.batch_size = self.config["soil_health"]["batch_size"]
            trainer.learning_rate = self.config["soil_health"]["learning_rate"]
            
            # Train model
            logger.info("Training soil health model")
            history = trainer.train()
            
            # Save model
            model_path = self.config["soil_health"]["model_save_path"]
            trainer.model.save(model_path)
            logger.info("Soil health model saved", path=model_path)
            
            # Save training history
            history_path = self.logs_dir / "soil_health_history.json"
            with open(history_path, 'w') as f:
                json.dump(history.history, f, indent=2)
            
            return {
                "status": "success",
                "model_path": model_path,
                "history_path": str(history_path),
                "final_loss": min(history.history.get('loss', [1])),
                "final_mae": min(history.history.get('mae', [1]))
            }
            
        except Exception as e:
            logger.error("Soil health training failed", error=str(e))
            return {"status": "failed", "error": str(e)}
    
    def train_all_models(self) -> dict:
        """Train all enabled models"""
        logger.info("Starting comprehensive model training")
        
        results = {}
        
        # Setup TensorFlow
        self.setup_tensorflow()
        
        # Train pest detection model
        if self.config["pest_detection"]["enabled"]:
            results["pest_detection"] = self.train_pest_detection()
        
        # Train growth stage model
        if self.config["growth_stage"]["enabled"]:
            results["growth_stage"] = self.train_growth_stage()
        
        # Train soil health model
        if self.config["soil_health"]["enabled"]:
            results["soil_health"] = self.train_soil_health()
        
        # Save training summary
        summary_path = self.logs_dir / "training_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info("Model training completed", summary_path=str(summary_path))
        return results
    
    def validate_models(self) -> dict:
        """Validate trained models"""
        logger.info("Starting model validation")
        
        validation_results = {}
        
        # Validate pest detection model
        pest_model_path = self.config["pest_detection"]["tflite_save_path"]
        if Path(pest_model_path).exists():
            try:
                from models.pest_detection_model import PestDetectionModel
                model = PestDetectionModel(pest_model_path)
                model.load_model()
                validation_results["pest_detection"] = {"status": "valid", "path": pest_model_path}
            except Exception as e:
                validation_results["pest_detection"] = {"status": "invalid", "error": str(e)}
        else:
            validation_results["pest_detection"] = {"status": "missing", "path": pest_model_path}
        
        # Validate growth stage model
        growth_model_path = self.config["growth_stage"]["tflite_save_path"]
        if Path(growth_model_path).exists():
            try:
                from models.growth_stage_model import CropGrowthStageModel
                model = CropGrowthStageModel(growth_model_path)
                model.load_model()
                validation_results["growth_stage"] = {"status": "valid", "path": growth_model_path}
            except Exception as e:
                validation_results["growth_stage"] = {"status": "invalid", "error": str(e)}
        else:
            validation_results["growth_stage"] = {"status": "missing", "path": growth_model_path}
        
        # Validate soil health model
        soil_model_path = self.config["soil_health"]["model_save_path"]
        if Path(soil_model_path).exists():
            try:
                from models.soil_health_model import SoilHealthModel
                model = SoilHealthModel(soil_model_path)
                model.load_model()
                validation_results["soil_health"] = {"status": "valid", "path": soil_model_path}
            except Exception as e:
                validation_results["soil_health"] = {"status": "invalid", "error": str(e)}
        else:
            validation_results["soil_health"] = {"status": "missing", "path": soil_model_path}
        
        logger.info("Model validation completed", results=validation_results)
        return validation_results
    
    def generate_training_report(self) -> str:
        """Generate comprehensive training report"""
        report = []
        report.append("# AI/ML Model Training Report")
        report.append(f"Generated: {datetime.now().isoformat()}")
        report.append("")
        
        # Model validation results
        validation_results = self.validate_models()
        report.append("## Model Validation Status")
        for model_name, result in validation_results.items():
            status_emoji = "✅" if result["status"] == "valid" else "❌"
            report.append(f"- {status_emoji} **{model_name.replace('_', ' ').title()}**: {result['status']}")
        report.append("")
        
        # Model information
        report.append("## Model Information")
        
        for model_name in ["pest_detection", "growth_stage", "soil_health"]:
            report.append(f"### {model_name.replace('_', ' ').title()}")
            config = self.config.get(model_name, {})
            
            if config.get("enabled"):
                report.append(f"- **Enabled**: Yes")
                report.append(f"- **Epochs**: {config.get('epochs', 'N/A')}")
                report.append(f"- **Batch Size**: {config.get('batch_size', 'N/A')}")
                report.append(f"- **Learning Rate**: {config.get('learning_rate', 'N/A')}")
                
                model_path = config.get("model_save_path")
                if Path(model_path).exists():
                    size_mb = Path(model_path).stat().st_size / (1024 * 1024)
                    report.append(f"- **Model Size**: {size_mb:.2f} MB")
                
                tflite_path = config.get("tflite_save_path")
                if tflite_path and Path(tflite_path).exists():
                    size_mb = Path(tflite_path).stat().st_size / (1024 * 1024)
                    report.append(f"- **TFLite Size**: {size_mb:.2f} MB")
            else:
                report.append("- **Enabled**: No")
            
            report.append("")
        
        # Training configuration
        report.append("## Training Configuration")
        training_config = self.config.get("training", {})
        for key, value in training_config.items():
            report.append(f"- **{key.replace('_', ' ').title()}**: {value}")
        report.append("")
        
        # System information
        report.append("## System Information")
        report.append(f"- **TensorFlow Version**: {tf.__version__}")
        report.append(f"- **Python Version**: {sys.version}")
        report.append(f"- **GPU Available**: {len(tf.config.list_physical_devices('GPU')) > 0}")
        report.append("")
        
        return "\n".join(report)


def main():
    """Main training function"""
    parser = argparse.ArgumentParser(description="Train AI/ML models for Smart Agriculture IoT Platform")
    parser.add_argument("--model", choices=["pest", "growth", "soil", "all"], default="all",
                       help="Which model to train")
    parser.add_argument("--config", default="config/training_config.json",
                       help="Path to training configuration file")
    parser.add_argument("--validate", action="store_true",
                       help="Validate models after training")
    parser.add_argument("--report", action="store_true",
                       help="Generate training report")
    
    args = parser.parse_args()
    
    # Initialize trainer
    trainer = ModelTrainer(args.config)
    
    # Train models
    if args.model == "all":
        results = trainer.train_all_models()
    elif args.model == "pest":
        results = {"pest_detection": trainer.train_pest_detection()}
    elif args.model == "growth":
        results = {"growth_stage": trainer.train_growth_stage()}
    elif args.model == "soil":
        results = {"soil_health": trainer.train_soil_health()}
    
    # Validate models if requested
    if args.validate:
        validation_results = trainer.validate_models()
        results["validation"] = validation_results
    
    # Generate report if requested
    if args.report:
        report = trainer.generate_training_report()
        report_path = trainer.logs_dir / "training_report.md"
        with open(report_path, 'w') as f:
            f.write(report)
        print(f"Training report saved to: {report_path}")
    
    # Print results
    print("\nTraining Results:")
    print(json.dumps(results, indent=2))
    
    return results


if __name__ == "__main__":
    main()
