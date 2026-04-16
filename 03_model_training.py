import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Traditional ML models
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.svm import SVR, SVC
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV

# XGBoost
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("XGBoost not available. Install with: pip install xgboost")

# Deep Learning (TensorFlow/Keras)
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Dense, LSTM, Dropout, BatchNormalization
    from tensorflow.keras.optimizers import Adam
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    print("TensorFlow not available. Install with: pip install tensorflow")

# For model interpretability (SHAP, LIME)
try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False
    print("SHAP not available. Install with: pip install shap")

try:
    import lime
    import lime.tabular
    LIME_AVAILABLE = True
except ImportError:
    LIME_AVAILABLE = False
    print("LIME not available. Install with: pip install lime")

class MutualFundMLTrainer:
    def __init__(self):
        self.models = {}
        self.model_performance = {}
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.feature_names = None
        self.fund_info = None
        
    def load_processed_data(self):
        """Load the feature-engineered data"""
        print("Loading processed ML data...")
        
        try:
            # Load main ML dataset
            self.ml_data = pd.read_csv('data/ml_ready_dataset.csv')
            print(f"✓ ML dataset loaded: {self.ml_data.shape}")
            
            # Load feature names
            self.feature_names = pd.read_csv('data/selected_features.csv')['feature'].tolist()
            print(f"✓ Feature names loaded: {len(self.feature_names)} features")
            
            # Load scaler parameters
            self.scaler_params = pd.read_csv('data/scaler_params.csv')
            print("✓ Scaler parameters loaded")
            
            return True
            
        except Exception as e:
            print(f"❌ Error loading data: {e}")
            print("Make sure feature engineering step completed successfully")
            return False
    
    def prepare_ml_data(self):
        """Prepare features and targets for model training with robust quartile handling"""
        print("\nPreparing ML data...")
        
        # Separate fund info from features
        info_cols = ['Scheme_Code', 'Scheme_Name', 'Risk_Category']
        self.fund_info = self.ml_data[info_cols].copy()
        
        # Extract features and targets
        feature_cols = self.feature_names
        available_features = [col for col in feature_cols if col in self.ml_data.columns]
        
        if len(available_features) < len(feature_cols):
            print(f"⚠️ Only {len(available_features)} of {len(feature_cols)} features available")
            feature_cols = available_features
        
        self.X = self.ml_data[feature_cols]
        self.y_risk_score = self.ml_data['Target_Risk_Score']
        self.y_returns = self.ml_data['Target_Returns']
        
        # ROBUST QUARTILE HANDLING
        original_quartiles = self.ml_data['Target_Quartile'].copy()
        print(f"Original quartile values: {sorted(np.unique(original_quartiles))}")
        
        # Convert to 0-based indexing regardless of current values
        unique_vals = sorted(np.unique(original_quartiles))
        quartile_mapping = {val: i for i, val in enumerate(unique_vals)}
        self.y_quartile = original_quartiles.map(quartile_mapping)
        
        print(f"Mapped quartile values: {sorted(np.unique(self.y_quartile))}")
        print(f"Quartile mapping: {quartile_mapping}")
        
        # Store the reverse mapping for later use
        self.quartile_reverse_map = {i: val for val, i in quartile_mapping.items()}
        
        print(f"✓ Features prepared: {self.X.shape}")
        print(f"✓ Targets prepared: Risk Score, Quartile (0-indexed), Returns")
        print(f"✓ Quartile distribution: {np.bincount(self.y_quartile)}")
        
        # Train-test split
        self.X_train, self.X_test, self.y_train_score, self.y_test_score = train_test_split(
            self.X, self.y_risk_score, test_size=0.3, random_state=42, stratify=None
        )
        
        # For classification, use stratified split to maintain class balance
        try:
            _, _, self.y_train_quartile, self.y_test_quartile = train_test_split(
                self.X, self.y_quartile, test_size=0.3, random_state=42, stratify=self.y_quartile
            )
        except ValueError:
            # Fall back to non-stratified if classes are too imbalanced
            print("⚠️ Using non-stratified split for quartiles due to class imbalance")
            _, _, self.y_train_quartile, self.y_test_quartile = train_test_split(
                self.X, self.y_quartile, test_size=0.3, random_state=42
            )
        
        _, _, self.y_train_returns, self.y_test_returns = train_test_split(
            self.X, self.y_returns, test_size=0.3, random_state=42
        )
        
        # Final validation of quartile values
        print(f"Final train quartiles: {sorted(np.unique(self.y_train_quartile))}")
        print(f"Final test quartiles: {sorted(np.unique(self.y_test_quartile))}")
        print(f"✓ Data split: Train={self.X_train.shape[0]}, Test={self.X_test.shape[0]}")
    
    def train_traditional_models(self):
        """Train traditional ML models (Random Forest, Linear Regression, SVM)"""
        print("\n" + "="*50)
        print("TRAINING TRADITIONAL ML MODELS")
        print("="*50)
        
        traditional_models = {}
        
        # 1. Random Forest for Risk Score Prediction
        print("\n1. Training Random Forest Regressor...")
        rf_reg = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        rf_reg.fit(self.X_train, self.y_train_score)
        traditional_models['rf_regressor'] = rf_reg
        
        # Evaluate
        y_pred = rf_reg.predict(self.X_test)
        mse = mean_squared_error(self.y_test_score, y_pred)
        r2 = r2_score(self.y_test_score, y_pred)
        print(f"  Random Forest Regressor - MSE: {mse:.4f}, R²: {r2:.4f}")
        
        # 2. Random Forest for Quartile Classification
        print("\n2. Training Random Forest Classifier...")
        rf_clf = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        rf_clf.fit(self.X_train, self.y_train_quartile)
        traditional_models['rf_classifier'] = rf_clf
        
        # Evaluate
        y_pred_clf = rf_clf.predict(self.X_test)
        accuracy = accuracy_score(self.y_test_quartile, y_pred_clf)
        print(f"  Random Forest Classifier - Accuracy: {accuracy:.4f}")
        
        # 3. Linear Regression for Returns Prediction
        print("\n3. Training Linear Regression...")
        lr_model = LinearRegression()
        lr_model.fit(self.X_train, self.y_train_returns)
        traditional_models['linear_regression'] = lr_model
        
        # Evaluate
        y_pred_lr = lr_model.predict(self.X_test)
        mse_lr = mean_squared_error(self.y_test_returns, y_pred_lr)
        r2_lr = r2_score(self.y_test_returns, y_pred_lr)
        print(f"  Linear Regression - MSE: {mse_lr:.4f}, R²: {r2_lr:.4f}")
        
        # 4. Support Vector Regression
        print("\n4. Training Support Vector Regressor...")
        svr_model = SVR(kernel='rbf', C=1.0, gamma='scale')
        svr_model.fit(self.X_train, self.y_train_score)
        traditional_models['svr'] = svr_model
        
        # Evaluate
        y_pred_svr = svr_model.predict(self.X_test)
        mse_svr = mean_squared_error(self.y_test_score, y_pred_svr)
        r2_svr = r2_score(self.y_test_score, y_pred_svr)
        print(f"  SVR - MSE: {mse_svr:.4f}, R²: {r2_svr:.4f}")
        
        self.models.update(traditional_models)
        
        # Store performance metrics
        self.model_performance['traditional'] = {
            'rf_regressor': {'mse': mse, 'r2': r2, 'type': 'regression'},
            'rf_classifier': {'accuracy': accuracy, 'type': 'classification'},
            'linear_regression': {'mse': mse_lr, 'r2': r2_lr, 'type': 'regression'},
            'svr': {'mse': mse_svr, 'r2': r2_svr, 'type': 'regression'}
        }
        
        print("✓ Traditional models training completed")
    
    def train_xgboost_models(self):
        """Train XGBoost models with robust error handling"""
        if not XGBOOST_AVAILABLE:
            print("\n⚠️ XGBoost not available, skipping...")
            return
            
        print("\n" + "="*50)
        print("TRAINING XGBOOST MODELS")
        print("="*50)
        
        xgb_models = {}
        
        try:
            # 1. XGBoost Regressor for Risk Score
            print("\n1. Training XGBoost Regressor...")
            xgb_reg = xgb.XGBRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42,
                n_jobs=-1
            )
            xgb_reg.fit(self.X_train, self.y_train_score)
            xgb_models['xgb_regressor'] = xgb_reg
            
            # Evaluate
            y_pred_xgb = xgb_reg.predict(self.X_test)
            mse_xgb = mean_squared_error(self.y_test_score, y_pred_xgb)
            r2_xgb = r2_score(self.y_test_score, y_pred_xgb)
            print(f"  XGBoost Regressor - MSE: {mse_xgb:.4f}, R²: {r2_xgb:.4f}")
            
            # 2. XGBoost Classifier for Quartiles
            print("\n2. Training XGBoost Classifier...")
            print(f"  Quartile classes available: {sorted(np.unique(self.y_train_quartile))}")
            
            # Ensure we have consecutive integer labels starting from 0
            unique_classes = sorted(np.unique(self.y_train_quartile))
            expected_classes = list(range(len(unique_classes)))
            
            if unique_classes != expected_classes:
                print(f"  Remapping classes from {unique_classes} to {expected_classes}")
                class_map = {old: new for new, old in enumerate(unique_classes)}
                y_train_mapped = np.array([class_map[val] for val in self.y_train_quartile])
                y_test_mapped = np.array([class_map[val] for val in self.y_test_quartile])
            else:
                y_train_mapped = self.y_train_quartile.values
                y_test_mapped = self.y_test_quartile.values
            
            print(f"  Final mapped classes: {sorted(np.unique(y_train_mapped))}")
            
            xgb_clf = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42,
                n_jobs=-1
            )
            xgb_clf.fit(self.X_train, y_train_mapped)
            xgb_models['xgb_classifier'] = xgb_clf
            
            # Evaluate
            y_pred_xgb_clf = xgb_clf.predict(self.X_test)
            accuracy_xgb = accuracy_score(y_test_mapped, y_pred_xgb_clf)
            print(f"  XGBoost Classifier - Accuracy: {accuracy_xgb:.4f}")
            
            self.models.update(xgb_models)
            
            # Store performance metrics
            self.model_performance['xgboost'] = {
                'xgb_regressor': {'mse': mse_xgb, 'r2': r2_xgb, 'type': 'regression'},
                'xgb_classifier': {'accuracy': accuracy_xgb, 'type': 'classification'}
            }
            
            print("✓ XGBoost models training completed")
            
        except Exception as e:
            print(f"⚠️ XGBoost training failed: {e}")
            print("Continuing with other models...")
    
    def train_lstm_model(self):
        """Train LSTM model for time series prediction"""
        if not TF_AVAILABLE:
            print("\n⚠️ TensorFlow not available, skipping LSTM...")
            return
            
        print("\n" + "="*50)
        print("TRAINING LSTM MODEL")
        print("="*50)
        
        try:
            # Load LSTM sequences
            if not os.path.exists('data/X_lstm_sequences.npy'):
                print("⚠️ LSTM sequence files not found, skipping...")
                return
                
            X_lstm = np.load('data/X_lstm_sequences.npy')
            y_lstm = np.load('data/y_lstm_targets.npy')
            
            print(f"LSTM data loaded: {X_lstm.shape}")
            
            if len(X_lstm) < 50:  # Need minimum data for meaningful training
                print("⚠️ Insufficient LSTM data, creating simple model...")
                return
            
            # Train-test split for LSTM
            split_idx = int(0.8 * len(X_lstm))
            X_lstm_train = X_lstm[:split_idx]
            X_lstm_test = X_lstm[split_idx:]
            y_lstm_train = y_lstm[:split_idx]
            y_lstm_test = y_lstm[split_idx:]
            
            # Build LSTM model
            model = Sequential([
                LSTM(50, return_sequences=True, input_shape=(X_lstm.shape[1], X_lstm.shape[2])),
                Dropout(0.2),
                LSTM(50, return_sequences=False),
                Dropout(0.2),
                Dense(25),
                Dense(1)
            ])
            
            model.compile(optimizer='adam', loss='mse', metrics=['mae'])
            
            # Train LSTM
            print("Training LSTM model...")
            early_stop = EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
            
            history = model.fit(
                X_lstm_train, y_lstm_train,
                epochs=50,
                batch_size=32,
                validation_data=(X_lstm_test, y_lstm_test),
                callbacks=[early_stop],
                verbose=0
            )
            
            # Evaluate LSTM
            lstm_loss = model.evaluate(X_lstm_test, y_lstm_test, verbose=0)
            print(f"  LSTM - Test Loss: {lstm_loss[0]:.4f}, MAE: {lstm_loss[1]:.4f}")
            
            # Save LSTM model
            model.save('data/lstm_model.h5')
            self.models['lstm'] = model
            
            self.model_performance['lstm'] = {
                'lstm': {  # Add this nesting layer to match the others
                    'test_loss': lstm_loss[0],
                    'test_mae': lstm_loss[1],
                    'type': 'time_series'
                }
}
            
            print("✓ LSTM model training completed")
            
        except Exception as e:
            print(f"⚠️ LSTM training failed: {e}")
    
    def generate_model_explanations(self):
        """Generate model explanations using available techniques"""
        print("\n" + "="*50)
        print("GENERATING MODEL EXPLANATIONS")
        print("="*50)
        
        explanations = {}
        
        # 1. Feature Importance from Random Forest
        if 'rf_regressor' in self.models:
            print("\n1. Random Forest Feature Importance...")
            rf_model = self.models['rf_regressor']
            feature_importance = pd.DataFrame({
                'feature': self.X_train.columns,
                'importance': rf_model.feature_importances_
            }).sort_values('importance', ascending=False)
            
            explanations['rf_feature_importance'] = feature_importance
            print("✓ Random Forest feature importance calculated")
        
        # 2. SHAP Explanations
        if SHAP_AVAILABLE and 'rf_regressor' in self.models:
            print("\n2. Generating SHAP explanations...")
            try:
                rf_model = self.models['rf_regressor']
                explainer = shap.TreeExplainer(rf_model)
                
                # Use a sample for SHAP (computational efficiency)
                sample_size = min(100, len(self.X_test))
                shap_values = explainer.shap_values(self.X_test.iloc[:sample_size])
                
                # SHAP summary
                shap_summary = pd.DataFrame({
                    'feature': self.X_test.columns,
                    'mean_abs_shap': np.mean(np.abs(shap_values), axis=0)
                }).sort_values('mean_abs_shap', ascending=False)
                
                explanations['shap_summary'] = shap_summary
                explanations['shap_values'] = shap_values[:10]  # Store first 10 samples
                
                print("✓ SHAP explanations generated")
            except Exception as e:
                print(f"⚠️ SHAP explanation failed: {e}")
        
        # 3. LIME Explanations (sample)
        if LIME_AVAILABLE and len(self.models) > 0:
            print("\n3. Generating LIME explanations...")
            try:
                # Use Random Forest for LIME demonstration
                if 'rf_regressor' in self.models:
                    explainer = lime.tabular.LimeTabularExplainer(
                        self.X_train.values,
                        feature_names=self.X_train.columns,
                        mode='regression'
                    )
                    
                    # Explain one instance
                    lime_exp = explainer.explain_instance(
                        self.X_test.iloc[0].values,
                        self.models['rf_regressor'].predict,
                        num_features=10
                    )
                    
                    # Extract LIME explanation
                    lime_explanation = lime_exp.as_list()
                    explanations['lime_sample'] = lime_explanation
                    
                    print("✓ LIME explanation generated")
            except Exception as e:
                print(f"⚠️ LIME explanation failed: {e}")
        
        # Save explanations
        if explanations:
            for name, explanation in explanations.items():
                if isinstance(explanation, pd.DataFrame):
                    explanation.to_csv(f'data/{name}.csv', index=False)
                elif isinstance(explanation, list):
                    pd.DataFrame(explanation, columns=['feature', 'value']).to_csv(f'data/{name}.csv', index=False)
            
            print("✓ Model explanations saved")
    
    def create_fund_rankings(self):
        """Generate final fund rankings based on model predictions"""
        print("\n" + "="*50)
        print("CREATING FUND RANKINGS")
        print("="*50)
        
        # Debug: Print model performance structure
        print("Debug - Model performance structure:")
        for category, models in self.model_performance.items():
            print(f"  {category}: {type(models)}")
            for model_name, metrics in models.items():
                print(f"    {model_name}: {type(metrics)} - {metrics}")
        
        # Get best performing model for ranking
        best_model_name = self.get_best_model()
        if best_model_name is None:
            print("⚠️ No suitable model found for ranking, using Random Forest as fallback")
            if 'rf_regressor' in self.models:
                best_model_name = 'rf_regressor'
            else:
                print("❌ No regression models available for ranking")
                return
        
        print(f"Using {best_model_name} for final rankings...")
        
        best_model = self.models[best_model_name]
        
        # Predict on full dataset
        risk_scores = best_model.predict(self.X)
        
        # Create comprehensive rankings
        rankings = pd.DataFrame({
            'Scheme_Code': self.fund_info['Scheme_Code'],
            'Scheme_Name': self.fund_info['Scheme_Name'],
            'Risk_Category': self.fund_info['Risk_Category'],
            'Predicted_Risk_Score': risk_scores,
            'Actual_Risk_Score': self.y_risk_score,
        })
        
        # Add quartile predictions if classifier available
        if 'rf_classifier' in self.models:
            quartile_pred = self.models['rf_classifier'].predict(self.X)
            # Map back to original quartile values using reverse mapping
            original_quartiles = [self.quartile_reverse_map[pred] for pred in quartile_pred]
            rankings['Predicted_Quartile'] = original_quartiles
        elif 'xgb_classifier' in self.models:
            quartile_pred = self.models['xgb_classifier'].predict(self.X)
            # Map back to original quartile values
            original_quartiles = [self.quartile_reverse_map.get(pred, pred + 1) for pred in quartile_pred]
            rankings['Predicted_Quartile'] = original_quartiles
        
        # Add return predictions
        if 'linear_regression' in self.models:
            return_pred = self.models['linear_regression'].predict(self.X)
            rankings['Predicted_Returns'] = return_pred
        
        # Sort by predicted risk score (higher is better)
        rankings = rankings.sort_values('Predicted_Risk_Score', ascending=False)
        rankings['Rank'] = range(1, len(rankings) + 1)
        
        # Save rankings
        rankings.to_csv('data/fund_rankings.csv', index=False)
        
        print("✓ Fund rankings created and saved")
        print(f"\nTop 5 Recommended Funds:")
        print(rankings.head()[['Rank', 'Scheme_Name', 'Predicted_Risk_Score', 'Risk_Category']].to_string(index=False))
        
        return rankings
    
    def get_best_model(self):
        """Determine the best performing model"""
        best_r2 = -float('inf')
        best_model = None
        
        for category, models in self.model_performance.items():
            for model_name, metrics in models.items():
                if metrics.get('type') == 'regression' and 'r2' in metrics:
                    if metrics['r2'] > best_r2:
                        best_r2 = metrics['r2']
                        best_model = model_name
        
        return best_model
    
    def save_models(self):
        """Save all trained models"""
        print("\nSaving trained models...")
        
        os.makedirs('models', exist_ok=True)
        
        saved_models = []
        for model_name, model in self.models.items():
            try:
                if model_name == 'lstm':
                    # TensorFlow model already saved
                    saved_models.append(f"{model_name} (Keras format)")
                else:
                    # Save sklearn/xgboost models
                    joblib.dump(model, f'models/{model_name}.pkl')
                    saved_models.append(f"{model_name}.pkl")
            except Exception as e:
                print(f"⚠️ Error saving {model_name}: {e}")
        
        # Save model performance metrics
        performance_df = []
        for category, models in self.model_performance.items():
            for model_name, metrics in models.items():
                row = {'category': category, 'model': model_name}
                row.update(metrics)
                performance_df.append(row)
        
        pd.DataFrame(performance_df).to_csv('data/model_performance.csv', index=False)
        
        print(f"✓ Saved {len(saved_models)} models:")
        for model in saved_models:
            print(f"  - {model}")
    
    def run_full_training(self):
        """Execute the complete model training pipeline"""
        print("="*60)
        print("MUTUAL FUND ML MODEL TRAINING PIPELINE")
        print("="*60)
        
        # Step 1: Load data
        if not self.load_processed_data():
            return False
        
        # Step 2: Prepare ML data
        self.prepare_ml_data()
        
        # Step 3: Train traditional models
        self.train_traditional_models()
        
        # Step 4: Train XGBoost models
        self.train_xgboost_models()
        
        # Step 5: Train LSTM model
        self.train_lstm_model()
        
        # Step 6: Generate explanations
        self.generate_model_explanations()
        
        # Step 7: Create fund rankings
        self.create_fund_rankings()
        
        # Step 8: Save all models
        self.save_models()
        
        print("\n" + "="*60)
        print("MODEL TRAINING COMPLETED SUCCESSFULLY!")
        print("="*60)
        
        # Final summary
        self.print_training_summary()
        
        return True
    
    def print_training_summary(self):
        """Print comprehensive training summary"""
        print(f"\nTRAINING SUMMARY:")
        print(f"📊 Dataset: {self.X.shape[0]} funds, {self.X.shape[1]} features")
        print(f"🤖 Models trained: {len(self.models)}")
        print(f"📈 Performance metrics calculated")
        print(f"🎯 Fund rankings generated")
        
        # Best model performance
        if self.model_performance:
            print(f"\n🏆 MODEL PERFORMANCE:")
            for category, models in self.model_performance.items():
                print(f"\n{category.upper()}:")
                for model_name, metrics in models.items():
                    if 'r2' in metrics:
                        print(f"  {model_name}: R² = {metrics['r2']:.3f}")
                    elif 'accuracy' in metrics:
                        print(f"  {model_name}: Accuracy = {metrics['accuracy']:.3f}")
        
        print(f"\n📁 Files generated:")
        output_files = [
            "fund_rankings.csv", "model_performance.csv",
            "rf_feature_importance.csv", "shap_summary.csv"
        ]
        
        for file in output_files:
            if os.path.exists(f'data/{file}'):
                print(f"  ✅ {file}")
        
        model_files = [f for f in os.listdir('models/') if f.endswith('.pkl')] if os.path.exists('models/') else []
        for file in model_files:
            print(f"  ✅ models/{file}")

# Main execution
if __name__ == "__main__":
    print("🤖 Starting Mutual Fund ML Training Pipeline...")
    
    # Check and install missing libraries
    missing_libs = []
    if not LIME_AVAILABLE:
        missing_libs.append("lime")
    
    if missing_libs:
        print(f"⚠️  Missing libraries detected: {missing_libs}")
        print(f"To install: pip install {' '.join(missing_libs)}")
        response = input("Continue without LIME explanations? (y/n): ")
        if response.lower() != 'y':
            print("Exiting. Install missing libraries and try again.")
            exit()
    
    trainer = MutualFundMLTrainer()
    success = trainer.run_full_training()
    
    if success:
        print(f"\n🎉 MODEL TRAINING COMPLETED!")
        print(f"✨ All models trained and saved!")
        print(f"\n📋 Next Steps:")
        print("1. 📊 Build dashboard: python dashboard.py")
        print("2. 🔍 Review fund rankings in data/fund_rankings.csv")
        print("3. 📈 Analyze model performance in data/model_performance.csv")
        print("4. 🎯 Use models for new fund predictions")
    else:
        print("❌ Model training failed!")
        print("Check that feature engineering completed successfully.")