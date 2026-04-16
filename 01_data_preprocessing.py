# # # 01_data_preprocessing.py

# # import pandas as pd
# # import requests
# # from io import StringIO
# # import yfinance as yf
# # import os

# # print("Libraries imported successfully.")

# # # --- 1. Fetch Mutual Fund NAV Data ---
# # print("Fetching AMFI NAV data...")
# # amfi_url = "https://www.amfiindia.com/spages/NAVAll.txt"

# # try:
# #     response = requests.get(amfi_url)
# #     response.raise_for_status()  # Raise an exception for bad status codes
# #     content = response.text
    
# #     # The data is semi-colon delimited and may have header lines to skip
# #     data_lines = content.strip().split('\n')
# #     data_start_index = 0
# #     for i, line in enumerate(data_lines):
# #         if ';' in line and "Scheme Code" not in line: # Find first data line
# #             data_start_index = i
# #             break
            
# #     # Read the data into a pandas DataFrame
# #     df_amfi = pd.read_csv(
# #         StringIO('\n'.join(data_lines[data_start_index:])),
# #         sep=';',
# #         header=None,
# #         usecols=[0, 3, 4, 5], # Only load Scheme Code, Scheme Name, NAV, Date
# #         names=['Scheme_Code', 'Scheme_Name', 'NAV', 'Date']
# #     )
# #     print("Successfully loaded AMFI data.")
# #     print(df_amfi.head())

# # except Exception as e:
# #     print(f"Failed to load AMFI data: {e}")

# # # --- 2. Fetch Market Index Data (Robust Version) ---
# # print("\nFetching market data...")
# # tickers = {'NIFTY50': '^NSEI', 'SENSEX': '^BSESN'}
# # df_market_list = []

# # try:
# #     for name, ticker in tickers.items():
# #         # Download data for each ticker individually
# #         data = yf.download(ticker, period="10y", interval="1d")
        
# #         if not data.empty:
# #             # Keep only the 'Adj Close' column and rename it
# #             df_market_list.append(data[['Adj Close']].rename(columns={'Adj Close': name}))
# #         else:
# #             print(f"Warning: No data returned for ticker {ticker}. Skipping.")
    
# #     # Combine the individual DataFrames into one, only if we have data
# #     if df_market_list:
# #         df_market = pd.concat(df_market_list, axis=1)
# #         print("Successfully downloaded market data.")
# #         print(df_market.head())
# #     else:
# #         print("Could not download any market data.")

# # except Exception as e:
# #     print(f"An error occurred while fetching market data: {e}")


# # 01_data_preprocessing_fixed.py

# # 01_data_preprocessing_fixed.py

# import pandas as pd
# import numpy as np
# import requests
# from io import StringIO
# import yfinance as yf
# import os
# from datetime import datetime, timedelta
# import time
# import warnings
# warnings.filterwarnings('ignore')

# print("Libraries imported successfully.")

# class MutualFundDataProcessor:
#     def __init__(self):
#         self.df_amfi = None
#         self.df_market = None
#         self.df_macro = None
#         self.processed_data = None
        
#     def fetch_amfi_data(self, save_to_file=True):
#         """Fetch and process AMFI NAV data with improved error handling"""
#         print("Fetching AMFI NAV data...")
#         amfi_url = "https://www.amfiindia.com/spages/NAVAll.txt"
        
#         try:
#             headers = {
#                 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
#             }
#             response = requests.get(amfi_url, headers=headers, timeout=30)
#             response.raise_for_status()
#             content = response.text
            
#             # Parse the AMFI data structure
#             lines = content.strip().split('\n')
#             processed_lines = []
            
#             for line in lines:
#                 # Skip header lines and category lines
#                 if (line.strip() and ';' in line and 
#                     not any(skip_word in line.upper() for skip_word in 
#                            ['SCHEME CODE', 'OPEN ENDED', 'CLOSE ENDED', 'INTERVAL', 'FUND']) and
#                     line.count(';') >= 5):
#                     processed_lines.append(line)
            
#             if not processed_lines:
#                 raise ValueError("No valid data lines found in AMFI response")
            
#             # Create DataFrame with proper column handling
#             df_list = []
#             for line in processed_lines:
#                 parts = line.split(';')
#                 if len(parts) >= 6:
#                     # Check if NAV is numeric
#                     try:
#                         nav_value = float(parts[4].strip())
#                         df_list.append({
#                             'Scheme_Code': parts[0].strip(),
#                             'ISIN_Div_Payout': parts[1].strip() if len(parts) > 1 else '',
#                             'ISIN_Div_Reinvest': parts[2].strip() if len(parts) > 2 else '',
#                             'Scheme_Name': parts[3].strip() if len(parts) > 3 else '',
#                             'NAV': nav_value,
#                             'Date': parts[5].strip() if len(parts) > 5 else ''
#                         })
#                     except ValueError:
#                         continue  # Skip invalid NAV values
            
#             self.df_amfi = pd.DataFrame(df_list)
            
#             # Clean and process the data
#             self.df_amfi['Date'] = pd.to_datetime(self.df_amfi['Date'], format='%d-%b-%Y', errors='coerce')
            
#             # Remove rows with invalid Date
#             self.df_amfi = self.df_amfi.dropna(subset=['Date'])
            
#             # Filter for equity funds - make it less restrictive
#             equity_keywords = ['equity', 'growth', 'cap', 'hybrid', 'dividend', 'flexi', 'multi', 'value', 'contra']
#             # Also exclude debt-only funds
#             exclude_keywords = ['liquid', 'money market', 'overnight', 'ultra short', 'treasury']
            
#             # Apply filters
#             include_mask = self.df_amfi['Scheme_Name'].str.lower().str.contains('|'.join(equity_keywords), na=False)
#             exclude_mask = self.df_amfi['Scheme_Name'].str.lower().str.contains('|'.join(exclude_keywords), na=False)
            
#             self.df_amfi = self.df_amfi[include_mask & ~exclude_mask]
            
#             # Keep only recent data (last 3 years) for performance
#             cutoff_date = datetime.now() - timedelta(days=1095)
#             self.df_amfi = self.df_amfi[self.df_amfi['Date'] >= cutoff_date]
            
#             print(f"Successfully processed {len(self.df_amfi)} mutual fund records.")
#             print(f"Unique funds: {self.df_amfi['Scheme_Code'].nunique()}")
#             print("Sample data:")
#             print(self.df_amfi.head())
            
#             if save_to_file:
#                 os.makedirs('data', exist_ok=True)
#                 self.df_amfi.to_csv('data/amfi_data.csv', index=False)
#                 print("AMFI data saved to data/amfi_data.csv")
                
#         except Exception as e:
#             print(f"Failed to fetch AMFI data: {e}")
#             # Try to load from backup file
#             try:
#                 self.df_amfi = pd.read_csv('data/amfi_data.csv')
#                 self.df_amfi['Date'] = pd.to_datetime(self.df_amfi['Date'])
#                 print("Loaded AMFI data from backup file.")
#             except:
#                 print("No backup file available. Creating sample data...")
#                 self.create_sample_amfi_data()
    
#     def fetch_market_data(self, period="3y"):
#         """Fetch market index data with fixed yfinance handling"""
#         print("\nFetching market index data...")
        
#         tickers = {
#             'NIFTY50': '^NSEI',
#             'SENSEX': '^BSESN',
#         }
        
#         market_data = {}
        
#         for name, ticker in tickers.items():
#             try:
#                 print(f"Downloading {name}...")
                
#                 # Download with auto_adjust=True to get adjusted close directly
#                 data = yf.download(ticker, period=period, auto_adjust=True, progress=False)
                
#                 if not data.empty:
#                     # Use 'Close' column (which is adjusted when auto_adjust=True)
#                     close_col = 'Close'
#                     if close_col not in data.columns:
#                         # Fallback to other column names
#                         close_col = data.columns[0] if len(data.columns) > 0 else None
                    
#                     if close_col:
#                         # Calculate returns and other metrics
#                         prices = data[close_col].dropna()
#                         returns = prices.pct_change().dropna()
#                         volatility = returns.rolling(window=30).std() * np.sqrt(252)
                        
#                         market_df = pd.DataFrame({
#                             f'{name}_Price': prices,
#                             f'{name}_Returns': returns,
#                             f'{name}_Volatility': volatility
#                         })
                        
#                         market_data[name] = market_df
#                         print(f"✓ {name} data downloaded successfully. Shape: {market_df.shape}")
#                     else:
#                         print(f"✗ No price column found for {name}")
#                 else:
#                     print(f"✗ No data returned for {name}")
                    
#                 time.sleep(1)  # Rate limiting
                
#             except Exception as e:
#                 print(f"Error downloading {name}: {e}")
        
#         if market_data:
#             # Combine all market data
#             self.df_market = pd.concat(market_data.values(), axis=1)
#             self.df_market.index.name = 'Date'
            
#             # Forward fill missing values
#             self.df_market = self.df_market.fillna(method='ffill')
            
#             print(f"Combined market data shape: {self.df_market.shape}")
#             print("\nMarket data sample:")
#             print(self.df_market.head())
            
#             # Save market data
#             os.makedirs('data', exist_ok=True)
#             self.df_market.to_csv('data/market_data.csv')
#         else:
#             print("Failed to download any market data. Creating sample data...")
#             self.create_sample_market_data()
    
#     def create_sample_market_data(self):
#         """Create sample market data if yfinance fails"""
#         print("Creating sample market data...")
        
#         date_range = pd.date_range(start='2022-01-01', end=datetime.now(), freq='D')
        
#         # Simulate market data with realistic patterns
#         np.random.seed(42)
#         n_days = len(date_range)
        
#         # NIFTY simulation
#         nifty_prices = [18000]  # Starting price
#         for i in range(1, n_days):
#             daily_return = np.random.normal(0.0005, 0.015)  # ~12% annual return, 15% volatility
#             new_price = nifty_prices[-1] * (1 + daily_return)
#             nifty_prices.append(new_price)
        
#         nifty_returns = pd.Series(nifty_prices).pct_change()
#         nifty_volatility = nifty_returns.rolling(30).std() * np.sqrt(252)
        
#         # SENSEX simulation (correlated with NIFTY)
#         sensex_returns = nifty_returns * np.random.uniform(0.8, 1.2, n_days) + np.random.normal(0, 0.005, n_days)
#         sensex_prices = [60000]  # Starting price
#         for ret in sensex_returns[1:]:
#             sensex_prices.append(sensex_prices[-1] * (1 + ret))
        
#         sensex_volatility = pd.Series(sensex_returns).rolling(30).std() * np.sqrt(252)
        
#         self.df_market = pd.DataFrame({
#             'NIFTY50_Price': nifty_prices,
#             'NIFTY50_Returns': nifty_returns,
#             'NIFTY50_Volatility': nifty_volatility,
#             'SENSEX_Price': sensex_prices,
#             'SENSEX_Returns': sensex_returns,
#             'SENSEX_Volatility': sensex_volatility
#         }, index=date_range)
        
#         self.df_market = self.df_market.fillna(method='ffill')
#         print(f"Sample market data created with shape: {self.df_market.shape}")
    
#     def create_sample_amfi_data(self):
#         """Create sample AMFI data for testing"""
#         print("Creating sample AMFI data...")
        
#         date_range = pd.date_range(start='2022-01-01', end=datetime.now(), freq='D')
#         schemes = [
#             ('MF001', 'ABC Large Cap Equity Fund - Direct Plan - Growth'),
#             ('MF002', 'XYZ Mid Cap Fund - Regular Plan - Growth'),
#             ('MF003', 'DEF Small Cap Growth Fund - Direct Plan'),
#             ('MF004', 'GHI Flexi Cap Fund - Regular Plan - Growth'),
#             ('MF005', 'JKL Hybrid Equity Fund - Direct Plan - Growth'),
#             ('MF006', 'MNO Multi Cap Fund - Regular Plan'),
#             ('MF007', 'PQR Large Cap Value Fund - Direct Plan'),
#             ('MF008', 'STU Banking & Financial Services Fund'),
#             ('MF009', 'VWX Technology Fund - Direct Plan'),
#             ('MF010', 'YZ Infrastructure Fund - Growth')
#         ]
        
