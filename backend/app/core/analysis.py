import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from scipy import stats
from sklearn.preprocessing import StandardScaler

class FlightDataAnalyzer:
    """
    Core service for flight data analysis.
    Decoupled from any UI framework.
    """
    
    def __init__(self, dataframe: pd.DataFrame):
        self.df = dataframe
        self.numeric_columns = self._identify_numeric_columns()
    
    def _identify_numeric_columns(self) -> List[str]:
        """Identify numeric columns in the dataset."""
        return [col for col in self.df.columns 
                if pd.api.types.is_numeric_dtype(self.df[col])]
    
    def compute_basic_statistics(
        self, 
        columns: Optional[List[str]] = None
    ) -> Dict[str, Dict[str, float]]:
        """
        Compute basic statistics for specified columns.
        
        Args:
            columns: List of column names. If None, uses all numeric columns.
            
        Returns:
            Dictionary mapping column names to their statistics.
        """
        if columns is None:
            columns = self.numeric_columns
        
        results = {}
        for col in columns:
            if col not in self.df.columns:
                continue
            
            data = self.df[col].dropna()
            results[col] = {
                'count': len(data),
                'mean': float(data.mean()),
                'std': float(data.std()),
                'min': float(data.min()),
                'max': float(data.max()),
                'median': float(data.median()),
                'q25': float(data.quantile(0.25)),
                'q75': float(data.quantile(0.75))
            }
        
        return results
    
    def detect_outliers(
        self, 
        columns: List[str], 
        method: str = 'iqr',
        threshold: float = 1.5
    ) -> Dict[str, Dict]:
        """
        Detect outliers in specified columns.
        
        Args:
            columns: List of column names to analyze
            method: 'iqr', 'zscore', or 'modified_zscore'
            threshold: Threshold for outlier detection
            
        Returns:
            Dictionary with outlier information for each column
        """
        results = {}
        
        for col in columns:
            if col not in self.numeric_columns:
                continue
            
            data = self.df[col].dropna()
            
            if method == 'iqr':
                q1 = data.quantile(0.25)
                q3 = data.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - threshold * iqr
                upper_bound = q3 + threshold * iqr
                outliers = (data < lower_bound) | (data > upper_bound)
            
            elif method == 'zscore':
                z_scores = np.abs(stats.zscore(data))
                outliers = z_scores > threshold
            
            elif method == 'modified_zscore':
                median = np.median(data)
                mad = np.median(np.abs(data - median))
                modified_z_scores = 0.6745 * (data - median) / mad
                outliers = np.abs(modified_z_scores) > threshold
            
            results[col] = {
                'outlier_count': int(outliers.sum()),
                'outlier_percentage': float(outliers.sum() / len(data) * 100),
                'outlier_indices': outliers[outliers].index.tolist()[:100]  # Limit to first 100
            }
        
        return results
    
    def compute_correlation_matrix(
        self, 
        columns: Optional[List[str]] = None,
        method: str = 'pearson'
    ) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Compute correlation matrix and identify strongest correlations.
        
        Args:
            columns: List of columns to include
            method: 'pearson', 'spearman', or 'kendall'
            
        Returns:
            Tuple of (correlation matrix, list of strongest correlations)
        """
        if columns is None:
            columns = self.numeric_columns
        
        # Compute correlation matrix
        corr_matrix = self.df[columns].corr(method=method)
        
        # Extract strongest correlations
        correlations = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                correlations.append({
                    'param1': corr_matrix.columns[i],
                    'param2': corr_matrix.columns[j],
                    'correlation': float(corr_matrix.iloc[i, j])
                })
        
        # Sort by absolute correlation value
        correlations.sort(key=lambda x: abs(x['correlation']), reverse=True)
        
        return corr_matrix, correlations
    
    def analyze_trends(
        self, 
        time_column: str,
        value_columns: List[str],
        time_window: Optional[Tuple[float, float]] = None
    ) -> Dict[str, Dict]:
        """
        Analyze trends in specified columns over time.
        
        Args:
            time_column: Name of the time column
            value_columns: List of value columns to analyze
            time_window: Optional (start, end) tuple to filter data
            
        Returns:
            Dictionary with trend information for each column
        """
        df = self.df.copy()
        
        # Apply time window filter if specified
        if time_window:
            start, end = time_window
            df = df[(df[time_column] >= start) & (df[time_column] <= end)]
        
        results = {}
        
        for col in value_columns:
            if col not in self.numeric_columns:
                continue
            
            x = df[time_column].values
            y = df[col].values
            
            # Remove NaN values
            mask = ~np.isnan(y)
            x = x[mask]
            y = y[mask]
            
            if len(x) < 2:
                continue
            
            # Linear regression
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            
            # Determine trend direction
            if abs(slope) < std_err:
                direction = 'stable'
            elif slope > 0:
                direction = 'increasing'
            else:
                direction = 'decreasing'
            
            results[col] = {
                'slope': float(slope),
                'intercept': float(intercept),
                'r_squared': float(r_value ** 2),
                'p_value': float(p_value),
                'direction': direction,
                'std_error': float(std_err)
            }
        
        return results