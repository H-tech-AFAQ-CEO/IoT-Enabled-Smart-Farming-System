import numpy as np
import pandas as pd
import tensorflow as tf
import structlog
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.model_selection import train_test_split
import joblib
import json
from pathlib import Path

logger = structlog.get_logger()


class SoilHealthModel:
    """LSTM-based soil health prediction and analysis model"""
    
    def __init__(self, model_path: str = "models/soil_health.h5"):
        self.model_path = Path(model_path)
        self.model = None
        self.scaler = StandardScaler()
        self.feature_scaler = MinMaxScaler()
        
        # Soil parameters
        self.soil_features = [
            'moisture', 'temperature', 'ph', 'nitrogen', 'phosphorus', 
            'potassium', 'organic_matter', 'electrical_conductivity', 
            'bulk_density', 'water_holding_capacity'
        ]
        
        # Target variables
        self.targets = {
            'health_score': (0, 100),
            'fertility_index': (0, 100),
            'microbial_activity': (0, 100),
            'nutrient_availability': (0, 100),
            'structure_quality': (0, 100)
        }
        
        # Soil health thresholds
        self.thresholds = {
            'moisture': {'optimal': (30, 60), 'warning': (20, 70), 'critical': (10, 80)},
            'ph': {'optimal': (6.0, 7.5), 'warning': (5.5, 8.0), 'critical': (5.0, 8.5)},
            'nitrogen': {'optimal': (40, 80), 'warning': (20, 100), 'critical': (10, 120)},
            'phosphorus': {'optimal': (30, 60), 'warning': (15, 80), 'critical': (5, 100)},
            'potassium': {'optimal': (40, 80), 'warning': (20, 100), 'critical': (10, 120)}
        }
        
    def load_model(self):
        """Load the trained soil health model"""
        try:
            if self.model_path.exists():
                self.model = tf.keras.models.load_model(str(self.model_path))
                logger.info("Soil health model loaded successfully")
            else:
                logger.warning("Model file not found, creating new model")
                self.create_model()
        except Exception as e:
            logger.error("Failed to load soil health model", error=str(e))
            raise
    
    def create_model(self):
        """Create LSTM model for soil health prediction"""
        # Input shape: (timesteps, features)
        timesteps = 24  # 24 hours of data
        features = len(self.soil_features)
        
        model = tf.keras.Sequential([
            tf.keras.layers.LSTM(128, return_sequences=True, input_shape=(timesteps, features)),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.LSTM(64, return_sequences=False),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(32, activation='relu'),
            tf.keras.layers.Dense(len(self.targets), activation='sigmoid')
        ])
        
        model.compile(
            optimizer='adam',
            loss='mse',
            metrics=['mae', 'mape']
        )
        
        self.model = model
        return model
    
    def prepare_sequence_data(self, data: pd.DataFrame, timesteps: int = 24) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare time series data for LSTM"""
        try:
            # Ensure data has all required features
            for feature in self.soil_features:
                if feature not in data.columns:
                    data[feature] = 0
            
            # Sort by timestamp
            if 'timestamp' in data.columns:
                data = data.sort_values('timestamp')
            
            # Create sequences
            sequences = []
            targets = []
            
            for i in range(len(data) - timesteps):
                # Input sequence
                seq = data[self.soil_features].iloc[i:i+timesteps].values
                sequences.append(seq)
                
                # Target (next time step)
                if i + timesteps < len(data):
                    target_row = data.iloc[i + timesteps]
                    target_values = []
                    for target_name, (min_val, max_val) in self.targets.items():
                        # Calculate target value (simplified)
                        if target_name == 'health_score':
                            value = self._calculate_health_score(target_row)
                        elif target_name == 'fertility_index':
                            value = self._calculate_fertility_index(target_row)
                        else:
                            value = np.random.uniform(min_val, max_val)  # Placeholder
                        
                        # Normalize to [0, 1]
                        normalized_value = (value - min_val) / (max_val - min_val)
                        target_values.append(normalized_value)
                    
                    targets.append(target_values)
            
            return np.array(sequences), np.array(targets)
            
        except Exception as e:
            logger.error("Failed to prepare sequence data", error=str(e))
            raise
    
    def _calculate_health_score(self, data_row: pd.Series) -> float:
        """Calculate overall soil health score"""
        try:
            score = 0
            weights = {
                'moisture': 0.2,
                'ph': 0.2,
                'nitrogen': 0.15,
                'phosphorus': 0.15,
                'potassium': 0.15,
                'organic_matter': 0.15
            }
            
            # Moisture score
            moisture = data_row.get('moisture', 50)
            if 30 <= moisture <= 60:
                moisture_score = 100
            elif 20 <= moisture <= 70:
                moisture_score = 70
            else:
                moisture_score = 40
            
            # pH score
            ph = data_row.get('soil_ph', 6.5)
            if 6.0 <= ph <= 7.5:
                ph_score = 100
            elif 5.5 <= ph <= 8.0:
                ph_score = 70
            else:
                ph_score = 40
            
            # Nutrient scores
            nitrogen = data_row.get('soil_nitrogen', 50)
            phosphorus = data_row.get('soil_phosphorus', 50)
            potassium = data_row.get('soil_potassium', 50)
            
            nutrient_score = min(100, (nitrogen + phosphorus + potassium) / 1.5)
            
            # Organic matter score
            organic_matter = data_row.get('organic_matter', 2)
            organic_score = min(100, organic_matter * 20)
            
            # Calculate weighted score
            score = (
                moisture_score * weights['moisture'] +
                ph_score * weights['ph'] +
                nutrient_score * weights['nitrogen'] +
                organic_score * weights['organic_matter']
            )
            
            return min(100, max(0, score))
            
        except Exception as e:
            logger.error("Failed to calculate health score", error=str(e))
            return 50.0
    
    def _calculate_fertility_index(self, data_row: pd.Series) -> float:
        """Calculate soil fertility index"""
        try:
            nitrogen = data_row.get('soil_nitrogen', 50)
            phosphorus = data_row.get('soil_phosphorus', 50)
            potassium = data_row.get('soil_potassium', 50)
            organic_matter = data_row.get('organic_matter', 2)
            
            # Calculate NPK balance score
            npk_ideal = [60, 40, 60]  # Ideal N, P, K levels
            npk_actual = [nitrogen, phosphorus, potassium]
            
            # Calculate deviation from ideal
            npk_score = 100 - np.mean([
                abs(actual - ideal) / ideal * 100
                for actual, ideal in zip(npk_actual, npk_ideal)
            ])
            
            # Organic matter contribution
            organic_score = min(100, organic_matter * 25)
            
            # Combined fertility index
            fertility = (npk_score * 0.7 + organic_score * 0.3)
            
            return min(100, max(0, fertility))
            
        except Exception as e:
            logger.error("Failed to calculate fertility index", error=str(e))
            return 50.0
    
    def predict_soil_health(self, sensor_data: List[Dict], hours_ahead: int = 24) -> Dict:
        """Predict soil health for future time periods"""
        try:
            # Convert to DataFrame
            df = pd.DataFrame(sensor_data)
            
            # Prepare data
            if len(df) < 24:
                logger.warning("Insufficient data for prediction", available=len(df))
                return self._fallback_prediction(df)
            
            # Create sequences
            X, _ = self.prepare_sequence_data(df)
            
            if len(X) == 0:
                return self._fallback_prediction(df)
            
            # Make predictions
            predictions = self.model.predict(X, verbose=0)
            
            # Process predictions
            latest_prediction = predictions[-1]  # Most recent prediction
            
            # Denormalize predictions
            denormalized = {}
            for i, (target_name, (min_val, max_val)) in enumerate(self.targets.items()):
                normalized_value = latest_prediction[i]
                actual_value = normalized_value * (max_val - min_val) + min_val
                denormalized[target_name] = float(actual_value)
            
            # Analyze trends
            trends = self._analyze_trends(df)
            
            # Generate recommendations
            recommendations = self._generate_soil_recommendations(denormalized, df.iloc[-1])
            
            # Risk assessment
            risks = self._assess_soil_risks(denormalized, df.iloc[-1])
            
            return {
                "current_health": denormalized,
                "trends": trends,
                "recommendations": recommendations,
                "risks": risks,
                "prediction_confidence": self._calculate_prediction_confidence(df),
                "data_quality": self._assess_data_quality(df),
                "timestamp": datetime.utcnow().isoformat(),
                "prediction_hours": hours_ahead
            }
            
        except Exception as e:
            logger.error("Soil health prediction failed", error=str(e))
            return {
                "error": str(e),
                "current_health": {},
                "recommendations": ["Unable to generate predictions due to model error"]
            }
    
    def _fallback_prediction(self, df: pd.DataFrame) -> Dict:
        """Fallback prediction when insufficient data"""
        if len(df) == 0:
            return {"error": "No data available"}
        
        latest_data = df.iloc[-1]
        
        # Simple calculation based on current data
        health_score = self._calculate_health_score(latest_data)
        fertility_index = self._calculate_fertility_index(latest_data)
        
        return {
            "current_health": {
                "health_score": health_score,
                "fertility_index": fertility_index,
                "microbial_activity": health_score * 0.8,
                "nutrient_availability": fertility_index * 0.9,
                "structure_quality": 70.0
            },
            "recommendations": self._generate_soil_recommendations(
                {"health_score": health_score, "fertility_index": fertility_index},
                latest_data
            ),
            "data_quality": "limited",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _analyze_trends(self, df: pd.DataFrame) -> Dict:
        """Analyze trends in soil parameters"""
        try:
            trends = {}
            
            if len(df) < 2:
                return {"error": "Insufficient data for trend analysis"}
            
            # Calculate trends for each parameter
            for feature in self.soil_features:
                if feature in df.columns:
                    values = df[feature].values
                    if len(values) > 1:
                        # Simple linear trend
                        x = np.arange(len(values))
                        slope = np.polyfit(x, values, 1)[0]
                        
                        # Determine trend direction
                        if abs(slope) < 0.01:
                            trend = "stable"
                        elif slope > 0:
                            trend = "increasing"
                        else:
                            trend = "decreasing"
                        
                        trends[feature] = {
                            "direction": trend,
                            "slope": float(slope),
                            "change_rate": float(slope * 24),  # Change per day
                            "volatility": float(np.std(values))
                        }
            
            return trends
            
        except Exception as e:
            logger.error("Trend analysis failed", error=str(e))
            return {"error": str(e)}
    
    def _generate_soil_recommendations(self, health_scores: Dict, current_data: pd.Series) -> List[str]:
        """Generate soil management recommendations"""
        recommendations = []
        
        try:
            health_score = health_scores.get('health_score', 50)
            fertility_index = health_scores.get('fertility_index', 50)
            
            # General health recommendations
            if health_score < 60:
                recommendations.append("Soil health is below optimal - consider comprehensive soil amendment")
            elif health_score > 80:
                recommendations.append("Soil health is excellent - maintain current practices")
            
            # Fertility recommendations
            if fertility_index < 50:
                recommendations.append("Low fertility detected - consider balanced fertilizer application")
            
            # Specific parameter recommendations
            moisture = current_data.get('soil_moisture', 50)
            if moisture < 30:
                recommendations.append("Soil moisture is low - increase irrigation frequency")
            elif moisture > 70:
                recommendations.append("Soil moisture is high - reduce irrigation to prevent waterlogging")
            
            ph = current_data.get('soil_ph', 6.5)
            if ph < 6.0:
                recommendations.append("Soil is acidic - consider lime application")
            elif ph > 7.5:
                recommendations.append("Soil is alkaline - consider sulfur application")
            
            nitrogen = current_data.get('soil_nitrogen', 50)
            if nitrogen < 40:
                recommendations.append("Nitrogen deficiency detected - apply nitrogen-rich fertilizer")
            elif nitrogen > 80:
                recommendations.append("High nitrogen levels - reduce nitrogen application to prevent leaching")
            
            phosphorus = current_data.get('soil_phosphorus', 50)
            if phosphorus < 30:
                recommendations.append("Phosphorus deficiency detected - apply phosphorus fertilizer")
            
            potassium = current_data.get('soil_potassium', 50)
            if potassium < 40:
                recommendations.append("Potassium deficiency detected - apply potassium fertilizer")
            
            # Organic matter recommendations
            organic_matter = current_data.get('organic_matter', 2)
            if organic_matter < 3:
                recommendations.append("Low organic matter - add compost or organic amendments")
            
            return recommendations
            
        except Exception as e:
            logger.error("Failed to generate recommendations", error=str(e))
            return ["Unable to generate specific recommendations"]
    
    def _assess_soil_risks(self, health_scores: Dict, current_data: pd.Series) -> List[Dict]:
        """Assess potential soil risks"""
        risks = []
        
        try:
            health_score = health_scores.get('health_score', 50)
            
            # Health risks
            if health_score < 40:
                risks.append({
                    "type": "poor_health",
                    "severity": "high",
                    "description": "Overall soil health is critically low",
                    "impact": "Reduced crop yield and quality"
                })
            elif health_score < 60:
                risks.append({
                    "type": "declining_health",
                    "severity": "medium",
                    "description": "Soil health is below optimal levels",
                    "impact": "Potential yield reduction"
                })
            
            # Parameter-specific risks
            moisture = current_data.get('soil_moisture', 50)
            if moisture < 20:
                risks.append({
                    "type": "drought_stress",
                    "severity": "high",
                    "description": "Very low soil moisture detected",
                    "impact": "Plant water stress and yield loss"
                })
            elif moisture > 80:
                risks.append({
                    "type": "waterlogging",
                    "severity": "medium",
                    "description": "Excess soil moisture detected",
                    "impact": "Root oxygen deprivation and disease risk"
                })
            
            ph = current_data.get('soil_ph', 6.5)
            if ph < 5.5 or ph > 8.0:
                risks.append({
                    "type": "ph_imbalance",
                    "severity": "medium",
                    "description": f"Soil pH ({ph:.1f}) is outside optimal range",
                    "impact": "Nutrient availability reduced"
                })
            
            # Nutrient imbalance risks
            nitrogen = current_data.get('soil_nitrogen', 50)
            phosphorus = current_data.get('soil_phosphorus', 50)
            potassium = current_data.get('soil_potassium', 50)
            
            if nitrogen > 100:
                risks.append({
                    "type": "nitrogen_toxicity",
                    "severity": "medium",
                    "description": "Excessive nitrogen levels",
                    "impact": "Environmental pollution and plant damage"
                })
            
            # Calculate NPK imbalance
            npk_ratio = [nitrogen, phosphorus, potassium]
            npk_std = np.std(npk_ratio)
            if npk_std > 30:
                risks.append({
                    "type": "nutrient_imbalance",
                    "severity": "medium",
                    "description": "NPK nutrients are imbalanced",
                    "impact": "Reduced fertilizer efficiency"
                })
            
            return risks
            
        except Exception as e:
            logger.error("Risk assessment failed", error=str(e))
            return []
    
    def _calculate_prediction_confidence(self, df: pd.DataFrame) -> float:
        """Calculate confidence score for predictions"""
        try:
            # Factors affecting confidence
            data_completeness = len(df) / 24.0  # Ideal is 24 hours of data
            data_consistency = 1.0 - (df.isnull().sum().sum() / (len(df) * len(df.columns)))
            data_recency = 1.0  # Assuming data is recent
            
            # Overall confidence
            confidence = (data_completeness * 0.4 + data_consistency * 0.4 + data_recency * 0.2)
            
            return min(1.0, max(0.0, confidence))
            
        except Exception as e:
            logger.error("Failed to calculate prediction confidence", error=str(e))
            return 0.5
    
    def _assess_data_quality(self, df: pd.DataFrame) -> str:
        """Assess quality of input data"""
        try:
            if len(df) < 12:
                return "poor"
            elif len(df) < 24:
                return "fair"
            elif df.isnull().sum().sum() > len(df) * len(df.columns) * 0.1:
                return "fair"
            else:
                return "good"
                
        except Exception as e:
            logger.error("Data quality assessment failed", error=str(e))
            return "unknown"


class SoilHealthTrainer:
    """Trainer class for soil health prediction model"""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.dataset_path = "datasets/soil_health"
        
    def prepare_dataset(self):
        """Prepare training dataset"""
        # This would load historical soil sensor data
        # For now, create synthetic data
        np.random.seed(42)
        
        # Generate synthetic time series data
        timesteps = 1000
        features = 10
        
        # Create realistic soil data patterns
        data = {
            'moisture': np.random.normal(50, 15, timesteps),
            'temperature': np.random.normal(20, 5, timesteps),
            'ph': np.random.normal(6.5, 0.5, timesteps),
            'nitrogen': np.random.normal(60, 20, timesteps),
            'phosphorus': np.random.normal(40, 15, timesteps),
            'potassium': np.random.normal(50, 18, timesteps),
            'organic_matter': np.random.normal(3, 1, timesteps),
            'electrical_conductivity': np.random.normal(1.5, 0.5, timesteps),
            'bulk_density': np.random.normal(1.3, 0.2, timesteps),
            'water_holding_capacity': np.random.normal(25, 5, timesteps)
        }
        
        df = pd.DataFrame(data)
        return df
    
    def train(self):
        """Train the soil health model"""
        # Prepare data
        df = self.prepare_dataset()
        
        # Create sequences
        soil_model = SoilHealthModel()
        X, y = soil_model.prepare_sequence_data(df)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Create and train model
        model = soil_model.create_model()
        
        # Setup callbacks
        callbacks = [
            tf.keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
            tf.keras.callbacks.ReduceLROnPlateau(factor=0.1, patience=5),
            tf.keras.callbacks.ModelCheckpoint(
                'models/soil_health_best.h5',
                save_best_only=True,
                monitor='val_loss'
            )
        ]
        
        # Train model
        history = model.fit(
            X_train, y_train,
            validation_data=(X_test, y_test),
            epochs=50,
            batch_size=32,
            callbacks=callbacks,
            verbose=1
        )
        
        return history


# Global model instance
soil_health_model = SoilHealthModel()