#         sample_data = []
#         np.random.seed(42)
        
#         for code, name in schemes:
#             base_nav = np.random.uniform(10, 50)
#             daily_return_mean = np.random.uniform(-0.001, 0.001)
#             daily_volatility = np.random.uniform(0.01, 0.025)
            
#             nav_series = [base_nav]
#             for i in range(1, len(date_range)):
#                 daily_return = np.random.normal(daily_return_mean, daily_volatility)
#                 new_nav = nav_series[-1] * (1 + daily_return)
#                 nav_series.append(max(new_nav, 1))  # Ensure positive NAV
            
#             for date, nav in zip(date_range, nav_series):
#                 sample_data.append({
#                     'Scheme_Code': code,
#                     'Scheme_Name': name,
#                     'NAV': round(nav, 4),
#                     'Date': date,
#                     'ISIN_Div_Payout': f'INF{code}01DV0',
#                     'ISIN_Div_Reinvest': f'INF{code}01RV0'
#                 })
        
#         self.df_amfi = pd.DataFrame(sample_data)
#         print(f"Sample AMFI data created with {len(self.df_amfi)} records for {len(schemes)} funds")
    
#     def fetch_macro_data(self):
#         """Fetch macroeconomic indicators"""
#         print("\nCreating macroeconomic indicators...")
        
#         # Create realistic macro data based on Indian economic trends
#         date_range = pd.date_range(start='2022-01-01', end=datetime.now(), freq='M')
#         n_periods = len(date_range)
        
#         # Set random seed for reproducibility
#         np.random.seed(42)
        
#         # Base values with realistic trends
#         repo_rates = []
#         inflation_rates = []
#         gdp_growth = []
#         usd_inr = []
#         crude_oil = []
        
#         # Starting values
#         repo_base = 5.5
#         inflation_base = 4.5
#         gdp_base = 6.0
#         usd_base = 75.0
#         crude_base = 70.0
        
#         for i in range(n_periods):
#             # Add trends and seasonality
#             trend_factor = i / n_periods
#             seasonal_factor = np.sin(2 * np.pi * i / 12) * 0.5
            
#             # Repo rate: generally increasing trend
#             repo = repo_base + trend_factor * 2 + seasonal_factor + np.random.normal(0, 0.3)
#             repo_rates.append(np.clip(repo, 3, 8))
            
#             # Inflation: volatile with cycles
#             inflation = inflation_base + seasonal_factor * 2 + np.random.normal(0, 1.5)
#             inflation_rates.append(np.clip(inflation, 0, 10))
            
#             # GDP growth: declining then recovering
#             gdp = gdp_base + np.sin(trend_factor * np.pi) * 3 + np.random.normal(0, 1)
#             gdp_growth.append(np.clip(gdp, -2, 12))
            
#             # USD-INR: generally weakening rupee
#             usd = usd_base + trend_factor * 8 + np.random.normal(0, 2)
#             usd_inr.append(np.clip(usd, 65, 85))
            
#             # Crude oil: volatile
#             crude = crude_base + np.random.normal(0, 20) + seasonal_factor * 10
#             crude_oil.append(np.clip(crude, 40, 120))
        
#         self.df_macro = pd.DataFrame({
#             'Repo_Rate': repo_rates,
#             'CPI_Inflation': inflation_rates,
#             'GDP_Growth': gdp_growth,
#             'USD_INR': usd_inr,
#             'Crude_Oil': crude_oil
#         }, index=date_range)
        
#         self.df_macro.index.name = 'Date'
#         print("Macroeconomic data created:")
#         print(self.df_macro.head())
    
#     def calculate_fund_metrics(self):
#         """Calculate risk-adjusted metrics for mutual funds"""
#         if self.df_amfi is None:
#             print("No AMFI data available for metric calculation.")
#             return
        
#         print("\nCalculating fund performance metrics...")
        
#         # Group by scheme and calculate metrics
#         fund_metrics = []
        
#         for scheme_code in self.df_amfi['Scheme_Code'].unique():
#             scheme_data = self.df_amfi[self.df_amfi['Scheme_Code'] == scheme_code].copy()
#             scheme_data = scheme_data.sort_values('Date')
            
#             if len(scheme_data) < 30:  # Need minimum data points
#                 continue
            
#             # Calculate returns
#             scheme_data = scheme_data.set_index('Date')
#             scheme_data['Returns'] = scheme_data['NAV'].pct_change().dropna()
            
#             if len(scheme_data['Returns']) < 10 or scheme_data['Returns'].std() == 0:
#                 continue
            
#             # Calculate metrics
#             returns_series = scheme_data['Returns'].dropna()
#             annual_return = returns_series.mean() * 252
#             annual_volatility = returns_series.std() * np.sqrt(252)
            
#             # Risk-free rate (current Indian context ~6%)
#             risk_free_rate = 0.06
            
#             # Sharpe Ratio
#             sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
            
#             # Sortino Ratio (downside deviation)
#             downside_returns = returns_series[returns_series < 0]
#             if len(downside_returns) > 0:
#                 downside_deviation = downside_returns.std() * np.sqrt(252)
#                 sortino_ratio = (annual_return - risk_free_rate) / downside_deviation if downside_deviation > 0 else 0
#             else:
#                 sortino_ratio = sharpe_ratio
            
#             # Maximum Drawdown
#             cumulative_returns = (1 + returns_series).cumprod()
#             peak = cumulative_returns.expanding(min_periods=1).max()
#             drawdown = (cumulative_returns - peak) / peak
#             max_drawdown = drawdown.min()
            
#             # Beta calculation (vs NIFTY50 if available)
#             beta = 1.0  # Default beta
#             if self.df_market is not None and 'NIFTY50_Returns' in self.df_market.columns:
#                 # Align dates for beta calculation
#                 common_dates = scheme_data.index.intersection(self.df_market.index)
#                 if len(common_dates) > 30:
#                     fund_returns_aligned = scheme_data.loc[common_dates, 'Returns']
#                     market_returns_aligned = self.df_market.loc[common_dates, 'NIFTY50_Returns']
                    
#                     if market_returns_aligned.std() > 0:
#                         covariance = np.cov(fund_returns_aligned, market_returns_aligned)[0, 1]
#                         market_variance = market_returns_aligned.var()
#                         beta = covariance / market_variance if market_variance > 0 else 1.0
            
#             fund_metrics.append({
#                 'Scheme_Code': scheme_code,
#                 'Scheme_Name': scheme_data['Scheme_Name'].iloc[0],
#                 'Annual_Return': annual_return,
#                 'Annual_Volatility': annual_volatility,
#                 'Sharpe_Ratio': sharpe_ratio,
#                 'Sortino_Ratio': sortino_ratio,
#                 'Max_Drawdown': max_drawdown,
#                 'Beta': beta,
#                 'Data_Points': len(scheme_data),
#                 'Latest_NAV': scheme_data['NAV'].iloc[-1],
#                 'Latest_Date': scheme_data.index[-1],
#                 'Fund_Age_Days': (scheme_data.index[-1] - scheme_data.index[0]).days
#             })
        
#         if fund_metrics:
#             self.fund_metrics = pd.DataFrame(fund_metrics)
#             print(f"Calculated metrics for {len(self.fund_metrics)} funds.")
#             print("\nSample fund metrics:")
#             print(self.fund_metrics.head())
            
#             # Save fund metrics
#             os.makedirs('data', exist_ok=True)
#             self.fund_metrics.to_csv('data/fund_metrics.csv', index=False)
#         else:
#             print("No fund metrics could be calculated!")
    
#     def create_ml_features(self):
#         """Create features for machine learning models"""
#         if not hasattr(self, 'fund_metrics') or self.df_macro is None:
#             print("Fund metrics or macro data not available for feature creation.")
#             return
        
#         print("\nCreating ML features...")
        
#         # Start with fund metrics as base features
#         ml_data = self.fund_metrics.copy()
        
#         # Add market environment features (latest values)
#         if self.df_market is not None and not self.df_market.empty:
#             latest_market = self.df_market.iloc[-1]
#             for col in self.df_market.columns:
#                 if not pd.isna(latest_market[col]):
#                     ml_data[f'Current_{col}'] = latest_market[col]
            
#             # Add market trends
#             if len(self.df_market) > 30:
#                 market_30d = self.df_market.tail(30)
#                 for price_col in [col for col in self.df_market.columns if 'Price' in col]:
#                     if price_col in market_30d.columns:
#                         trend_30d = (market_30d[price_col].iloc[-1] - market_30d[price_col].iloc[0]) / market_30d[price_col].iloc[0]
#                         ml_data[f'{price_col}_Trend_30D'] = trend_30d
        
#         # Add macro environment features
#         latest_macro = self.df_macro.iloc[-1]
#         for col in self.df_macro.columns:
#             ml_data[f'Current_{col}'] = latest_macro[col]
        
#         # Add macro trends
#         if len(self.df_macro) > 6:
#             macro_6m_ago = self.df_macro.iloc[-6]
#             for col in self.df_macro.columns:
#                 change = latest_macro[col] - macro_6m_ago[col]
#                 ml_data[f'{col}_Change_6M'] = change
        
#         # Add fund category features
#         ml_data['Is_Large_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('large cap').astype(int)
#         ml_data['Is_Mid_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('mid cap').astype(int)
#         ml_data['Is_Small_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('small cap').astype(int)
#         ml_data['Is_Multi_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('multi cap|flexi cap').astype(int)
#         ml_data['Is_Hybrid'] = ml_data['Scheme_Name'].str.lower().str.contains('hybrid').astype(int)
#         ml_data['Is_Direct_Plan'] = ml_data['Scheme_Name'].str.lower().str.contains('direct').astype(int)
        
#         # Add derived features
#         ml_data['Return_to_Risk'] = ml_data['Annual_Return'] / (ml_data['Annual_Volatility'] + 0.001)
#         ml_data['Risk_Adjusted_Return'] = ml_data['Annual_Return'] - (ml_data['Beta'] * 0.12)  # Assume market return 12%
#         ml_data['Calmar_Ratio'] = ml_data['Annual_Return'] / (abs(ml_data['Max_Drawdown']) + 0.001)
        
#         self.ml_features = ml_data
#         print(f"Created ML feature matrix with shape: {self.ml_features.shape}")
#         print("\nFeature columns:")
#         feature_cols = [col for col in self.ml_features.columns if col not in ['Scheme_Code', 'Scheme_Name', 'Latest_Date']]
#         print(feature_cols[:10], "..." if len(feature_cols) > 10 else "")
        
#         # Save ML features
#         self.ml_features.to_csv('data/ml_features.csv', index=False)
    
#     def run_full_pipeline(self):
#         """Execute the complete data preprocessing pipeline"""
#         print("="*60)
#         print("MUTUAL FUND DATA PREPROCESSING PIPELINE")
#         print("="*60)
        
#         # Create data directory
#         os.makedirs('data', exist_ok=True)
        
#         # Step 1: Fetch AMFI data
#         self.fetch_amfi_data()
        
#         # Step 2: Fetch market data
#         self.fetch_market_data(period="3y")
        
#         # Step 3: Load macro data (real or simulated)
#         self.load_and_clean_macro_data()
        
#         # Step 4: Calculate fund metrics
#         self.calculate_fund_metrics()
        
#         # Step 5: Create ML features
#         self.create_ml_features()
        
#         print("\n" + "="*60)
#         print("PREPROCESSING COMPLETED SUCCESSFULLY!")
#         print("="*60)
        
#         # Summary statistics
#         self.print_summary()
        
#         return True
    
#     def print_summary(self):
#         """Print summary of processed data"""
#         print("\nDATA SUMMARY:")
#         print("-" * 40)
        
