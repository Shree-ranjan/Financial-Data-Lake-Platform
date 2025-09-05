# 📊 Grafana Quick Setup Script

This script provides step-by-step instructions for setting up your first Grafana dashboard with your financial data lake platform.

## 🎯 Quick Start Guide

### 1. Access Grafana
- **URL**: http://localhost:3000
- **Username**: admin
- **Password**: admin123

### 2. Change Password (Optional)
After first login, you'll be prompted to change the password. You can skip this for now.

### 3. Add PostgreSQL Data Source
1. Click the gear icon ⚙️ in the left sidebar
2. Select "Data Sources"
3. Click "Add data source"
4. Select "PostgreSQL"
5. Configure with these settings:
   - **Name**: Financial Data Lake
   - **Host**: postgres:5432 (for Docker internal network)
   - **Database**: financial_data_lake
   - **User**: postgres
   - **Password**: postgres123
   - **SSL Mode**: disable
6. Click "Save & Test" - should show "Database Connection OK"

### 4. Create Your First Dashboard
1. Click the "+" icon in the left sidebar
2. Select "Create Dashboard"
3. Click "Add new panel"
4. In the query editor:
   - Select your data source ("Financial Data Lake")
   - Enter a simple query:
     ```sql
     SELECT now() as time, 100 as value
     ```
5. Click "Apply" to save the panel

## 📈 Sample Dashboard Ideas

### Financial Data Overview Dashboard
- **Panel 1**: Data ingestion rate (time series)
- **Panel 2**: Storage usage by zone (pie chart)
- **Panel 3**: API response times (gauge)
- **Panel 4**: Error rates (stat)

### System Performance Dashboard
- **Panel 1**: CPU usage (time series)
- **Panel 2**: Memory usage (time series)
- **Panel 3**: Disk I/O (time series)
- **Panel 4**: Network traffic (time series)

## 🔧 Useful Queries

### Sample Data Queries
```sql
-- Get latest stock prices
SELECT timestamp, symbol, price 
FROM stock_prices 
ORDER BY timestamp DESC 
LIMIT 100;

-- Get data ingestion statistics
SELECT 
    date_trunc('hour', timestamp) as hour,
    count(*) as records_ingested
FROM market_data
GROUP BY hour
ORDER BY hour DESC;
```

### System Metrics Queries
```sql
-- Basic system metrics (if you have system monitoring)
SELECT 
    timestamp,
    cpu_usage_percent,
    memory_usage_percent
FROM system_metrics
WHERE timestamp > now() - interval '1 hour'
ORDER BY timestamp;
```

## 🎨 Dashboard Design Tips

### Panel Layout
1. Use 12-column grid system
2. Keep related panels together
3. Use consistent sizing
4. Add descriptive titles

### Visualization Selection
- **Time Series**: For metrics over time
- **Gauges**: For current values
- **Tables**: For detailed data
- **Bar Charts**: For comparisons
- **Pie Charts**: For proportions

## 🚀 Advanced Features to Explore

### Variables
1. Dashboard settings → Variables
2. Create custom variables for filtering
3. Use in queries with `$variable_name`

### Annotations
1. Add context to your graphs
2. Mark important events
3. Show deployment times

### Alerting
1. Set up alert rules
2. Define thresholds
3. Configure notifications

## 📚 Learning Resources

- [Grafana Documentation](https://grafana.com/docs/)
- [Grafana Tutorials](https://grafana.com/tutorials/)
- [Grafana Community](https://community.grafana.com/)

---

**🎉 You're now ready to create professional dashboards for your financial data lake platform!**