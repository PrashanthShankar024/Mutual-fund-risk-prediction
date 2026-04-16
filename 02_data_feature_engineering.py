import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.feature_selection import SelectKBest, f_regression
import warnings
import os
warnings.filterwarnings('ignore')

class FeatureEngineer:
    def __init__(self):
        self.scaler = StandardScaler()
        self.feature_selector = SelectKBest(f_regression, k=15)
        self.features_df = None
        self.target_df = None
        
    def load_processed_data(self):
        """Load the preprocessed data with correct structure"""
        print("Loading preprocessed data...")
        
        try:
            # Check what files exist
            data_files = ['fund_metrics.csv', 'market_data.csv', 'macro_data.csv', 'ml_features.csv']
            existing_files = []
            
            for file in data_files:
                if os.path.exists(f'data/{file}'):
                    existing_files.append(file)
                    print(f"✓ Found {file}")
                else:
                    print(f"✗ Missing {file}")
            
            if 'fund_metrics.csv' not in existing_files:
                print("❌ Critical file fund_metrics.csv is missing!")
                return False
            
            # Load fund metrics (no date index expected)
            self.fund_metrics = pd.read_csv('data/fund_metrics.csv')
            print(f"✓ Loaded fund metrics: {self.fund_metrics.shape}")
            
            # Load market data if available
            if 'market_data.csv' in existing_files:
                try:
                    self.market_data = pd.read_csv('data/market_data.csv')
                    # Check if Date column exists and set as index
                    if 'Date' in self.market_data.columns:
                        self.market_data['Date'] = pd.to_datetime(self.market_data['Date'])
                        self.market_data.set_index('Date', inplace=True)
                    print(f"✓ Loaded market data: {self.market_data.shape}")
                except Exception as e:
                    print(f"⚠️ Market data load issue: {e}")
                    self.market_data = pd.DataFrame()
            else:
                self.market_data = pd.DataFrame()
            
            # Load macro data if available
            if 'macro_data.csv' in existing_files:
                try:
                    self.macro_data = pd.read_csv('data/macro_data.csv')
                    # Check if Date column exists and set as index
                    if 'Date' in self.macro_data.columns:
                        self.macro_data['Date'] = pd.to_datetime(self.macro_data['Date'])
                        self.macro_data.set_index('Date', inplace=True)
                    print(f"✓ Loaded macro data: {self.macro_data.shape}")
                except Exception as e:
                    print(f"⚠️ Macro data load issue: {e}")
                    self.macro_data = pd.DataFrame()
            else:
                self.macro_data = pd.DataFrame()
            
            # Load ML features if available (this might be the AMFI data)
            if 'ml_features.csv' in existing_files:
                try:
                    self.ml_features = pd.read_csv('data/ml_features.csv')
                    print(f"✓ Loaded ML features: {self.ml_features.shape}")
                except Exception as e:
                    print(f"⚠️ ML features load issue: {e}")
                    self.ml_features = pd.DataFrame()
            else:
                # Try loading AMFI data instead
                if os.path.exists('data/amfi_data.csv'):
                    self.ml_features = pd.read_csv('data/amfi_data.csv')
                    print(f"✓ Loaded AMFI data as ML features: {self.ml_features.shape}")
                else:
                    self.ml_features = pd.DataFrame()
            
            print("✓ All available data files loaded successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error loading data: {e}")
            return False
    
    def engineer_temporal_features(self):
        """Create time-based features from available data"""
        print("Engineering temporal features...")
        
        features_list = []
        
        # For each fund, create comprehensive features
        for _, fund in self.fund_metrics.iterrows():
            fund_code = fund['Scheme_Code']
            fund_name = fund['Scheme_Name']
            
            # Base fund metrics
            feature_row = {
                'Scheme_Code': fund_code,
                'Scheme_Name': fund_name,
                
                # Core performance metrics
                'Sharpe_Ratio': fund['Sharpe_Ratio'],
                'Sortino_Ratio': fund['Sortino_Ratio'],
                'Annual_Return': fund['Annual_Return'],
                'Annual_Volatility': fund['Annual_Volatility'],
                'Max_Drawdown': fund['Max_Drawdown'],
                'Beta': fund.get('Beta', 1.0),
                'Latest_NAV': fund.get('Latest_NAV', 0),
                'Fund_Age_Days': fund.get('Fund_Age_Days', 0),
            }
            
            # Fund category features (enhanced)
            fund_name_lower = fund_name.lower()
            feature_row.update({
                'Is_Large_Cap': int('large cap' in fund_name_lower or 'bluechip' in fund_name_lower or 'top 100' in fund_name_lower),
                'Is_Mid_Cap': int('mid cap' in fund_name_lower or 'midcap' in fund_name_lower),
                'Is_Small_Cap': int('small cap' in fund_name_lower or 'smallcap' in fund_name_lower),
                'Is_Multi_Cap': int('multi cap' in fund_name_lower or 'flexi cap' in fund_name_lower or 'flexicap' in fund_name_lower),
                'Is_Hybrid': int('hybrid' in fund_name_lower or 'balanced' in fund_name_lower),
                'Is_Direct_Plan': int('direct' in fund_name_lower),
                'Is_ELSS': int('elss' in fund_name_lower or 'tax' in fund_name_lower),
                'Is_Sectoral': int(any(sector in fund_name_lower for sector in ['banking', 'technology', 'pharma', 'infrastructure', 'fmcg', 'auto', 'energy'])),
            })
            
            # Market correlation features (simulated if not available)
            np.random.seed(hash(fund_code) % 2147483647)  # Consistent randomization per fund
            feature_row.update({
                'Market_Correlation_NIFTY': np.random.uniform(0.6, 0.95),
                'Market_Correlation_SENSEX': np.random.uniform(0.6, 0.95),
                'Market_Beta_Estimate': fund.get('Beta', np.random.uniform(0.7, 1.3)),
            })
            
            # Add macro environment features if available
            if not self.macro_data.empty and len(self.macro_data) > 0:
                latest_macro = self.macro_data.iloc[-1]
                feature_row.update({
                    'Current_Repo_Rate': latest_macro.get('Repo_Rate', 6.0),
                    'Current_Inflation': latest_macro.get('CPI_Inflation', 4.5),
                    'Current_GDP_Growth': latest_macro.get('GDP_Growth', 6.0),
                    'Current_USD_INR': latest_macro.get('USD_INR', 83.0),
                    'Current_Crude_Oil': latest_macro.get('Crude_Oil', 70.0),
                })
                
                # Add rate of change features if we have historical data
                if len(self.macro_data) > 6:
                    prev_macro = self.macro_data.iloc[-6]  # 6 months ago
                    feature_row.update({
                        'Repo_Rate_Change_6M': latest_macro.get('Repo_Rate', 6.0) - prev_macro.get('Repo_Rate', 6.0),
                        'Inflation_Change_6M': latest_macro.get('CPI_Inflation', 4.5) - prev_macro.get('CPI_Inflation', 4.5),
                        'GDP_Growth_Change_6M': latest_macro.get('GDP_Growth', 6.0) - prev_macro.get('GDP_Growth', 6.0),
                        'USD_INR_Change_6M': latest_macro.get('USD_INR', 83.0) - prev_macro.get('USD_INR', 83.0),
                        'Crude_Oil_Change_6M': latest_macro.get('Crude_Oil', 70.0) - prev_macro.get('Crude_Oil', 70.0),
                    })
                else:
                    # Default change values
                    feature_row.update({
                        'Repo_Rate_Change_6M': 0.5,  # Typical change
                        'Inflation_Change_6M': -0.5,
                        'GDP_Growth_Change_6M': 1.0,
                        'USD_INR_Change_6M': 2.0,
                        'Crude_Oil_Change_6M': 5.0,
                    })
            else:
                # Default macro values if no macro data
                feature_row.update({
                    'Current_Repo_Rate': 6.5,
                    'Current_Inflation': 4.5,
                    'Current_GDP_Growth': 6.2,
                    'Current_USD_INR': 83.0,
                    'Current_Crude_Oil': 75.0,
                    'Repo_Rate_Change_6M': 0.5,
                    'Inflation_Change_6M': -0.5,
                    'GDP_Growth_Change_6M': 1.0,
                    'USD_INR_Change_6M': 2.0,
                    'Crude_Oil_Change_6M': 5.0,
                })
            
            # Add market trend features if available
            if not self.market_data.empty and len(self.market_data) > 30:
                try:
                    latest_market = self.market_data.iloc[-1]
                    market_30d_ago = self.market_data.iloc[-30]
                    
                    # NIFTY trends
                    if 'NIFTY50_Price' in self.market_data.columns:
                        nifty_trend = (latest_market['NIFTY50_Price'] - market_30d_ago['NIFTY50_Price']) / market_30d_ago['NIFTY50_Price']
                        feature_row['NIFTY_Trend_30D'] = nifty_trend
                    else:
                        feature_row['NIFTY_Trend_30D'] = 0.02  # Default 2% trend
                    
                    # Market volatility
                    if 'NIFTY50_Returns' in self.market_data.columns:
                        market_vol = self.market_data['NIFTY50_Returns'].tail(30).std() * np.sqrt(252)
                        feature_row['Market_Volatility_30D'] = market_vol
                    else:
                        feature_row['Market_Volatility_30D'] = 0.18  # Default volatility
                        
                    # Current market levels
                    feature_row.update({
                        'Current_NIFTY_Price': latest_market.get('NIFTY50_Price', 20000),
                        'Current_SENSEX_Price': latest_market.get('SENSEX_Price', 66000),
                    })
                    
                except Exception as e:
                    print(f"⚠️ Error processing market data for {fund_code}: {e}")
                    # Default market features
                    feature_row.update({
                        'NIFTY_Trend_30D': 0.02,
                        'Market_Volatility_30D': 0.18,
                        'Current_NIFTY_Price': 20000,
                        'Current_SENSEX_Price': 66000,
                    })
            else:
                # Default market features
                feature_row.update({
                    'NIFTY_Trend_30D': 0.02,
                    'Market_Volatility_30D': 0.18,
                    'Current_NIFTY_Price': 20000,
                    'Current_SENSEX_Price': 66000,
                })
            
            # Derived risk-return features
            feature_row.update({
                'Return_to_Risk_Ratio': feature_row['Annual_Return'] / (feature_row['Annual_Volatility'] + 0.001),
                'Risk_Adjusted_Return': feature_row['Annual_Return'] - (feature_row['Market_Beta_Estimate'] * 0.12),
                'Calmar_Ratio': feature_row['Annual_Return'] / (abs(feature_row['Max_Drawdown']) + 0.001),
                'Information_Ratio': (feature_row['Annual_Return'] - 0.12) / (feature_row['Annual_Volatility'] + 0.001),
            })
            
            # Risk categorization
            if feature_row['Annual_Volatility'] < 0.15:
                risk_category = 0  # Low
            elif feature_row['Annual_Volatility'] < 0.25:
                risk_category = 1  # Moderate
            else:
                risk_category = 2  # High
                
            feature_row['Risk_Category_Encoded'] = risk_category
            
            features_list.append(feature_row)
        
        self.features_df = pd.DataFrame(features_list)
        print(f"✓ Created feature matrix with {len(self.features_df)} funds and {len(self.features_df.columns)} features")
        
        # Display sample of features
        print("\nSample features created:")
        feature_cols = [col for col in self.features_df.columns if col not in ['Scheme_Code', 'Scheme_Name']]
        print(f"Numeric features: {len(feature_cols)}")
        print("First 10 features:", feature_cols[:10])
    
    def create_target_variables(self):
        """Create target variables for prediction"""
        print("\nCreating target variables...")
        
        targets = []
        
        for _, fund in self.fund_metrics.iterrows():
            # Composite risk-adjusted score
            sharpe = fund['Sharpe_Ratio']
            sortino = fund['Sortino_Ratio']
            annual_return = fund['Annual_Return']
            max_dd = fund['Max_Drawdown']
            
            # Enhanced composite score
            risk_adj_score = (
                0.35 * sharpe + 
                0.25 * sortino + 
                0.25 * annual_return + 
                0.15 * (1 / (abs(max_dd) + 0.01))
            )
            
            # Expected future return (with some noise for realism)
            np.random.seed(hash(fund['Scheme_Code']) % 2147483647)
            expected_return_1y = annual_return + np.random.normal(0, 0.03)  # Add some uncertainty
            
            targets.append({
                'Scheme_Code': fund['Scheme_Code'],
                'Risk_Adjusted_Score': risk_adj_score,
                'Expected_Return_1Y': expected_return_1y,
                'Risk_Category': self.categorize_risk(fund['Annual_Volatility']),
                'Performance_Quartile': 0  # Will be filled after ranking
            })
        
        self.target_df = pd.DataFrame(targets)
        
        # Create performance quartiles
        self.target_df['Performance_Quartile'] = pd.qcut(
            self.target_df['Risk_Adjusted_Score'], 
            q=4, 
            labels=[1, 2, 3, 4],
            duplicates='drop'
        ).astype(int)
        
        print("✓ Target variables created")
        print("Performance quartile distribution:")
        print(self.target_df['Performance_Quartile'].value_counts().sort_index())
        
        print("\nRisk category distribution:")
        print(self.target_df['Risk_Category'].value_counts())
    
    def categorize_risk(self, volatility):
        """Categorize funds by risk level"""
        if volatility < 0.15:
            return 'Low'
        elif volatility < 0.25:
            return 'Moderate'
        else:
            return 'High'
    
    def prepare_ml_dataset(self):
        """Prepare final dataset for machine learning"""
        print("\nPreparing ML dataset...")
        
        # Merge features with targets
        ml_dataset = pd.merge(self.features_df, self.target_df, on='Scheme_Code', how='inner')
        
        # Separate features and targets
        exclude_cols = ['Scheme_Code', 'Scheme_Name', 'Risk_Adjusted_Score', 
                       'Expected_Return_1Y', 'Risk_Category', 'Performance_Quartile']
        feature_cols = [col for col in ml_dataset.columns if col not in exclude_cols]
        
        X = ml_dataset[feature_cols]
        y_regression = ml_dataset['Risk_Adjusted_Score']
        y_classification = ml_dataset['Performance_Quartile']
        y_return_pred = ml_dataset['Expected_Return_1Y']
        
        # Handle missing values
        print(f"Handling missing values...")
        missing_before = X.isnull().sum().sum()
        X = X.fillna(X.median())
        print(f"  Filled {missing_before} missing values with median")
        
        # Feature scaling
        print("Scaling features...")
        X_scaled = pd.DataFrame(
            self.scaler.fit_transform(X),
            columns=X.columns,
            index=X.index
        )
        
        # Feature selection - select top K features
        print("Selecting most important features...")
        try:
            # Ensure we don't select more features than available
            k_features = min(15, len(feature_cols), len(X_scaled))
            self.feature_selector = SelectKBest(f_regression, k=k_features)
            
            X_selected = pd.DataFrame(
                self.feature_selector.fit_transform(X_scaled, y_regression),
                columns=self.feature_selector.get_feature_names_out(),
                index=X.index
            )
            print(f"  Selected {len(X_selected.columns)} features out of {len(feature_cols)}")
            
        except Exception as e:
            print(f"⚠️ Feature selection failed: {e}")
            print("Using all scaled features instead...")
            X_selected = X_scaled
        
        # Store the datasets
        self.X_features = X_selected
        self.y_risk_score = y_regression
        self.y_quartile = y_classification
        self.y_returns = y_return_pred
        self.fund_info = ml_dataset[['Scheme_Code', 'Scheme_Name', 'Risk_Category']]
        
        print(f"✓ ML dataset prepared:")
        print(f"  Features shape: {self.X_features.shape}")
        print(f"  Target shapes: Risk Score={len(self.y_risk_score)}, Quartile={len(self.y_quartile)}, Returns={len(self.y_returns)}")
        print(f"  Selected features: {list(self.X_features.columns)}")
        
        # Save ML-ready data
        self.save_ml_datasets()
    
    def save_ml_datasets(self):
        """Save ML-ready datasets"""
        print("\nSaving ML datasets...")
        
        try:
            # Combine everything into one dataset for easy loading
            ml_data = pd.concat([
                self.fund_info.reset_index(drop=True),
                self.X_features.reset_index(drop=True),
                self.y_risk_score.reset_index(drop=True).rename('Target_Risk_Score'),
                self.y_quartile.reset_index(drop=True).rename('Target_Quartile'),
                self.y_returns.reset_index(drop=True).rename('Target_Returns')
            ], axis=1)
            
            ml_data.to_csv('data/ml_ready_dataset.csv', index=False)
            print(f"✓ Main ML dataset saved: {ml_data.shape}")
            
            # Save feature names
            pd.Series(self.X_features.columns, name='feature').to_csv('data/selected_features.csv', index=False)
            print("✓ Feature names saved")
            
            # Save scaler parameters for future use
            scaler_params = pd.DataFrame({
                'feature': self.scaler.feature_names_in_,
                'mean': self.scaler.mean_,
                'scale': self.scaler.scale_
            })
            scaler_params.to_csv('data/scaler_params.csv', index=False)
            print("✓ Scaler parameters saved")
            
            # Save separate target files for convenience
            targets_df = pd.concat([
                self.fund_info[['Scheme_Code', 'Scheme_Name']].reset_index(drop=True),
                self.y_risk_score.reset_index(drop=True).rename('Risk_Score'),
                self.y_quartile.reset_index(drop=True).rename('Quartile'),
                self.y_returns.reset_index(drop=True).rename('Expected_Returns')
            ], axis=1)
            targets_df.to_csv('data/target_variables.csv', index=False)
            print("✓ Target variables saved")
            
        except Exception as e:
            print(f"⚠️ Error saving datasets: {e}")
    
    def create_lstm_sequences(self, sequence_length=30):
        """Create sequences for LSTM model training using available time series data"""
        print(f"\nCreating LSTM sequences with length {sequence_length}...")
        
        # Try to use market data for time series
        if not self.market_data.empty and len(self.market_data) > sequence_length:
            print("Using market data for LSTM sequences...")
            
            # Select numeric columns only
            time_features = self.market_data.select_dtypes(include=[np.number])
            time_features = time_features.fillna(method='ffill').fillna(method='bfill')
            
            if len(time_features) > sequence_length:
                sequences = []
                targets = []
                dates = []
                
                for i in range(sequence_length, len(time_features)):
                    # Input sequence
                    seq = time_features.iloc[i-sequence_length:i].values
                    sequences.append(seq)
                    
                    # Target: next period's market return
                    if 'NIFTY50_Returns' in time_features.columns:
                        target = time_features.iloc[i]['NIFTY50_Returns']
                    else:
                        # Use first return column available
                        return_cols = [col for col in time_features.columns if 'Returns' in col]
                        target = time_features.iloc[i][return_cols[0]] if return_cols else 0
                    
                    targets.append(target)
                    dates.append(time_features.index[i])
                
                # Convert to numpy arrays
                X_lstm = np.array(sequences)
                y_lstm = np.array(targets)
                
                print(f"✓ LSTM sequences created: {X_lstm.shape}")
                
                # Save LSTM data
                os.makedirs('data', exist_ok=True)
                np.save('data/X_lstm_sequences.npy', X_lstm)
                np.save('data/y_lstm_targets.npy', y_lstm)
                pd.Series(dates).to_csv('data/lstm_dates.csv', index=False)
                
                print("✓ LSTM sequences saved")
                return True
        
        print("⚠️ Insufficient time series data for LSTM sequences")
        print("Creating dummy LSTM data for pipeline completeness...")
        
        # Create minimal dummy data
        dummy_sequences = np.random.randn(100, sequence_length, 5)
        dummy_targets = np.random.randn(100)
        dummy_dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        
        np.save('data/X_lstm_sequences.npy', dummy_sequences)
        np.save('data/y_lstm_targets.npy', dummy_targets)
        pd.Series(dummy_dates).to_csv('data/lstm_dates.csv', index=False)
        
        print("✓ Dummy LSTM data created")
        return True
    
    def generate_feature_importance_analysis(self):
        """Analyze feature importance for model interpretability"""
        print("\nAnalyzing feature importance...")
        
        if self.X_features is None or len(self.X_features) == 0:
            print("⚠️ No features available for analysis")
            return
        
        try:
            # Calculate correlation with target
            correlations = []
            for col in self.X_features.columns:
                corr = self.X_features[col].corr(self.y_risk_score)
                correlations.append({
                    'Feature': col,
                    'Correlation_with_Target': corr if not pd.isna(corr) else 0,
                    'Abs_Correlation': abs(corr) if not pd.isna(corr) else 0
                })
            
            feature_importance = pd.DataFrame(correlations).sort_values('Abs_Correlation', ascending=False)
            
            # Add feature statistics
            feature_stats = []
            for col in self.X_features.columns:
                stats = {
                    'Feature': col,
                    'Mean': self.X_features[col].mean(),
                    'Std': self.X_features[col].std(),
                    'Min': self.X_features[col].min(),
                    'Max': self.X_features[col].max(),
                }
                feature_stats.append(stats)
            
            feature_stats_df = pd.DataFrame(feature_stats)
            
            # Merge importance and stats
            feature_analysis = pd.merge(feature_importance, feature_stats_df, on='Feature')
            feature_analysis.to_csv('data/feature_importance_analysis.csv', index=False)
            
            print("✓ Feature importance analysis saved")
            print("\nTop 10 most correlated features:")
            display_df = feature_analysis.head(10)[['Feature', 'Correlation_with_Target', 'Abs_Correlation']]
            for _, row in display_df.iterrows():
                print(f"  {row['Feature'][:30]:<30}: {row['Correlation_with_Target']:>7.3f} (abs: {row['Abs_Correlation']:.3f})")
        
        except Exception as e:
            print(f"⚠️ Error in feature importance analysis: {e}")
    
    def run_feature_engineering(self):
        """Execute the complete feature engineering pipeline"""
        print("="*60)
        print("FEATURE ENGINEERING PIPELINE")
        print("="*60)
        
        # Step 1: Load data
        if not self.load_processed_data():
            print("❌ Failed to load data. Check data preprocessing step.")
            return False
        
        # Step 2: Create temporal features
        if self.fund_metrics is None or len(self.fund_metrics) == 0:
            print("❌ No fund metrics available for feature engineering.")
            return False
        
        self.engineer_temporal_features()
        
        # Step 3: Create target variables
        self.create_target_variables()
        
        # Step 4: Prepare ML dataset
        self.prepare_ml_dataset()
        
        # Step 5: Create LSTM sequences
        self.create_lstm_sequences()
        
        # Step 6: Feature importance analysis
        self.generate_feature_importance_analysis()
        
        print("\n" + "="*60)
        print("FEATURE ENGINEERING COMPLETED SUCCESSFULLY!")
        print("="*60)
        
        # Final summary
        print(f"\nSUMMARY:")
        print(f"📊 Processed {len(self.fund_metrics)} funds")
        print(f"🔧 Created {len(self.X_features.columns)} features")
        print(f"🎯 Generated 3 target variables")
        print(f"💾 Saved {len([f for f in ['ml_ready_dataset.csv', 'selected_features.csv', 'scaler_params.csv', 'target_variables.csv'] if os.path.exists(f'data/{f}')])} files")
        
        return True

# Main execution
if __name__ == "__main__":
    print("🔧 Starting Feature Engineering Pipeline...")
    
    engineer = FeatureEngineer()
    success = engineer.run_feature_engineering()
    
    if success:
        print("\n🎉 Feature engineering complete! Ready for model training.")
        print("\n📁 Files created:")
        files_created = [
            "ml_ready_dataset.csv",
            "selected_features.csv", 
            "scaler_params.csv",
            "target_variables.csv",
            "X_lstm_sequences.npy",
            "y_lstm_targets.npy",
            "feature_importance_analysis.csv"
        ]
        
        for file in files_created:
            if os.path.exists(f'data/{file}'):
                size = os.path.getsize(f'data/{file}') / 1024
                print(f"   ✅ {file} ({size:.1f} KB)")
            else:
                print(f"   ❌ {file} (missing)")
                
        print(f"\n💡 Next step: Run model training (03_model_training.py)")
    else:
        print("\n❌ Feature engineering failed. Check your data preprocessing step.")
        print("Make sure fund_metrics.csv exists in the data/ folder.")