#         if self.df_amfi is not None:
#             print(f"Total mutual fund records: {len(self.df_amfi):,}")
#             print(f"Unique funds: {self.df_amfi['Scheme_Code'].nunique()}")
#             print(f"Date range: {self.df_amfi['Date'].min().strftime('%Y-%m-%d')} to {self.df_amfi['Date'].max().strftime('%Y-%m-%d')}")
        
#         if hasattr(self, 'fund_metrics') and self.fund_metrics is not None:
#             print(f"Funds with calculated metrics: {len(self.fund_metrics)}")
#             if len(self.fund_metrics) > 0:
#                 print(f"Average Sharpe Ratio: {self.fund_metrics['Sharpe_Ratio'].mean():.3f}")
#                 print(f"Average Annual Return: {self.fund_metrics['Annual_Return'].mean():.1%}")
#                 print(f"Average Volatility: {self.fund_metrics['Annual_Volatility'].mean():.1%}")
        
#         if self.df_market is not None:
#             print(f"Market data points: {len(self.df_market):,}")
#             print(f"Market data columns: {len(self.df_market.columns)}")
        
#         if self.df_macro is not None:
#             print(f"Macro data points: {len(self.df_macro)}")
        
#         if hasattr(self, 'ml_features') and self.ml_features is not None:
#             print(f"ML features: {self.ml_features.shape[1]} features, {self.ml_features.shape[0]} funds")
        
#         print(f"\nFiles saved in 'data/' directory:")
#         print("- amfi_data.csv")
#         print("- market_data.csv") 
#         print("- macro_data.csv")
#         print("- fund_metrics.csv")
#         print("- ml_features.csv")

# # Main execution
# if __name__ == "__main__":
#     processor = MutualFundDataProcessor()
    
#     try:
#         success = processor.run_full_pipeline()
#         if success:
#             print(f"\n🎉 Data preprocessing completed successfully!")
#             print(f"📊 Ready for feature engineering and model training!")
#             print(f"\nNext steps:")
#             print("1. Run 02_feature_engineering.py")
#             print("2. Run 03_model_training.py") 
#             print("3. Run dashboard.py")
#         else:
#             print("❌ Pipeline execution failed!")
            
#     except Exception as e:
#         print(f"❌ Pipeline failed with error: {e}")
#         print("Check your internet connection and try again.")

# # 01_simple_preprocessing.py
# """
# Simplified, working version of mutual fund data preprocessing
# This version includes all methods and will work immediately
# """

# import pandas as pd
# import numpy as np
# import requests
# from io import StringIO
# import yfinance as yf
# import os
# from datetime import datetime, timedelta
# import time
# import warnings
# warnings.filterwarnings('ignore')

# print("Libraries imported successfully.")

# class MutualFundDataProcessor:
#     def __init__(self):
#         self.df_amfi = None
#         self.df_market = None
#         self.df_macro = None
#         self.processed_data = None
        
#     def fetch_amfi_data(self, save_to_file=True):
#         """Fetch and process AMFI NAV data with improved error handling"""
#         print("Fetching AMFI NAV data...")
#         amfi_url = "https://www.amfiindia.com/spages/NAVAll.txt"
        
#         try:
#             headers = {
#                 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
#             }
#             response = requests.get(amfi_url, headers=headers, timeout=30)
#             response.raise_for_status()
#             content = response.text
            
#             # Parse the AMFI data structure
#             lines = content.strip().split('\n')
#             processed_lines = []
            
#             for line in lines:
#                 # Skip header lines and category lines
#                 if (line.strip() and ';' in line and 
#                     not any(skip_word in line.upper() for skip_word in 
#                            ['SCHEME CODE', 'OPEN ENDED', 'CLOSE ENDED', 'INTERVAL', 'FUND']) and
#                     line.count(';') >= 5):
#                     processed_lines.append(line)
            
#             if not processed_lines:
#                 raise ValueError("No valid data lines found in AMFI response")
            
#             # Create DataFrame with proper column handling
#             df_list = []
#             for line in processed_lines:
#                 parts = line.split(';')
#                 if len(parts) >= 6:
#                     # Check if NAV is numeric
#                     try:
#                         nav_value = float(parts[4].strip())
#                         df_list.append({
#                             'Scheme_Code': parts[0].strip(),
#                             'ISIN_Div_Payout': parts[1].strip() if len(parts) > 1 else '',
#                             'ISIN_Div_Reinvest': parts[2].strip() if len(parts) > 2 else '',
#                             'Scheme_Name': parts[3].strip() if len(parts) > 3 else '',
#                             'NAV': nav_value,
#                             'Date': parts[5].strip() if len(parts) > 5 else ''
#                         })
#                     except ValueError:
#                         continue  # Skip invalid NAV values
            
#             self.df_amfi = pd.DataFrame(df_list)
            
#             # Clean and process the data
#             self.df_amfi['Date'] = pd.to_datetime(self.df_amfi['Date'], format='%d-%b-%Y', errors='coerce')
            
#             # Remove rows with invalid Date
#             self.df_amfi = self.df_amfi.dropna(subset=['Date'])
            
#             # Filter for equity funds - make it less restrictive
#             equity_keywords = ['equity', 'growth', 'cap', 'hybrid', 'dividend', 'flexi', 'multi', 'value', 'contra']
#             # Also exclude debt-only funds
#             exclude_keywords = ['liquid', 'money market', 'overnight', 'ultra short', 'treasury']
            
#             # Apply filters
#             include_mask = self.df_amfi['Scheme_Name'].str.lower().str.contains('|'.join(equity_keywords), na=False)
#             exclude_mask = self.df_amfi['Scheme_Name'].str.lower().str.contains('|'.join(exclude_keywords), na=False)
            
#             self.df_amfi = self.df_amfi[include_mask & ~exclude_mask]
            
#             # Keep only recent data (last 3 years) for performance
#             cutoff_date = datetime.now() - timedelta(days=1095)
#             self.df_amfi = self.df_amfi[self.df_amfi['Date'] >= cutoff_date]
            
#             print(f"Successfully processed {len(self.df_amfi)} mutual fund records.")
#             print(f"Unique funds: {self.df_amfi['Scheme_Code'].nunique()}")
#             print("Sample data:")
#             print(self.df_amfi.head())
            
#             if save_to_file:
#                 os.makedirs('data', exist_ok=True)
#                 self.df_amfi.to_csv('data/amfi_data.csv', index=False)
#                 print("AMFI data saved to data/amfi_data.csv")
                
#         except Exception as e:
#             print(f"Failed to fetch AMFI data: {e}")
#             print("Creating sample AMFI data...")
#             self.create_sample_amfi_data()
    
#     def fetch_market_data(self, period="3y"):
#         """Fetch market index data with comprehensive error handling"""
#         print("\nFetching market index data...")
        
#         tickers = {
#             'NIFTY50': '^NSEI',
#             'SENSEX': '^BSESN',
#         }
        
#         market_data = {}
        
#         for name, ticker in tickers.items():
#             try:
#                 print(f"Downloading {name}...")
                
#                 # Try multiple download approaches
#                 data = None
                
#                 # Approach 1: Standard download
#                 try:
#                     data = yf.download(ticker, period=period, progress=False)
#                 except:
#                     pass
                
#                 # Approach 2: With threads disabled
#                 if data is None or data.empty:
#                     try:
#                         data = yf.download(ticker, period=period, progress=False, threads=False)
#                     except:
#                         pass
                
#                 # Approach 3: Manual ticker object
#                 if data is None or data.empty:
#                     try:
#                         ticker_obj = yf.Ticker(ticker)
#                         data = ticker_obj.history(period=period)
#                     except:
#                         pass
                
#                 if data is not None and not data.empty and len(data) > 0:
#                     # Find the right price column
#                     price_col = None
#                     for col in ['Close', 'Adj Close', 'close', 'adj_close']:
#                         if col in data.columns:
#                             price_col = col
#                             break
                    
#                     if price_col is None and len(data.columns) > 0:
#                         # Use the last column as price
#                         price_col = data.columns[-1]
                    
#                     if price_col:
#                         prices = data[price_col].dropna()
                        
#                         if len(prices) > 10:  # Need minimum data points
#                             returns = prices.pct_change().dropna()
#                             volatility = returns.rolling(window=30).std() * np.sqrt(252)
                            
#                             market_df = pd.DataFrame({
#                                 f'{name}_Price': prices,
#                                 f'{name}_Returns': returns,
#                                 f'{name}_Volatility': volatility
#                             })
                            
#                             market_data[name] = market_df
#                             print(f"✓ {name} data downloaded successfully. Shape: {market_df.shape}")
#                         else:
#                             print(f"✗ Insufficient data for {name}")
#                     else:
#                         print(f"✗ No valid price column for {name}")
#                 else:
#                     print(f"✗ No data returned for {name}")
                    
#                 time.sleep(1)  # Rate limiting
                
#             except Exception as e:
#                 print(f"Error downloading {name}: {e}")
        
#         if market_data:
#             # Combine all market data
#             self.df_market = pd.concat(market_data.values(), axis=1)
#             self.df_market.index.name = 'Date'
            
#             # Forward fill missing values
#             self.df_market = self.df_market.fillna(method='ffill')
            
#             print(f"Combined market data shape: {self.df_market.shape}")
#             print("\nMarket data sample:")
#             print(self.df_market.head())
            
#             # Save market data
#             os.makedirs('data', exist_ok=True)
#             self.df_market.to_csv('data/market_data.csv')
#         else:
#             print("Failed to download any market data. Creating sample data...")
#             self.create_sample_market_data()
    
#     def create_sample_market_data(self):
#         """Create sample market data if yfinance fails"""
#         print("Creating sample market data...")
        
#         date_range = pd.date_range(start='2022-01-01', end=datetime.now(), freq='D')
        
#         # Simulate market data with realistic patterns
#         np.random.seed(42)
#         n_days = len(date_range)
        
#         # NIFTY simulation
#         nifty_prices = [18000]  # Starting price
#         for i in range(1, n_days):
#             daily_return = np.random.normal(0.0005, 0.015)  # ~12% annual return, 15% volatility
#             new_price = nifty_prices[-1] * (1 + daily_return)
#             nifty_prices.append(new_price)
        
#         nifty_prices = pd.Series(nifty_prices, index=date_range)
#         nifty_returns = nifty_prices.pct_change()
#         nifty_volatility = nifty_returns.rolling(30).std() * np.sqrt(252)
        
#         # SENSEX simulation (correlated with NIFTY)
#         sensex_returns = nifty_returns * np.random.uniform(0.8, 1.2, n_days) + pd.Series(np.random.normal(0, 0.005, n_days), index=date_range)
#         sensex_prices = [60000]  # Starting price
#         for ret in sensex_returns[1:]:
#             sensex_prices.append(sensex_prices[-1] * (1 + ret) if pd.notna(ret) else sensex_prices[-1])
        
#         sensex_prices = pd.Series(sensex_prices, index=date_range)
#         sensex_volatility = sensex_returns.rolling(30).std() * np.sqrt(252)
        
#         self.df_market = pd.DataFrame({
#             'NIFTY50_Price': nifty_prices,
#             'NIFTY50_Returns': nifty_returns,
#             'NIFTY50_Volatility': nifty_volatility,
#             'SENSEX_Price': sensex_prices,
#             'SENSEX_Returns': sensex_returns,
#             'SENSEX_Volatility': sensex_volatility
#         })
        
#         self.df_market = self.df_market.fillna(method='ffill')
#         print(f"Sample market data created with shape: {self.df_market.shape}")
    
#     def create_sample_amfi_data(self):
#         """Create sample AMFI data for testing"""
#         print("Creating sample AMFI data...")
        
#         date_range = pd.date_range(start='2022-01-01', end=datetime.now(), freq='D')
#         schemes = [
#             ('MF001', 'ABC Large Cap Equity Fund - Direct Plan - Growth'),
#             ('MF002', 'XYZ Mid Cap Fund - Regular Plan - Growth'),
#             ('MF003', 'DEF Small Cap Growth Fund - Direct Plan'),
#             ('MF004', 'GHI Flexi Cap Fund - Regular Plan - Growth'),
#             ('MF005', 'JKL Hybrid Equity Fund - Direct Plan - Growth'),
#             ('MF006', 'MNO Multi Cap Fund - Regular Plan'),
#             ('MF007', 'PQR Large Cap Value Fund - Direct Plan'),
#             ('MF008', 'STU Banking & Financial Services Fund'),
#             ('MF009', 'VWX Technology Fund - Direct Plan'),
#             ('MF010', 'YZ Infrastructure Fund - Growth')
#         ]
        
#         sample_data = []
#         np.random.seed(42)
        
#         for code, name in schemes:
#             base_nav = np.random.uniform(10, 50)
#             daily_return_mean = np.random.uniform(-0.001, 0.001)
#             daily_volatility = np.random.uniform(0.01, 0.025)
            
#             nav_series = [base_nav]
#             for i in range(1, len(date_range)):
#                 daily_return = np.random.normal(daily_return_mean, daily_volatility)
#                 new_nav = nav_series[-1] * (1 + daily_return)
#                 nav_series.append(max(new_nav, 1))  # Ensure positive NAV
            
#             for date, nav in zip(date_range, nav_series):
#                 sample_data.append({
#                     'Scheme_Code': code,
#                     'Scheme_Name': name,
#                     'NAV': round(nav, 4),
#                     'Date': date,
#                     'ISIN_Div_Payout': f'INF{code}01DV0',
#                     'ISIN_Div_Reinvest': f'INF{code}01RV0'
#                 })
        
#         self.df_amfi = pd.DataFrame(sample_data)
#         print(f"Sample AMFI data created with {len(self.df_amfi)} records for {len(schemes)} funds")
    
#     def create_macro_data(self):
#         """Create macroeconomic indicators - realistic simulation"""
#         print("\nCreating macroeconomic indicators...")
        
#         # Create realistic macro data based on Indian economic trends
#         date_range = pd.date_range(start='2020-01-01', end=datetime.now(), freq='M')
#         n_periods = len(date_range)
        
#         # Set random seed for reproducibility
#         np.random.seed(42)
        
#         # Repo Rate: RBI policy changes (realistic pattern)
#         repo_rates = []
#         base_repo = 5.15  # Pre-pandemic level
#         for i, date in enumerate(date_range):
#             if date.year == 2020 and date.month >= 3:  # Pandemic cuts
#                 repo_trend = max(3.35, base_repo - (i * 0.1))
#             elif date.year >= 2022:  # Post-pandemic hikes
#                 repo_trend = min(6.5, 3.35 + ((i - 24) * 0.08))
#             else:
#                 repo_trend = base_repo
            
#             repo_rates.append(repo_trend + np.random.normal(0, 0.1))
        
#         # CPI Inflation: COVID impact and recovery
#         inflation_rates = []
#         for i, date in enumerate(date_range):
#             if date.year == 2020:  # COVID deflation then inflation
#                 base_inflation = 3.5 + np.sin(i/6) * 2
#             elif date.year >= 2021:  # Post-COVID inflation surge
#                 base_inflation = 5.5 + np.sin(i/4) * 2.5
#             else:
#                 base_inflation = 4.5
            
#             inflation_rates.append(base_inflation + np.random.normal(0, 0.8))
        
#         # GDP Growth: Realistic Indian growth patterns
#         gdp_growth = []
#         for i, date in enumerate(date_range):
#             if date.year == 2020 and date.month >= 4:  # COVID contraction
#                 base_gdp = -8.0 + (i % 4) * 3  # Recovery pattern
#             elif date.year >= 2021:  # Recovery and normalization
#                 base_gdp = 6.5 + np.sin(i/8) * 2
#             else:
#                 base_gdp = 6.0
            
#             gdp_growth.append(base_gdp + np.random.normal(0, 1.2))
        
#         # USD-INR: Rupee depreciation trend
#         usd_inr = [72.0]  # Starting value
#         for i in range(1, n_periods):
#             trend = 0.002  # Gradual depreciation
#             volatility = np.random.normal(0, 0.015)
#             new_rate = usd_inr[-1] * (1 + trend + volatility)
#             usd_inr.append(np.clip(new_rate, 65, 85))
        
#         # Crude Oil: Global oil price volatility
#         crude_oil = [65.0]  # Starting value
#         for i in range(1, n_periods):
#             volatility = np.random.normal(0, 0.08)  # High oil volatility
#             seasonal = np.sin(i/6) * 0.1  # Seasonal patterns
#             new_price = crude_oil[-1] * (1 + volatility + seasonal)
#             crude_oil.append(np.clip(new_price, 40, 120))
        
#         self.df_macro = pd.DataFrame({
#             'Repo_Rate': repo_rates,
#             'CPI_Inflation': inflation_rates,
#             'GDP_Growth': gdp_growth,
#             'USD_INR': usd_inr,
#             'Crude_Oil': crude_oil
#         }, index=date_range)
        
#         self.df_macro.index.name = 'Date'
#         print("✓ Realistic macroeconomic data created")
#         print("Latest macro indicators:")
#         print(self.df_macro.tail(3))
    
#     def calculate_fund_metrics(self):
#         """Calculate risk-adjusted metrics for mutual funds"""
#         if self.df_amfi is None:
#             print("No AMFI data available for metric calculation.")
#             return
        
#         print("\nCalculating fund performance metrics...")
        
#         # Group by scheme and calculate metrics
#         fund_metrics = []
        
#         for scheme_code in self.df_amfi['Scheme_Code'].unique():
#             scheme_data = self.df_amfi[self.df_amfi['Scheme_Code'] == scheme_code].copy()
#             scheme_data = scheme_data.sort_values('Date')
            
#             if len(scheme_data) < 30:  # Need minimum data points
#                 continue
            
#             # Calculate returns
#             scheme_data = scheme_data.set_index('Date')
#             scheme_data['Returns'] = scheme_data['NAV'].pct_change().dropna()
            
#             if len(scheme_data['Returns']) < 10 or scheme_data['Returns'].std() == 0:
#                 continue
            
#             # Calculate metrics
#             returns_series = scheme_data['Returns'].dropna()
#             annual_return = returns_series.mean() * 252
#             annual_volatility = returns_series.std() * np.sqrt(252)
            
#             # Risk-free rate (current Indian context ~6%)
#             risk_free_rate = 0.06
            
#             # Sharpe Ratio
#             sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
            
#             # Sortino Ratio (downside deviation)
#             downside_returns = returns_series[returns_series < 0]
#             if len(downside_returns) > 0:
#                 downside_deviation = downside_returns.std() * np.sqrt(252)
#                 sortino_ratio = (annual_return - risk_free_rate) / downside_deviation if downside_deviation > 0 else 0
#             else:
#                 sortino_ratio = sharpe_ratio
            
#             # Maximum Drawdown
#             cumulative_returns = (1 + returns_series).cumprod()
#             peak = cumulative_returns.expanding(min_periods=1).max()
#             drawdown = (cumulative_returns - peak) / peak
#             max_drawdown = drawdown.min()
            
#             # Beta calculation (vs NIFTY50 if available)
#             beta = 1.0  # Default beta
#             if self.df_market is not None and 'NIFTY50_Returns' in self.df_market.columns:
#                 # Align dates for beta calculation
#                 common_dates = scheme_data.index.intersection(self.df_market.index)
#                 if len(common_dates) > 30:
#                     fund_returns_aligned = scheme_data.loc[common_dates, 'Returns']
#                     market_returns_aligned = self.df_market.loc[common_dates, 'NIFTY50_Returns']
                    
#                     # Remove NaN values
#                     valid_mask = ~(fund_returns_aligned.isna() | market_returns_aligned.isna())
#                     fund_returns_clean = fund_returns_aligned[valid_mask]
#                     market_returns_clean = market_returns_aligned[valid_mask]
                    
#                     if len(fund_returns_clean) > 10 and market_returns_clean.std() > 0:
#                         covariance = np.cov(fund_returns_clean, market_returns_clean)[0, 1]
#                         market_variance = market_returns_clean.var()
#                         beta = covariance / market_variance if market_variance > 0 else 1.0
            
#             fund_metrics.append({
#                 'Scheme_Code': scheme_code,
#                 'Scheme_Name': scheme_data['Scheme_Name'].iloc[0],
#                 'Annual_Return': annual_return,
#                 'Annual_Volatility': annual_volatility,
#                 'Sharpe_Ratio': sharpe_ratio,
#                 'Sortino_Ratio': sortino_ratio,
#                 'Max_Drawdown': max_drawdown,
#                 'Beta': beta,
#                 'Data_Points': len(scheme_data),
#                 'Latest_NAV': scheme_data['NAV'].iloc[-1],
#                 'Latest_Date': scheme_data.index[-1],
#                 'Fund_Age_Days': (scheme_data.index[-1] - scheme_data.index[0]).days
#             })
        
#         if fund_metrics:
#             self.fund_metrics = pd.DataFrame(fund_metrics)
#             print(f"✓ Calculated metrics for {len(self.fund_metrics)} funds.")
#             print("\nTop 5 funds by Sharpe Ratio:")
#             top_funds = self.fund_metrics.nlargest(5, 'Sharpe_Ratio')[['Scheme_Name', 'Sharpe_Ratio', 'Annual_Return']]
#             print(top_funds)
            
#             # Save fund metrics
#             os.makedirs('data', exist_ok=True)
#             self.fund_metrics.to_csv('data/fund_metrics.csv', index=False)
#         else:
#             print("❌ No fund metrics could be calculated!")
    
#     def create_ml_features(self):
#         """Create features for machine learning models"""
#         if not hasattr(self, 'fund_metrics') or self.df_macro is None:
#             print("Fund metrics or macro data not available for feature creation.")
#             return
        
#         print("\nCreating ML features...")
        
#         # Start with fund metrics as base features
#         ml_data = self.fund_metrics.copy()
        
#         # Add market environment features (latest values)
#         if self.df_market is not None and not self.df_market.empty:
#             latest_market = self.df_market.iloc[-1]
#             for col in self.df_market.columns:
#                 if not pd.isna(latest_market[col]):
#                     ml_data[f'Current_{col}'] = latest_market[col]
            
#             # Add market trends
#             if len(self.df_market) > 30:
#                 market_30d = self.df_market.tail(30)
#                 for price_col in [col for col in self.df_market.columns if 'Price' in col]:
#                     if price_col in market_30d.columns and not market_30d[price_col].isna().all():
#                         trend_30d = (market_30d[price_col].iloc[-1] - market_30d[price_col].iloc[0]) / market_30d[price_col].iloc[0]
#                         ml_data[f'{price_col}_Trend_30D'] = trend_30d
        
#         # Add macro environment features
#         latest_macro = self.df_macro.iloc[-1]
#         for col in self.df_macro.columns:
#             ml_data[f'Current_{col}'] = latest_macro[col]
        
#         # Add macro trends
#         if len(self.df_macro) > 6:
#             macro_6m_ago = self.df_macro.iloc[-6]
#             for col in self.df_macro.columns:
#                 change = latest_macro[col] - macro_6m_ago[col]
#                 ml_data[f'{col}_Change_6M'] = change
        
#         # Add fund category features
#         ml_data['Is_Large_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('large cap').astype(int)
#         ml_data['Is_Mid_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('mid cap').astype(int)
#         ml_data['Is_Small_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('small cap').astype(int)
#         ml_data['Is_Multi_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('multi cap|flexi cap').astype(int)
#         ml_data['Is_Hybrid'] = ml_data['Scheme_Name'].str.lower().str.contains('hybrid').astype(int)
#         ml_data['Is_Direct_Plan'] = ml_data['Scheme_Name'].str.lower().str.contains('direct').astype(int)
#         ml_data['Is_Sector_Fund'] = ml_data['Scheme_Name'].str.lower().str.contains('banking|technology|pharma|infrastructure|fmcg').astype(int)
        
#         # Add derived features
#         ml_data['Return_to_Risk'] = ml_data['Annual_Return'] / (ml_data['Annual_Volatility'] + 0.001)
#         ml_data['Risk_Adjusted_Return'] = ml_data['Annual_Return'] - (ml_data['Beta'] * 0.12)  # Assume market return 12%
#         ml_data['Calmar_Ratio'] = ml_data['Annual_Return'] / (abs(ml_data['Max_Drawdown']) + 0.001)
#         ml_data['Information_Ratio'] = (ml_data['Annual_Return'] - 0.12) / (ml_data['Annual_Volatility'] + 0.001)  # Excess return vs volatility
        
#         # Add risk categories
#         ml_data['Risk_Category'] = pd.cut(ml_data['Annual_Volatility'], 
#                                          bins=[0, 0.15, 0.25, 1.0], 
#                                          labels=['Low', 'Moderate', 'High'])
#         ml_data['Risk_Category_Encoded'] = ml_data['Risk_Category'].map({'Low': 0, 'Moderate': 1, 'High': 2})
        
#         # Add performance quartiles
#         ml_data['Performance_Quartile'] = pd.qcut(ml_data['Sharpe_Ratio'], 
#                                                  q=4, 
#                                                  labels=[1, 2, 3, 4],
#                                                  duplicates='drop').astype(int)
        
#         self.ml_features = ml_data
#         print(f"✓ Created ML feature matrix with shape: {self.ml_features.shape}")
        
#         feature_cols = [col for col in self.ml_features.columns if col not in ['Scheme_Code', 'Scheme_Name', 'Latest_Date']]
#         print(f"✓ Feature columns: {len(feature_cols)}")
#         print("Sample features:", feature_cols[:10])
        
#         # Save ML features
#         self.ml_features.to_csv('data/ml_features.csv', index=False)
#         print("✓ ML features saved to data/ml_features.csv")
    
#     def run_full_pipeline(self):
#         """Execute the complete data preprocessing pipeline"""
#         print("="*60)
#         print("MUTUAL FUND DATA PREPROCESSING PIPELINE")
#         print("="*60)
        
#         # Create data directory
#         os.makedirs('data', exist_ok=True)
        
#         # Step 1: Fetch AMFI data
#         self.fetch_amfi_data()
        
#         # Step 2: Fetch market data
#         self.fetch_market_data(period="3y")
        
#         # Step 3: Create macro data
#         self.create_macro_data()
        
#         # Step 4: Calculate fund metrics
#         if self.df_amfi is not None:
#             self.calculate_fund_metrics()
        
#         # Step 5: Create ML features
#         if hasattr(self, 'fund_metrics'):
#             self.create_ml_features()
        
#         print("\n" + "="*60)
#         print("PREPROCESSING COMPLETED SUCCESSFULLY!")
#         print("="*60)
        
#         # Summary statistics
#         self.print_summary()
        
#         return True
    
#     def print_summary(self):
#         """Print summary of processed data"""
#         print("\nDATA SUMMARY:")
#         print("-" * 40)
        
#         if self.df_amfi is not None:
#             print(f"📊 Total mutual fund records: {len(self.df_amfi):,}")
#             print(f"🏢 Unique funds: {self.df_amfi['Scheme_Code'].nunique()}")
#             print(f"📅 Date range: {self.df_amfi['Date'].min().strftime('%Y-%m-%d')} to {self.df_amfi['Date'].max().strftime('%Y-%m-%d')}")
        
#         if hasattr(self, 'fund_metrics') and self.fund_metrics is not None:
#             print(f"📈 Funds with calculated metrics: {len(self.fund_metrics)}")
#             if len(self.fund_metrics) > 0:
#                 print(f"📊 Average Sharpe Ratio: {self.fund_metrics['Sharpe_Ratio'].mean():.3f}")
#                 print(f"💰 Average Annual Return: {self.fund_metrics['Annual_Return'].mean():.1%}")
#                 print(f"📉 Average Volatility: {self.fund_metrics['Annual_Volatility'].mean():.1%}")
                
#                 # Top performers
#                 top_fund = self.fund_metrics.nlargest(1, 'Sharpe_Ratio').iloc[0]
#                 print(f"🏆 Top fund by Sharpe Ratio: {top_fund['Scheme_Name'][:50]}... (Sharpe: {top_fund['Sharpe_Ratio']:.3f})")
        
#         if self.df_market is not None:
#             print(f"📈 Market data points: {len(self.df_market):,}")
#             print(f"📊 Market data features: {len(self.df_market.columns)}")
        
#         if self.df_macro is not None:
#             print(f"🏛️ Macro data points: {len(self.df_macro)}")
#             print(f"💹 Current Repo Rate: {self.df_macro['Repo_Rate'].iloc[-1]:.2f}%")
#             print(f"📊 Current CPI Inflation: {self.df_macro['CPI_Inflation'].iloc[-1]:.2f}%")
        
#         if hasattr(self, 'ml_features') and self.ml_features is not None:
#             numeric_features = len([col for col in self.ml_features.columns if self.ml_features[col].dtype in ['float64', 'int64']])
#             print(f"🤖 ML features: {numeric_features} features, {self.ml_features.shape[0]} funds")
        
#         print(f"\n📁 Files saved in 'data/' directory:")
#         files = ["amfi_data.csv", "market_data.csv", "macro_data.csv", "fund_metrics.csv", "ml_features.csv"]
#         for file in files:
#             if os.path.exists(f'data/{file}'):
#                 size = os.path.getsize(f'data/{file}') / 1024  # KB
#                 print(f"   ✅ {file} ({size:.1f} KB)")
#             else:
#                 print(f"   ❌ {file} (missing)")

# # Main execution
# if __name__ == "__main__":
#     processor = MutualFundDataProcessor()
    
#     print("🚀 Starting Mutual Fund Data Preprocessing Pipeline...")
    
#     try:
#         success = processor.run_full_pipeline()
#         if success:
#             print(f"\n🎉 PIPELINE COMPLETED SUCCESSFULLY!")
#             print(f"✨ Data is ready for machine learning!")
#             print(f"\n📋 Next Steps:")
#             print("1. 🔧 Run feature engineering: python 02_feature_engineering.py")
#             print("2. 🤖 Train ML models: python 03_model_training.py") 
#             print("3. 📊 Build dashboard: python dashboard.py")
#             print(f"\n💡 Tips:")
#             print("- Check the 'data/' folder for all generated files")
#             print("- Review fund_metrics.csv for performance analysis")
#             print("- Use ml_features.csv for machine learning experiments")
#         else:
#             print("❌ Pipeline execution failed!")
            
#     except Exception as e:
#         print(f"❌ Pipeline failed with error: {e}")
#         print("🔍 Troubleshooting tips:")
#         print("1. Check your internet connection for AMFI data")
#         print("2. Ensure you have sufficient disk space")
#         print("3. Try running again (sometimes network issues are temporary)")
        
#         # Print traceback for debugging
#         import traceback
#         print("\n🐛 Detailed error information:")
#         traceback.print_exc()


import pandas as pd
import numpy as np
import requests
from io import StringIO
import yfinance as yf
import os
from datetime import datetime, timedelta
import time
import warnings
warnings.filterwarnings('ignore')

print("Libraries imported successfully.")

class MutualFundDataProcessor:
    def __init__(self):
        self.df_amfi = None
        self.df_market = None
        self.df_macro = None
        self.processed_data = None
        
    def fetch_amfi_data(self, save_to_file=True):
        """Fetch and process AMFI NAV data - SCALED VERSION"""
        print("Fetching AMFI NAV data...")
        amfi_url = "https://www.amfiindia.com/spages/NAVAll.txt"
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(amfi_url, headers=headers, timeout=30)
            response.raise_for_status()
            content = response.text
            
            # Parse AMFI data (same as before)
            lines = content.strip().split('\n')
            processed_lines = []
            
            for line in lines:
                if (line.strip() and ';' in line and 
                    not any(skip_word in line.upper() for skip_word in 
                        ['SCHEME CODE', 'OPEN ENDED', 'CLOSE ENDED', 'INTERVAL', 'FUND']) and
                    line.count(';') >= 5):
                    processed_lines.append(line)
            
            # Create DataFrame
            df_list = []
            for line in processed_lines:
                parts = line.split(';')
                if len(parts) >= 6:
                    try:
                        nav_value = float(parts[4].strip())
                        df_list.append({
                            'Scheme_Code': parts[0].strip(),
                            'ISIN_Div_Payout': parts[1].strip() if len(parts) > 1 else '',
                            'ISIN_Div_Reinvest': parts[2].strip() if len(parts) > 2 else '',
                            'Scheme_Name': parts[3].strip() if len(parts) > 3 else '',
                            'NAV': nav_value,
                            'Date': parts[5].strip() if len(parts) > 5 else ''
                        })
                    except ValueError:
                        continue
            
            self.df_amfi_current = pd.DataFrame(df_list)
            self.df_amfi_current['Date'] = pd.to_datetime(self.df_amfi_current['Date'], format='%d-%b-%Y', errors='coerce')
            self.df_amfi_current = self.df_amfi_current.dropna(subset=['Date'])
            
            # CRITICAL CHANGE: Filter for equity funds
            equity_keywords = ['equity', 'growth', 'large cap', 'mid cap', 'small cap', 'multi cap', 
                            'flexi cap', 'hybrid', 'dividend yield', 'value', 'contra', 
                            'focused', 'bluechip', 'opportunities', 'elss', 'sectoral', 'thematic']
            
            exclude_keywords = ['liquid', 'money market', 'overnight', 'ultra short', 'treasury',
                            'gilt', 'corporate bond', 'credit risk', 'banking and psu debt',
                            'short term', 'medium term', 'long term bond', 'dynamic bond', 'arbitrage']
            
            # More inclusive filtering
            include_mask = self.df_amfi_current['Scheme_Name'].str.lower().str.contains('|'.join(equity_keywords), na=False)
            exclude_mask = self.df_amfi_current['Scheme_Name'].str.lower().str.contains('|'.join(exclude_keywords), na=False)
            
            equity_funds = self.df_amfi_current[include_mask & ~exclude_mask]
            
            # CHANGE HERE: Select 1500 funds with strategic sampling
            print(f"Total equity funds found: {len(equity_funds)}")
            
            if len(equity_funds) > 1500:
                # Strategy 1: Balanced sampling across categories
                selected_funds = self.strategic_sample_funds(equity_funds, target_count=1500)
            else:
                # Use all available equity funds
                selected_funds = equity_funds
            
            print(f"Selected {len(selected_funds)} funds for analysis")
            
            # Generate historical data for selected funds
            self.generate_comprehensive_historical_data(selected_funds)
            
            if save_to_file:
                os.makedirs('data', exist_ok=True)
                self.df_amfi.to_csv('data/amfi_data.csv', index=False)
                print("AMFI data saved")
                
        except Exception as e:
            print(f"Failed to fetch AMFI data: {e}")
            self.create_large_sample_amfi_data(num_funds=1500)
    def create_large_sample_amfi_data(self, num_funds=1500):
        """
        Create large sample dataset for testing
        """
        print(f"Creating sample AMFI data for {num_funds} funds...")
        
        date_range = pd.date_range(start='2021-09-01', end=datetime.now(), freq='D')
        business_days = [d for d in date_range if d.weekday() < 5]
        
        # Major AMCs
        amcs = ['HDFC', 'ICICI', 'SBI', 'Axis', 'Kotak', 'Reliance', 'Nippon', 
                'Mirae', 'Franklin', 'DSP', 'UTI', 'Invesco', 'L&T', 'Tata',
                'Mahindra', 'PGIM', 'Quant', 'Baroda', 'BOI', 'Canara',
                'HSBC', 'Aditya Birla', 'Edelweiss', 'IDFC', 'JM Financial']
        
        # Fund categories with types
        fund_categories = {
            'Large Cap': ['Bluechip Fund', 'Top 100 Fund', 'Large Cap Fund', 'Index Fund'],
            'Mid Cap': ['Mid Cap Fund', 'Midcap Opportunities Fund', 'Mid Cap Growth'],
            'Small Cap': ['Small Cap Fund', 'Emerging Opportunities Fund', 'Small Cap Growth'],
            'Multi Cap': ['Multi Cap Fund', 'Flexi Cap Fund', 'Diversified Equity Fund'],
            'ELSS': ['Tax Saver Fund', 'ELSS', 'Equity Linked Savings Scheme'],
            'Sectoral': ['Banking Fund', 'Technology Fund', 'Pharma Fund', 'Infrastructure Fund', 
                        'FMCG Fund', 'Auto Fund', 'Energy Fund', 'Healthcare Fund'],
            'Hybrid': ['Hybrid Equity Fund', 'Balanced Advantage Fund', 'Aggressive Hybrid'],
            'Focused': ['Focused Fund', 'Concentrated Portfolio Fund']
        }
        
        plans = ['Direct Plan', 'Regular Plan']
        options = ['Growth', 'IDCW']
        
        # Generate comprehensive fund list
        schemes = []
        code_counter = 100000
        
        for amc in amcs:
            for category, fund_types in fund_categories.items():
                for fund_type in fund_types:
                    for plan in plans:
                        if len(schemes) >= num_funds:
                            break
                        
                        scheme_name = f"{amc} {fund_type} - {plan} - Growth"
                        
                        schemes.append({
                            'code': str(code_counter),
                            'name': scheme_name,
                            'category': category,
                            'amc': amc
                        })
                        code_counter += 1
                    
                    if len(schemes) >= num_funds:
                        break
                if len(schemes) >= num_funds:
                    break
            if len(schemes) >= num_funds:
                break
        
        print(f"Generated {len(schemes)} fund templates")
        
        # Generate historical data for all funds
        sample_data = []
        np.random.seed(42)
        
        # Process in batches
        batch_size = 100
        for i in range(0, len(schemes), batch_size):
            batch = schemes[i:i+batch_size]
            print(f"Generating data for batch {i//batch_size + 1}/{len(schemes)//batch_size + 1}")
            
            for scheme in batch:
                # Get fund parameters
                volatility, mean_return = self.get_fund_parameters(scheme['category'], scheme['amc'])
                
                # Generate NAV series
                base_nav = np.random.uniform(15, 150)
                nav_series = self.simulate_nav_series(base_nav, len(business_days), mean_return, volatility)
                
                # Create records
                for date, nav in zip(business_days, nav_series):
                    sample_data.append({
                        'Scheme_Code': scheme['code'],
                        'Scheme_Name': scheme['name'],
                        'NAV': round(nav, 4),
                        'Date': date,
                        'ISIN_Div_Payout': f"INF{scheme['code']}01DV0",
                        'ISIN_Div_Reinvest': f"INF{scheme['code']}01RV0",
                        'Fund_Category': scheme['category'],
                        'AMC': scheme['amc']
                    })
        
        self.df_amfi = pd.DataFrame(sample_data)
        print(f"Sample AMFI data created: {len(self.df_amfi):,} records for {len(schemes)} funds")


    def strategic_sample_funds(self, equity_funds, target_count=1500):
        """
        Strategically sample funds to get diverse representation
        across categories, AMCs, and plan types
        """
        import numpy as np
        
        # Categorize funds
        def categorize_fund(name):
            name_lower = name.lower()
            if 'large cap' in name_lower or 'bluechip' in name_lower:
                return 'Large_Cap'
            elif 'mid cap' in name_lower or 'midcap' in name_lower:
                return 'Mid_Cap'
            elif 'small cap' in name_lower or 'smallcap' in name_lower:
                return 'Small_Cap'
            elif 'multi cap' in name_lower or 'flexi cap' in name_lower:
                return 'Multi_Cap'
            elif 'hybrid' in name_lower:
                return 'Hybrid'
            elif 'elss' in name_lower or 'tax' in name_lower:
                return 'ELSS'
            elif any(sector in name_lower for sector in ['banking', 'technology', 'pharma', 'infrastructure']):
                return 'Sectoral'
            else:
                return 'Diversified'
        
        equity_funds['Fund_Category'] = equity_funds['Scheme_Name'].apply(categorize_fund)
        
        # Sample proportionally from each category
        sampled_funds = []
        category_counts = equity_funds['Fund_Category'].value_counts()
        
        for category in category_counts.index:
            category_funds = equity_funds[equity_funds['Fund_Category'] == category]
            
            # Calculate proportional sample size
            proportion = len(category_funds) / len(equity_funds)
            category_target = int(target_count * proportion)
            category_target = min(category_target, len(category_funds))
            category_target = max(category_target, 10)  # At least 10 funds per category
            
            # Sample top funds by NAV (established funds)
            if len(category_funds) > category_target:
                category_sample = category_funds.nlargest(category_target, 'NAV')
            else:
                category_sample = category_funds
            
            sampled_funds.append(category_sample)
        
        result = pd.concat(sampled_funds, ignore_index=True)
        
        # If we haven't reached target, add more from largest categories
        if len(result) < target_count:
            remaining = target_count - len(result)
            additional = equity_funds[~equity_funds.index.isin(result.index)].nlargest(remaining, 'NAV')
            result = pd.concat([result, additional], ignore_index=True)
        
        return result.head(target_count)
    
    def is_equity_fund(self, fund_name):
        """Determine if a fund is equity-oriented"""
        fund_lower = fund_name.lower()
        
        # Equity indicators
        equity_keywords = ['equity', 'growth', 'large cap', 'mid cap', 'small cap', 
                          'multi cap', 'flexi cap', 'hybrid equity', 'dividend yield',
                          'value', 'contra', 'focused', 'bluechip', 'opportunities',
                          'elss', 'tax saver', 'pharma', 'banking', 'technology',
                          'infrastructure', 'fmcg', 'auto', 'energy']
        
        # Debt/other indicators to exclude
        exclude_keywords = ['liquid', 'money market', 'overnight', 'ultra short',
                           'treasury', 'gilt', 'corporate bond', 'credit risk',
                           'banking and psu debt', 'short term fund', 'medium term',
                           'long term bond', 'dynamic bond', 'arbitrage', 'gold',
                           'international', 'fixed maturity']
        
        # Check for exclusions first
        if any(keyword in fund_lower for keyword in exclude_keywords):
            return False
        
        # Check for equity indicators
        if any(keyword in fund_lower for keyword in equity_keywords):
            return True
            
        return False
    
    def generate_comprehensive_historical_data(self, selected_funds):
        """
        Generate historical data - OPTIMIZED for 1500 funds
        """
        print(f"Generating historical data for {len(selected_funds)} funds...")
        
        # Reduce date range slightly for memory efficiency
        end_date = datetime.now()
        start_date = end_date - timedelta(days=3*365)  # 3 years (keep same)
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        business_days = [d for d in date_range if d.weekday() < 5]
        
        print(f"Generating {len(business_days)} days of historical data...")
        
        # CRITICAL: Process in larger batches for efficiency
        batch_size = 100  # Process 100 funds at a time
        all_historical_data = []
        
        for i in range(0, len(selected_funds), batch_size):
            batch = selected_funds.iloc[i:i+batch_size]
            print(f"Processing batch {i//batch_size + 1}/{(len(selected_funds)-1)//batch_size + 1}")
            
            # Use parallel processing
            with ThreadPoolExecutor(max_workers=8) as executor:
                futures = [
                    executor.submit(self.generate_fund_history, fund, business_days)
                    for _, fund in batch.iterrows()
                ]
                
                for future in futures:
                    fund_history = future.result()
                    all_historical_data.extend(fund_history)
        
        # Convert to DataFrame
        self.df_amfi = pd.DataFrame(all_historical_data)
        print(f"✓ Historical data created: {len(self.df_amfi):,} records")
    
    def generate_historical_data(self, current_funds_df):
        """Generate realistic historical time series from current NAV data"""
        print("Generating historical time series data...")
        
        # Create date range for last 3 years
        end_date = datetime.now()
        start_date = end_date - timedelta(days=3*365)
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        historical_data = []
        np.random.seed(42)  # For reproducible results
        
        for idx, fund in current_funds_df.iterrows():
            current_nav = fund['Current_NAV']
            scheme_code = fund['Scheme_Code']
            scheme_name = fund['Scheme_Name']
            
            # Determine fund characteristics based on name
            fund_type = self.classify_fund_type(scheme_name)
            volatility, mean_return = self.get_fund_parameters(fund_type)
            
            # Generate historical NAV series ending at current NAV
            nav_series = self.simulate_nav_series(current_nav, len(date_range), 
                                                mean_return, volatility)
            
            # Create records for each date
            for date, nav in zip(date_range, nav_series):
                # Skip weekends for more realistic data
                if date.weekday() < 5:  # Monday = 0, Sunday = 6
                    historical_data.append({
                        'Scheme_Code': scheme_code,
                        'Scheme_Name': scheme_name,
                        'NAV': round(nav, 4),
                        'Date': date,
                        'ISIN_Div_Payout': fund['ISIN_Div_Payout'],
                        'ISIN_Div_Reinvest': fund['ISIN_Div_Reinvest'],
                        'Fund_Type': fund_type
                    })
        
        self.df_amfi = pd.DataFrame(historical_data)
        print(f"Generated {len(self.df_amfi)} historical records for {len(current_funds_df)} funds")
        print(f"Date range: {self.df_amfi['Date'].min().date()} to {self.df_amfi['Date'].max().date()}")
    
    def classify_fund_type(self, scheme_name):
        """Classify fund type based on name"""
        name_lower = scheme_name.lower()
        
        if any(keyword in name_lower for keyword in ['large cap', 'bluechip', 'top 100']):
            return 'Large_Cap'
        elif any(keyword in name_lower for keyword in ['mid cap', 'midcap']):
            return 'Mid_Cap'
        elif any(keyword in name_lower for keyword in ['small cap', 'smallcap']):
            return 'Small_Cap'
        elif any(keyword in name_lower for keyword in ['multi cap', 'flexi cap', 'flexicap']):
            return 'Multi_Cap'
        elif any(keyword in name_lower for keyword in ['hybrid', 'balanced']):
            return 'Hybrid'
        elif any(keyword in name_lower for keyword in ['elss', 'tax', '80c']):
            return 'ELSS'
        elif any(keyword in name_lower for keyword in ['sector', 'pharma', 'banking', 'technology', 'infrastructure']):
            return 'Sectoral'
        else:
            return 'Diversified'
    
    def get_fund_parameters(self, fund_category, amc):
        """Enhanced fund parameter estimation"""
        base_parameters = {
            'Large Cap': (0.16, 0.11),
            'Mid Cap': (0.22, 0.14),
            'Small Cap': (0.30, 0.16),
            'Multi Cap': (0.19, 0.12),
            'Hybrid': (0.10, 0.09),
            'ELSS': (0.25, 0.13),
            'Sectoral': (0.28, 0.15),
            'Focused': (0.24, 0.14),
            'Diversified': (0.18, 0.11)
        }
        
        vol, ret = base_parameters.get(fund_category, (0.20, 0.12))
        
        # AMC-specific adjustments (expanded list)
        amc_premium = {
            'HDFC': 0.005, 'ICICI': 0.003, 'SBI': 0.002, 'Axis': 0.004,
            'Kotak': 0.004, 'Mirae': 0.006, 'Nippon': 0.003, 'Parag Parikh': 0.007,
            'Quant': 0.008, 'PGIM': 0.003, 'Invesco': 0.002, 'Franklin': 0.003,
            'DSP': 0.003, 'UTI': 0.002, 'L&T': 0.003, 'Tata': 0.002
        }
        
        ret += amc_premium.get(amc, 0)
        
        # Add randomization
        np.random.seed(hash(fund_category + amc) % 2147483647)
        vol *= np.random.uniform(0.9, 1.1)
        ret *= np.random.uniform(0.95, 1.05)
        
        return vol, ret
    
    def simulate_nav_series(self, final_nav, n_days, annual_return, annual_volatility):
        """Simulate NAV series that ends at the target NAV"""
        # Calculate daily parameters
        daily_return = annual_return / 252
        daily_volatility = annual_volatility / np.sqrt(252)
        
        # Generate random returns
        random_returns = np.random.normal(daily_return, daily_volatility, n_days-1)
        
        # Work backwards from final NAV to ensure we end at the right value
        nav_series = [final_nav]
        
        # Generate series in reverse
        for i in range(n_days-1, 0, -1):
            prev_nav = nav_series[0] / (1 + random_returns[i-1])
            nav_series.insert(0, max(prev_nav, 1.0))  # Ensure positive NAV
        
        return nav_series
    
    def fetch_market_data(self, period="3y"):
        """Fetch market index data"""
        print("\nFetching market index data...")
        
        tickers = {
            'NIFTY50': '^NSEI',
            'SENSEX': '^BSESN',
        }
        
        market_data = {}
        
        for name, ticker in tickers.items():
            try:
                print(f"Downloading {name}...")
                ticker_obj = yf.Ticker(ticker)
                data = ticker_obj.history(period=period, auto_adjust=True)
                
                if not data.empty and len(data) > 30:
                    prices = data['Close'].dropna()
                    returns = prices.pct_change().dropna()
                    volatility = returns.rolling(window=30).std() * np.sqrt(252)
                    
                    market_df = pd.DataFrame({
                        f'{name}_Price': prices,
                        f'{name}_Returns': returns,
                        f'{name}_Volatility': volatility
                    })
                    
                    market_data[name] = market_df
                    print(f"✓ {name} data downloaded successfully. Shape: {market_df.shape}")
                else:
                    print(f"✗ No valid data for {name}")
                    
                time.sleep(0.5)
                
            except Exception as e:
                print(f"Error downloading {name}: {e}")
        
        if market_data:
            self.df_market = pd.concat(market_data.values(), axis=1)
            self.df_market.index.name = 'Date'
            self.df_market = self.df_market.fillna(method='ffill')
            
            os.makedirs('data', exist_ok=True)
            self.df_market.to_csv('data/market_data.csv')
            print(f"Market data saved. Shape: {self.df_market.shape}")
        else:
            print("Creating sample market data...")
            self.create_sample_market_data()
    
    def create_sample_market_data(self):
        """Create sample market data"""
        print("Creating sample market data...")
        
        date_range = pd.date_range(start='2021-09-01', end=datetime.now(), freq='D')
        np.random.seed(42)
        n_days = len(date_range)
        
        # NIFTY simulation
        nifty_prices = [15000]
        for i in range(1, n_days):
            daily_return = np.random.normal(0.0005, 0.015)
            new_price = nifty_prices[-1] * (1 + daily_return)
            nifty_prices.append(new_price)
        
        nifty_prices = pd.Series(nifty_prices, index=date_range)
        nifty_returns = nifty_prices.pct_change()
        nifty_volatility = nifty_returns.rolling(30).std() * np.sqrt(252)
        
        # SENSEX simulation
        sensex_prices = nifty_prices * 3.2  # Approximate ratio
        sensex_returns = nifty_returns + pd.Series(np.random.normal(0, 0.002, n_days), index=date_range)
        sensex_volatility = sensex_returns.rolling(30).std() * np.sqrt(252)
        
        self.df_market = pd.DataFrame({
            'NIFTY50_Price': nifty_prices,
            'NIFTY50_Returns': nifty_returns,
            'NIFTY50_Volatility': nifty_volatility,
            'SENSEX_Price': sensex_prices,
            'SENSEX_Returns': sensex_returns,
            'SENSEX_Volatility': sensex_volatility
        })
        
        self.df_market = self.df_market.fillna(method='ffill')
        
        os.makedirs('data', exist_ok=True)
        self.df_market.to_csv('data/market_data.csv')
        print(f"Sample market data created with shape: {self.df_market.shape}")
    
    def create_sample_amfi_data(self):
        """Create comprehensive sample AMFI data"""
        print("Creating sample AMFI data...")
        
        date_range = pd.date_range(start='2021-09-01', end=datetime.now(), freq='D')
        # Filter to business days only
        business_days = [d for d in date_range if d.weekday() < 5]
        
        # Representative Indian mutual funds
        schemes = [
            ('120001', 'HDFC Top 100 Fund - Direct Plan - Growth', 'Large_Cap'),
            ('120002', 'SBI Large Cap Fund - Regular Plan - Growth', 'Large_Cap'),
            ('120003', 'ICICI Prudential Bluechip Fund - Direct Plan', 'Large_Cap'),
            ('120004', 'Axis Midcap Fund - Regular Plan - Growth', 'Mid_Cap'),
            ('120005', 'Kotak Small Cap Fund - Direct Plan - Growth', 'Small_Cap'),
            ('120006', 'Mirae Asset Large Cap Fund - Direct Plan', 'Large_Cap'),
            ('120007', 'SBI Small Cap Fund - Regular Plan - Growth', 'Small_Cap'),
            ('120008', 'Franklin India Flexi Cap Fund - Direct', 'Multi_Cap'),
            ('120009', 'DSP Equity Fund - Direct Plan - Growth', 'Multi_Cap'),
            ('120010', 'UTI Nifty 50 Index Fund - Direct Growth', 'Large_Cap'),
            ('120011', 'Axis Long Term Equity Fund - Direct Growth', 'ELSS'),
            ('120012', 'ICICI Prudential Banking and Financial Services Fund', 'Sectoral'),
            ('120013', 'SBI Technology Opportunities Fund - Direct Growth', 'Sectoral'),
            ('120014', 'HDFC Hybrid Equity Fund - Direct Plan - Growth', 'Hybrid'),
            ('120015', 'Parag Parikh Flexi Cap Fund - Direct Plan', 'Multi_Cap')
        ]
        
        sample_data = []
        np.random.seed(42)
        
        for code, name, fund_type in schemes:
            volatility, mean_return = self.get_fund_parameters(fund_type)
            
            # Starting NAV
            base_nav = np.random.uniform(20, 80)
            
            # Generate NAV series
            nav_series = [base_nav]
            for i in range(1, len(business_days)):
                daily_return = np.random.normal(mean_return/252, volatility/np.sqrt(252))
                new_nav = nav_series[-1] * (1 + daily_return)
                nav_series.append(max(new_nav, 1))
            
            # Create records
            for date, nav in zip(business_days, nav_series):
                sample_data.append({
                    'Scheme_Code': code,
                    'Scheme_Name': name,
                    'NAV': round(nav, 4),
                    'Date': date,
                    'ISIN_Div_Payout': f'INF{code}01DV0',
                    'ISIN_Div_Reinvest': f'INF{code}01RV0',
                    'Fund_Type': fund_type
                })
        
        self.df_amfi = pd.DataFrame(sample_data)
        print(f"Sample AMFI data created: {len(self.df_amfi)} records for {len(schemes)} funds")
        print(f"Date range: {self.df_amfi['Date'].min().date()} to {self.df_amfi['Date'].max().date()}")
    
    def create_macro_data(self):
        """Create macroeconomic indicators"""
        print("\nCreating macroeconomic indicators...")
        
        date_range = pd.date_range(start='2020-01-01', end=datetime.now(), freq='M')
        n_periods = len(date_range)
        np.random.seed(42)
        
        # Realistic Indian macro trends
        repo_rates = []
        inflation_rates = []
        gdp_growth = []
        usd_inr = []
        crude_oil = []
        
        base_repo = 5.15
        for i, date in enumerate(date_range):
            if date.year == 2020 and date.month >= 3:
                repo_trend = max(3.35, base_repo - (i * 0.1))
            elif date.year >= 2022:
                repo_trend = min(6.5, 3.35 + ((i - 24) * 0.08))
            else:
                repo_trend = base_repo
            
            repo_rates.append(repo_trend + np.random.normal(0, 0.1))
            
            # Inflation with volatility
            base_inflation = 4.5 + np.sin(i/6) * 2
            inflation_rates.append(base_inflation + np.random.normal(0, 0.8))
            
            # GDP with cycles
            base_gdp = 6.0 + np.sin(i/8) * 2
            if date.year == 2020:
                base_gdp = -5.0 + (i % 4) * 2
            gdp_growth.append(base_gdp + np.random.normal(0, 1.2))
            
            # USD-INR depreciation trend
            if i == 0:
                usd_inr.append(72.0)
            else:
                trend = 0.002
                volatility = np.random.normal(0, 0.015)
                new_rate = usd_inr[-1] * (1 + trend + volatility)
                usd_inr.append(np.clip(new_rate, 65, 85))
            
            # Crude oil volatility
            if i == 0:
                crude_oil.append(65.0)
            else:
                volatility = np.random.normal(0, 0.08)
                seasonal = np.sin(i/6) * 0.1
                new_price = crude_oil[-1] * (1 + volatility + seasonal)
                crude_oil.append(np.clip(new_price, 40, 120))
        
        self.df_macro = pd.DataFrame({
            'Repo_Rate': repo_rates,
            'CPI_Inflation': inflation_rates,
            'GDP_Growth': gdp_growth,
            'USD_INR': usd_inr,
            'Crude_Oil': crude_oil
        }, index=date_range)
        
        self.df_macro.index.name = 'Date'
        
        os.makedirs('data', exist_ok=True)
        self.df_macro.to_csv('data/macro_data.csv')
        print("✓ Macro data created and saved")
    
    def calculate_fund_metrics(self):
        """Calculate risk-adjusted metrics for mutual funds"""
        if self.df_amfi is None:
            print("No AMFI data available for metric calculation.")
            return
        
        print("\nCalculating fund performance metrics...")
        
        fund_metrics = []
        unique_schemes = self.df_amfi['Scheme_Code'].unique()
        
        print(f"Processing {len(unique_schemes)} unique funds...")
        
        for scheme_code in unique_schemes:
            scheme_data = self.df_amfi[self.df_amfi['Scheme_Code'] == scheme_code].copy()
            scheme_data = scheme_data.sort_values('Date')
            
            if len(scheme_data) < 30:
                continue
            
            scheme_data = scheme_data.set_index('Date')
            scheme_data['Returns'] = scheme_data['NAV'].pct_change()
            scheme_data = scheme_data.dropna(subset=['Returns'])
            
            if len(scheme_data['Returns']) < 10 or scheme_data['Returns'].std() == 0:
                continue
            
            returns_series = scheme_data['Returns']
            annual_return = returns_series.mean() * 252
            annual_volatility = returns_series.std() * np.sqrt(252)
            
            risk_free_rate = 0.06
            sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
            
            downside_returns = returns_series[returns_series < 0]
            if len(downside_returns) > 0:
                downside_deviation = downside_returns.std() * np.sqrt(252)
                sortino_ratio = (annual_return - risk_free_rate) / downside_deviation if downside_deviation > 0 else 0
            else:
                sortino_ratio = sharpe_ratio
            
            cumulative_returns = (1 + returns_series).cumprod()
            peak = cumulative_returns.expanding(min_periods=1).max()
            drawdown = (cumulative_returns - peak) / peak
            max_drawdown = drawdown.min()
            
            # Beta calculation
            beta = 1.0
            if self.df_market is not None and 'NIFTY50_Returns' in self.df_market.columns:
                common_dates = scheme_data.index.intersection(self.df_market.index)
                if len(common_dates) > 30:
                    fund_returns_aligned = scheme_data.loc[common_dates, 'Returns']
                    market_returns_aligned = self.df_market.loc[common_dates, 'NIFTY50_Returns']
                    
                    valid_mask = ~(fund_returns_aligned.isna() | market_returns_aligned.isna())
                    fund_returns_clean = fund_returns_aligned[valid_mask]
                    market_returns_clean = market_returns_aligned[valid_mask]
                    
                    if len(fund_returns_clean) > 10 and market_returns_clean.std() > 0:
                        covariance = np.cov(fund_returns_clean, market_returns_clean)[0, 1]
                        market_variance = market_returns_clean.var()
                        beta = covariance / market_variance if market_variance > 0 else 1.0
            
            fund_metrics.append({
                'Scheme_Code': scheme_code,
                'Scheme_Name': scheme_data['Scheme_Name'].iloc[0],
                'Annual_Return': annual_return,
                'Annual_Volatility': annual_volatility,
                'Sharpe_Ratio': sharpe_ratio,
                'Sortino_Ratio': sortino_ratio,
                'Max_Drawdown': max_drawdown,
                'Beta': beta,
                'Data_Points': len(scheme_data),
                'Latest_NAV': scheme_data['NAV'].iloc[-1],
                'Latest_Date': scheme_data.index[-1],
                'Fund_Age_Days': (scheme_data.index[-1] - scheme_data.index[0]).days
            })
        
        if fund_metrics:
            self.fund_metrics = pd.DataFrame(fund_metrics)
            print(f"✓ Calculated metrics for {len(self.fund_metrics)} funds.")
            
            # Display top performers
            top_funds = self.fund_metrics.nlargest(5, 'Sharpe_Ratio')[['Scheme_Name', 'Sharpe_Ratio', 'Annual_Return', 'Annual_Volatility']]
            print("\nTop 5 funds by Sharpe Ratio:")
            for idx, fund in top_funds.iterrows():
                print(f"  {fund['Scheme_Name'][:50]}...")
                print(f"    Sharpe: {fund['Sharpe_Ratio']:.3f}, Return: {fund['Annual_Return']:.1%}, Vol: {fund['Annual_Volatility']:.1%}")
            
            os.makedirs('data', exist_ok=True)
            self.fund_metrics.to_csv('data/fund_metrics.csv', index=False)
            print("Fund metrics saved to data/fund_metrics.csv")
        else:
            print("❌ No fund metrics could be calculated!")
    
    def create_ml_features(self):
        """Create features for machine learning models"""
        if not hasattr(self, 'fund_metrics') or self.fund_metrics is None:
            print("Fund metrics not available for feature creation.")
            return
            
        if self.df_macro is None:
            print("Macro data not available for feature creation.")
            return
        
        print("\nCreating ML features...")
        
        ml_data = self.fund_metrics.copy()
        
        # Add market environment features
        if self.df_market is not None and not self.df_market.empty:
            latest_market = self.df_market.iloc[-1]
            for col in self.df_market.columns:
                if not pd.isna(latest_market[col]):
                    ml_data[f'Current_{col}'] = latest_market[col]
            
            # Market trends
            if len(self.df_market) > 30:
                market_30d = self.df_market.tail(30)
                for price_col in [col for col in self.df_market.columns if 'Price' in col]:
                    if price_col in market_30d.columns and not market_30d[price_col].isna().all():
                        trend_30d = (market_30d[price_col].iloc[-1] - market_30d[price_col].iloc[0]) / market_30d[price_col].iloc[0]
                        ml_data[f'{price_col}_Trend_30D'] = trend_30d
        
        # Add macro environment features
        latest_macro = self.df_macro.iloc[-1]
        for col in self.df_macro.columns:
            ml_data[f'Current_{col}'] = latest_macro[col]
        
        # Macro trends
        if len(self.df_macro) > 6:
            macro_6m_ago = self.df_macro.iloc[-6]
            for col in self.df_macro.columns:
                change = latest_macro[col] - macro_6m_ago[col]
                ml_data[f'{col}_Change_6M'] = change
        
        # Fund category features
        ml_data['Is_Large_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('large cap|bluechip|top 100').astype(int)
        ml_data['Is_Mid_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('mid cap|midcap').astype(int)
        ml_data['Is_Small_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('small cap|smallcap').astype(int)
        ml_data['Is_Multi_Cap'] = ml_data['Scheme_Name'].str.lower().str.contains('multi cap|flexi cap|flexicap').astype(int)
        ml_data['Is_Hybrid'] = ml_data['Scheme_Name'].str.lower().str.contains('hybrid|balanced').astype(int)
        ml_data['Is_Direct_Plan'] = ml_data['Scheme_Name'].str.lower().str.contains('direct').astype(int)
        ml_data['Is_Sector_Fund'] = ml_data['Scheme_Name'].str.lower().str.contains('banking|technology|pharma|infrastructure|fmcg|auto|energy').astype(int)
        ml_data['Is_ELSS'] = ml_data['Scheme_Name'].str.lower().str.contains('elss|tax|80c').astype(int)
        
        # Derived features
        ml_data['Return_to_Risk'] = ml_data['Annual_Return'] / (ml_data['Annual_Volatility'] + 0.001)
        ml_data['Risk_Adjusted_Return'] = ml_data['Annual_Return'] - (ml_data['Beta'] * 0.12)
        ml_data['Calmar_Ratio'] = ml_data['Annual_Return'] / (abs(ml_data['Max_Drawdown']) + 0.001)
        ml_data['Information_Ratio'] = (ml_data['Annual_Return'] - 0.12) / (ml_data['Annual_Volatility'] + 0.001)
        
        # Risk categories
        ml_data['Risk_Category'] = pd.cut(ml_data['Annual_Volatility'], 
                                         bins=[0, 0.15, 0.25, 1.0], 
                                         labels=['Low', 'Moderate', 'High'])
        ml_data['Risk_Category_Encoded'] = ml_data['Risk_Category'].map({'Low': 0, 'Moderate': 1, 'High': 2})
        
        # Performance quartiles
        ml_data['Performance_Quartile'] = pd.qcut(ml_data['Sharpe_Ratio'], 
                                                 q=4, 
                                                 labels=[1, 2, 3, 4],
                                                 duplicates='drop').astype(int)
        
        self.ml_features = ml_data
        print(f"✓ Created ML feature matrix with shape: {self.ml_features.shape}")
        
        feature_cols = [col for col in self.ml_features.columns if col not in ['Scheme_Code', 'Scheme_Name', 'Latest_Date', 'Risk_Category']]
        print(f"✓ Feature columns: {len(feature_cols)}")
        print("Sample features:", feature_cols[:10])
        
        # Save ML features
        self.ml_features.to_csv('data/ml_features.csv', index=False)
        print("✓ ML features saved to data/ml_features.csv")
    
    def run_full_pipeline(self):
        """Execute the complete data preprocessing pipeline"""
        print("="*60)
        print("MUTUAL FUND DATA PREPROCESSING PIPELINE")
        print("="*60)
        
        # Create data directory
        os.makedirs('data', exist_ok=True)
        
        # Step 1: Fetch AMFI data (with historical generation)
        self.fetch_amfi_data()
        
        # Step 2: Fetch market data
        self.fetch_market_data(period="3y")
        
        # Step 3: Create macro data
        self.create_macro_data()
        
        # Step 4: Calculate fund metrics
        if self.df_amfi is not None:
            self.calculate_fund_metrics()
        
        # Step 5: Create ML features
        if hasattr(self, 'fund_metrics') and self.fund_metrics is not None:
            self.create_ml_features()
        
        print("\n" + "="*60)
        print("PREPROCESSING COMPLETED SUCCESSFULLY!")
        print("="*60)
        
        # Summary statistics
        self.print_summary()
        
        return True
    
    def print_summary(self):
        """Print summary of processed data"""
        print("\nDATA SUMMARY:")
        print("-" * 40)
        
        if self.df_amfi is not None:
            print(f"📊 Total mutual fund records: {len(self.df_amfi):,}")
            print(f"🏢 Unique funds: {self.df_amfi['Scheme_Code'].nunique()}")
            print(f"📅 Date range: {self.df_amfi['Date'].min().strftime('%Y-%m-%d')} to {self.df_amfi['Date'].max().strftime('%Y-%m-%d')}")
            
            # Show fund distribution by type if available
            if 'Fund_Type' in self.df_amfi.columns:
                fund_dist = self.df_amfi['Fund_Type'].value_counts()
                print("Fund type distribution:")
                for fund_type, count in fund_dist.items():
                    unique_funds = self.df_amfi[self.df_amfi['Fund_Type'] == fund_type]['Scheme_Code'].nunique()
                    print(f"  - {fund_type}: {unique_funds} funds")
        
        if hasattr(self, 'fund_metrics') and self.fund_metrics is not None:
            print(f"📈 Funds with calculated metrics: {len(self.fund_metrics)}")
            if len(self.fund_metrics) > 0:
                print(f"📊 Average Sharpe Ratio: {self.fund_metrics['Sharpe_Ratio'].mean():.3f}")
                print(f"💰 Average Annual Return: {self.fund_metrics['Annual_Return'].mean():.1%}")
                print(f"📉 Average Volatility: {self.fund_metrics['Annual_Volatility'].mean():.1%}")
                
                # Top performer
                top_fund = self.fund_metrics.nlargest(1, 'Sharpe_Ratio').iloc[0]
                print(f"🏆 Top fund by Sharpe Ratio: {top_fund['Scheme_Name'][:50]}... (Sharpe: {top_fund['Sharpe_Ratio']:.3f})")
        
        if self.df_market is not None:
            print(f"📈 Market data points: {len(self.df_market):,}")
            print(f"📊 Market data features: {len(self.df_market.columns)}")
        
        if self.df_macro is not None:
            print(f"🏛️ Macro data points: {len(self.df_macro)}")
            print(f"💹 Current Repo Rate: {self.df_macro['Repo_Rate'].iloc[-1]:.2f}%")
            print(f"📊 Current CPI Inflation: {self.df_macro['CPI_Inflation'].iloc[-1]:.2f}%")
        
        if hasattr(self, 'ml_features') and self.ml_features is not None:
            numeric_features = len([col for col in self.ml_features.columns if self.ml_features[col].dtype in ['float64', 'int64']])
            print(f"🤖 ML features: {numeric_features} features, {self.ml_features.shape[0]} funds")
        
        print(f"\n📁 Files saved in 'data/' directory:")
        files = ["amfi_data.csv", "market_data.csv", "macro_data.csv", "fund_metrics.csv", "ml_features.csv"]
        for file in files:
            if os.path.exists(f'data/{file}'):
                size = os.path.getsize(f'data/{file}') / 1024  # KB
                print(f"   ✅ {file} ({size:.1f} KB)")
            else:
                print(f"   ❌ {file} (missing)")

# Main execution
if __name__ == "__main__":
    processor = MutualFundDataProcessor()
    
    print("🚀 Starting Mutual Fund Data Preprocessing Pipeline...")
    
    try:
        success = processor.run_full_pipeline()
        if success:
            print(f"\n🎉 PIPELINE COMPLETED SUCCESSFULLY!")
            print(f"✨ Data is ready for machine learning!")
            print(f"\n📋 Next Steps:")
            print("1. 🔧 Run feature engineering: python 02_feature_engineering.py")
            print("2. 🤖 Train ML models: python 03_model_training.py") 
            print("3. 📊 Build dashboard: python dashboard.py")
            print(f"\n💡 Tips:")
            print("- Check the 'data/' folder for all generated files")
            print("- Review fund_metrics.csv for performance analysis")
            print("- Use ml_features.csv for machine learning experiments")
            print("- Historical data is simulated but follows realistic patterns")
        else:
            print("❌ Pipeline execution failed!")
            
    except Exception as e:
        print(f"❌ Pipeline failed with error: {e}")
        print("🔍 Troubleshooting tips:")
        print("1. Check your internet connection for AMFI data")
        print("2. Ensure you have sufficient disk space")
        print("3. Try running again (sometimes network issues are temporary)")
        
        # Print traceback for debugging
        import traceback
        print("\n🐛 Detailed error information:")
        traceback.print_exc()